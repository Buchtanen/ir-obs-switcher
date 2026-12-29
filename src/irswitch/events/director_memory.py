"""Bounded memory for Director 5.6. Mutated only by the narrative reducer."""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field, replace

from irswitch.contracts.context import ContextBatchPart
from irswitch.events.commentary_microplan import Microplan
from irswitch.events.director_57 import same_subject
from irswitch.events.director_analysis import comparison
from irswitch.events.director_arc import PACE, TIMING, RaceArc, hold_for_story
from irswitch.events.story_director import DirectorCandidate

POSITIONS = {"POSITION_GAINED", "POSITION_LOST"}
BATTLES = {"HUNTING", "HUNTED", "SIDE_BY_SIDE", "ATTACK_RANGE", "APPROACH", "BATTLE_FOR_POSITION"}
Current = dict[tuple[str, str], Microplan]
PURSUIT_UPDATES = {"ACTIVE", "UPDATE", "COMPACT"}


def _confirmed_pursuit(old: Microplan, fresh: Microplan) -> bool:
    """Only the timing has changed and the detector still confirms a closing gap."""
    earlier = dict(old.race_fields)
    latest = dict(fresh.race_fields)
    return (
        old.beat_id == fresh.beat_id == "HUNTING"
        and old.correlation_id == fresh.correlation_id
        and old.session_id == fresh.session_id
        and old.actors == fresh.actors
        and old.story_fields == fresh.story_fields
        and earlier.pop("gap_change", None) in {None, "closing"}
        and latest.pop("gap_change", None) == "closing"
        and earlier == latest
        and tuple(key for key, _ in fresh.input_fields) == ("gap_seconds",)
    )


def confirmed_order(old: Microplan, fresh: Microplan, text: str) -> bool:
    """A static three-car order survives a timing tick, never a changed place or driver."""
    if text and not old.input_fields and _confirmed_pursuit(old, fresh):
        return not re.search(r"\d|seconds?|halv\w*|fraction|tenths?|hundredths?", text, re.I)
    if not text or old.beat_id != "BATTLE_FOR_POSITION" or fresh.beat_id != old.beat_id:
        return False
    if (
        old.actors != fresh.actors
        or old.input_fields != fresh.input_fields
        or old.race_fields != fresh.race_fields
    ):
        return False

    def without_gaps(plan: Microplan) -> dict[str, object]:
        return {
            k: v for k, v in plan.story_fields if k not in {"front_gap_seconds", "rear_gap_seconds"}
        }

    return without_gaps(old) == without_gaps(fresh) and not re.search(
        r"\d|seconds?|clos\w*|gap|tight\w*|narrow\w*|interval|gain\w*",
        re.sub(r"\bP\d+\b", "", text),
        re.I,
    )


def update_battle(incumbent: Microplan, fresh: Microplan, *, phase: str) -> Microplan:
    """Keep the original deadline only for facts the new observation still confirms."""
    if (
        incumbent.beat_id != fresh.beat_id
        or dict(fresh.race_fields).get("gap_change") == "opening"
        or incumbent.actors != fresh.actors
        or incumbent.story_fields != fresh.story_fields
        or (incumbent.race_fields != fresh.race_fields and not _confirmed_pursuit(incumbent, fresh))
    ):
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
        fresh = replace(
            fresh,
            facts=fresh.facts[:1],
            input_fields=(),
            allowed=(fresh.facts[0][1],),
            race_fields=tuple(kv for kv in fresh.race_fields if kv[0] != "gap_change"),
        )
    if (
        incumbent.input_fields == fresh.input_fields
        and incumbent.allowed == fresh.allowed
        and incumbent.race_fields == fresh.race_fields
    ):
        return incumbent
    return fresh


