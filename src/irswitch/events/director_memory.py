"""Bounded memory for Director 5.6. Mutated only by the narrative reducer."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from irswitch.contracts.context import ContextBatchPart
from irswitch.events.commentary_microplan import Microplan
from irswitch.events.story_director import DirectorCandidate

POSITIONS = {"POSITION_GAINED", "POSITION_LOST"}
BATTLES = {"HUNTING", "HUNTED", "SIDE_BY_SIDE", "ATTACK_RANGE", "APPROACH"}
Current = dict[tuple[str, str], Microplan]
PURSUIT_UPDATES = {"ACTIVE", "UPDATE", "COMPACT"}


def update_battle(incumbent: Microplan, fresh: Microplan, *, phase: str) -> Microplan:
    """Keep the original deadline only for facts the new observation still confirms."""
    if incumbent.beat_id != fresh.beat_id or incumbent.actors != fresh.actors:
        return fresh
    if (
        fresh.beat_id == "HUNTING"
        and phase in PURSUIT_UPDATES
        and incumbent.input_fields != fresh.input_fields
        and tuple(key for key, _ in fresh.input_fields) == ("gap_seconds",)
        and len(fresh.facts) == 2
    ):
        # A pursuit may update faster than a sentence can be prepared. Replace
        # the numeric request once, retaining only the verified pursuit claim.
        fresh = replace(fresh, facts=fresh.facts[:1], input_fields=(), allowed=(fresh.facts[0][1],))
    if incumbent.input_fields == fresh.input_fields and incumbent.allowed == fresh.allowed:
        return incumbent
    return fresh


def priority(plan: Microplan) -> int:
    if plan.beat_id == "FINISH":
        return 6
    if plan.beat_id in {"SESSION_FLAG", "INCIDENT", "INCIDENT_AFTERMATH"}:
        return 5
    if plan.beat_id in POSITIONS:
        return 4
    if plan.beat_id in BATTLES:
        return 3
    return 1 if plan.beat_id == "LAP_COMPLETE" else 2


@dataclass(frozen=True)
class Offer:
    candidate: DirectorCandidate
    plan: Microplan

    def valid(self, current: Current, now: int) -> bool:
        p = self.plan
        return now < p.expires_ms and current.get((p.session_id, p.correlation_id)) == p


@dataclass
class DirectorMemory:
    publication: int | None = None
    offers: list[Offer] = field(default_factory=list)
    pending: dict[str, Offer] = field(default_factory=dict)
    returning: bool = False
    signature: str | None = None
    positions: dict[str, Microplan] = field(default_factory=dict)
    attempts: dict[str, int] = field(default_factory=dict)
    spoken_trend: Microplan | None = None

    def permit(self, plan: Microplan) -> bool:
        key = plan.digest
        if self.attempts.get(key, 0) >= 2:
            return False
        self.attempts[key] = self.attempts.get(key, 0) + 1
        if len(self.attempts) > 128:
            self.attempts.pop(next(iter(self.attempts)))
        return True

    def position(self, subject: str, plan: Microplan | None, current: Current) -> Microplan | None:
        """Process in publication order, before a later correction can be installed."""
        old = self.positions.get(subject)
        if (
            old
            and plan
            and old.session_id == plan.session_id
            and old.actors == plan.actors
            and old.input_fields == plan.input_fields
        ):
            current[(old.session_id, old.correlation_id)] = old
            return None
        self.pending.pop(subject, None)
        self.positions.pop(subject, None)
        if old:
            current.pop((old.session_id, old.correlation_id), None)
        if plan:
            self.positions[subject] = plan
            if len(self.positions) > 128:
                self.positions.pop(next(iter(self.positions)))
        return plan

    def clear(self) -> None:
        self.spoken_trend = None
        self.positions.clear()
        self.attempts.clear()
        self.offers.clear()
        self.pending.clear()
        self.returning = False
        self.publication = None

    def observe(
        self,
        part: ContextBatchPart,
        candidates: tuple[DirectorCandidate, ...],
        plans: dict[tuple[int, int], Microplan],
        current: Current,
        now: int,
    ) -> None:
        sequence = int(part.external_order.fanout_stream_sequence)
        if sequence != self.publication:
            self.offers.clear()
            self.publication = sequence
        for event, candidate in zip(part.batch.events, candidates, strict=True):
            identity = event.payload.get("sourceIdentity", {})
            p = plans.get(candidate.candidate_order.key())
            spoken = self.spoken_trend
            if spoken and identity.get("correlationId") == spoken.correlation_id:
                # Do not open a new numerical request on every telemetry tick
                # immediately after playback. Never extend the original validity.
                if (
                    now < spoken.expires_ms
                    and p
                    and p.session_id == spoken.session_id
                    and p.beat_id == spoken.beat_id
                    and p.actors == spoken.actors
                    and identity.get("phase") in PURSUIT_UPDATES
                ):
                    continue
                self.spoken_trend = None
            if (
                not p
                or not p.actors
                or p.expires_ms <= now
                or not candidate.gates.confidence_sufficient
                or identity.get("phase") in {"EXIT", "CANCEL"}
                or "commentary" not in identity.get("audiences", ())
            ):
                continue
            offer = Offer(
                replace(candidate, expires_mono_ms=p.expires_ms, episode_revision=p.revision), p
            )
            self.offers.append(offer)
        self.offers = [o for o in self.offers if o.valid(current, now)][-128:]
        self.pending = {k: o for k, o in self.pending.items() if o.valid(current, now)}

    def queue_challengers(self) -> None:
        for offer in self.offers:
            self.pending[offer.plan.digest] = offer
        self.pending = dict(list(self.pending.items())[-128:])
        self.offers.clear()

    def remember_results(self) -> None:
        for offer in self.offers:
            if offer.plan.beat_id in POSITIONS:
                self.pending[offer.plan.actors[0][0]] = offer
            elif offer.plan.beat_id == "FINISH":
                self.pending.clear()
        self.offers.clear()

    def choose(self, current: Current, now: int) -> Offer | None:
        pool = list(self.offers)
        self.offers.clear()
        if self.returning:
            pool.extend(self.pending.values())
            self.pending.clear()
            self.returning = False
        return max(
            (o for o in pool if o.valid(current, now)),
            key=lambda o: (priority(o.plan), o.candidate.candidate_order.key()),
            default=None,
        )

    @staticmethod
    def retain(incumbent: Microplan, challenger: Microplan | None) -> bool:
        if not challenger or priority(challenger) < priority(incumbent):
            return True
        if priority(challenger) > priority(incumbent):
            return False
        return (
            incumbent.beat_id == challenger.beat_id
            and incumbent.actors == challenger.actors
            and (
                incumbent.beat_id in BATTLES
                or incumbent.input_fields == challenger.input_fields
                and incumbent.allowed == challenger.allowed
            )
        )