def priority(plan: Microplan) -> int:
    if plan.beat_id == "FINISH":
        return 7
    if plan.beat_id == "STREAM_START" or plan.beat_id.startswith("SESSION_INTRO_"):
        return 5
    if plan.beat_id == "LEADER_CHANGE":
        return 4
    if plan.beat_id in {"SESSION_FLAG", "INCIDENT", "INCIDENT_AFTERMATH"}:
        return 6
    if plan.beat_id in POSITIONS:
        return 5
    if plan.beat_id in {"BATTLE_FOR_POSITION", "SIDE_BY_SIDE"}:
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
    recent: deque[tuple[int, Microplan]] = field(default_factory=lambda: deque(maxlen=32))
    finished_session: str | None = None
    editorial: bool = False
    arc: RaceArc | None = None

    def played(self, plan: Microplan, now: int) -> None:
        """Only playback acceptance advances the editorial history."""
        self.recent.append((now, plan))
        if plan.beat_id == "FINISH":
            self.finished_session = plan.session_id
        if plan.beat_id == "HUNTING":
            self.spoken_trend = None if plan.input_fields else plan

    def repeats(self, plan: Microplan, now: int) -> bool:
        """Detector re-entry alone does not make the same observation news."""
        kind = plan.beat_id
        if self.arc:
            # Raw counts and unqualified motion are not a story. They must not
            # preempt a rank result while the remote model is writing it.
            if kind == "INCIDENT" or (
                kind == "INCIDENT_AFTERMATH"
                and dict(plan.input_fields).get("aftermath_state") == "rolling"
                and dict(plan.race_fields).get("incident_class") != "probable_impact"
            ):
                return True
            if self.arc.flag and kind in BATTLES | POSITIONS | PACE | {"FIELD_FACT"}:
                return True
            if hold_for_story(plan, self.recent, now):
                return True
            if kind in TIMING | PACE:
                return self.finished_session == plan.session_id
        if self.finished_session == plan.session_id and kind in BATTLES | {
            "FIELD_FACT",
            "LAP_COMPLETE",
            "PERSONAL_BEST",
        }:
            return True
        fields = dict(plan.input_fields)
        if kind == "LEADER_CHANGE":
            return any(
                now - t < 15_000 and prev.beat_id == kind and prev.input_fields == plan.input_fields
                for t, prev in self.recent
            )
        if self.editorial and self.recent:
            quiet = now - self.recent[-1][0]
            if kind == "FIELD_FACT" and "current_position" in fields and quiet < 27_000:
                return True
            if kind == "PIT_STOPPED" and quiet < 20_000:
                return True
        for at, previous in reversed(self.recent):
            age = now - at
            if previous.session_id != plan.session_id or age < 0:
                continue
            # A long timing call can occupy the voice just as a duel resolves.
            if (
                kind == "LAP_COMPLETE"
                and age < 60_000
                and previous.subject == plan.subject
                and previous.beat_id in BATTLES
            ):
                return True
            if previous.actors != plan.actors or previous.beat_id != kind:
                continue
            old = dict(previous.input_fields)
            if kind == "FIELD_FACT" and "current_position" in fields:
                if "current_position" not in old:
                    continue
                if self.editorial and "last_scored_lap" in dict(plan.race_fields) and old != fields:
                    return False
                if self.editorial and any(
                    key in dict(plan.race_fields)
                    for key in ("front_gap_seconds", "rear_gap_seconds")
                ):
                    new, prior_gaps = dict(plan.race_fields), dict(previous.race_fields)
                    if any(
                        abs(float(new.get(key, 0)) - float(prior_gaps.get(key, 0))) >= 0.35
                        for key in ("front_gap_seconds", "rear_gap_seconds")
                    ):
                        return False
                if self.editorial and (context := comparison(plan)):
                    earlier = comparison(previous)
                    return bool(
                        age < 150_000
                        and fields == old
                        and earlier
                        and context["reference"] == earlier["reference"]
                    )
                return age < 150_000 and fields["current_position"] == old.get("current_position")
            if kind == "LAP_COMPLETE":
                if age < 150_000 and fields.get("lap_time") == old.get("lap_time"):
                    return True
                continue
            if kind == "INCIDENT_AFTERMATH":
                return (
                    age < 60_000
                    and fields.get("aftermath_state") in {"rolling", "off_track"}
                    and fields["aftermath_state"] == old.get("aftermath_state")
                )
            if kind == "HUNTING" and "gap_seconds" in fields:
                if "gap_seconds" not in old:
                    return False
                # Keep a meaningful measured gain, even during the repeat window.
                return (
                    age < 75_000 and float(old["gap_seconds"]) - float(fields["gap_seconds"]) < 0.25
                )
            if self.editorial and kind == "HUNTED" and age >= 32_000:
                rear = dict(plan.story_fields).get("rear_gap_seconds")
                prior = dict(previous.story_fields).get("rear_gap_seconds")
                if (
                    isinstance(rear, (float, int))
                    and isinstance(prior, (float, int))
                    and abs(rear - prior) >= 0.2
                ):
                    return False
            if kind in {"HUNTING", "HUNTED", "APPROACH", "BATTLE_FOR_POSITION"}:
                return age < 75_000 and fields.get("current_position") == old.get(
                    "current_position"
                )
            return False
        return False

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
            and old.story_fields == plan.story_fields
            and old.race_fields == plan.race_fields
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

    def correct_order(self, fresh: Microplan, current: Current) -> None:
        """Correct still pending order calls, including ones from a different detector."""
        fields = dict(fresh.input_fields)
        place = next(
            (
                fields[k]
                for k in ("finish_position", "new_position", "current_position", "exit_position")
                if k in fields
            ),
            None,
        )
        if place is None:
            return
        finish = fresh.beat_id == "FINISH"
        for key, old in list(current.items()):
            if old.beat_id not in {"FIELD_FACT", "BATTLE_FOR_POSITION"} or not same_subject(
                old.actors[0], fresh.actors[0]
            ):
                continue
            previous = dict(old.input_fields).get("current_position")
            if previous is not None and (finish or previous != place):
                del current[key]
        for subject, move in list(self.positions.items()):
            if same_subject(move.actors[0], fresh.actors[0]) and (
                finish or dict(move.input_fields).get("new_position") != place
            ):
                self.position(subject, None, current)

    def clear(self) -> None:
        if self.arc is not None:
            self.arc = RaceArc()
        self.spoken_trend = None
        self.recent.clear()
        self.finished_session = None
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

    def upcoming(self, current: Current, now: int) -> Microplan | None:
        """Only the strongest current, actionable result merits advance preparation."""
        pool = (*self.pending.values(), *self.offers)
        self.offers.clear()
        self.pending.clear()
        best = max(
            (
                o
                for o in pool
                if o.valid(current, now)
                and (priority(o.plan) >= 3 or self.editorial and o.plan.beat_id == "PIT_OUTCOME")
                and not self.repeats(o.plan, now)
            ),
            key=lambda o: (priority(o.plan), o.candidate.candidate_order.key()),
            default=None,
        )
        if best:
            p = best.plan
            self.pending[p.actors[0][0]] = best
            return p
        return None

    def choose(self, current: Current, now: int) -> Offer | None:
        pool = list(self.offers)
        self.offers.clear()
        if self.returning:
            pool.extend(self.pending.values())
            self.pending.clear()
            self.returning = False
        return max(
            (o for o in pool if o.valid(current, now) and not self.repeats(o.plan, now)),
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
