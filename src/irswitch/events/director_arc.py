"""Race history for 5.9. Only the reducer observes facts; playback has its own clock."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, replace

from irswitch.events.commentary_microplan import PLAN_TTL_MS, Microplan, _name, _place, _positive
from irswitch.events.director_57 import MOVES, same_subject

TIMING = {"HUNTING", "HUNTED", "BATTLE_FOR_POSITION"}
RESULTS = MOVES | {"LAP_COMPLETE", "PERSONAL_BEST", "FINISH"}
PACE = {"PERSONAL_BEST", "LAP_COMPLETE"}
FINISH_EXTRA_MS = 7000
Pair = tuple[str, str]
Facts = dict[str, str | int | float]


def with_opponent(p: Microplan, idx: str, name: object) -> Microplan:
    """Bind the other car only for a named, one-place crossing of the order."""
    d = dict(p.input_fields)
    if (
        p.beat_id == "POSITION_GAINED"
        and idx.isdecimal()
        and len(idx) <= 4
        and (rival := _name(name))
        and rival != p.subject
        and d.get("old_position") == int(d["new_position"]) + 1
    ):
        return replace(p, race_fields=(*p.race_fields, ("opponent_id", idx), ("opponent", rival)))
    return p


@dataclass
class Rival:
    side: str
    lap: int | None
    stamp: int
    gap: float | None
    last: int
    first_gap: float | None
    closest_gap: float | None
    changed_from: str | None = None


@dataclass
class RaceArc:
    """Bounded, scoped observations. An absent observation never counts as a pass."""

    opening_path: list[int] = field(default_factory=list)
    identity: tuple[str, object, object] | None = None
    subject: Pair | None = None
    initial: int | None = None
    position: int | None = None
    opening: int | None = None
    last_ms: int = -1
    rivals: dict[Pair, Rival] = field(default_factory=dict)
    milestones: list[tuple[str, Pair, int, int]] = field(default_factory=list)
    recent_pace: tuple[int, float, str] | None = None
    field_sample: tuple[int, int, float, float] | None = None
    flag: bool = False
    finished: bool = False

    def observe(self, p: Microplan) -> Microplan:
        k = p.beat_id
        story = dict(p.story_fields)
        identity = (p.session_id, story.get("epoch"), story.get("session"))
        if story.get("session") not in {"RACE", "PRACTICE", "QUALIFYING"}:
            return p
        driver = p.actors[0] if k != "SESSION_FLAG" else None
        now = p.expires_ms - PLAN_TTL_MS
        if self.identity != identity or (
            driver and self.subject and not same_subject(self.subject, driver)
        ):
            self.initial = self.position = self.opening = None
            self.opening_path.clear()
            self.subject = self.recent_pace = self.field_sample = None
            self.flag = self.finished = False
            self.last_ms = -1
            self.rivals.clear()
            self.milestones.clear()
            self.identity = identity
        if now < self.last_ms:
            return p
        self.last_ms = now
        if driver and (not self.subject or self.subject[0] == "player"):
            self.subject = driver
        if k == "SESSION_FLAG":
            if story.get("flag") == "checkered":
                self.flag = True
            return p
        data = dict(p.input_fields)
        f = dict(p.race_fields)
        lap = _place(story.get("lap_number") or data.get("lap_number"))
        race = story["session"] == "RACE"
        pos = _place(
            data.get("new_position") or data.get("current_position") or data.get("finish_position")
        )
        if k == "FINISH":
            self.finished = True
        if k in PACE and lap:
            delta = f.get("previous_lap_delta")
            self.recent_pace = (
                (lap, float(delta), str(f["pace_change"]))
                if isinstance(delta, (int, float)) and "pace_change" in f
                else None
            )
        if not race:
            if k in PACE and self.recent_pace:
                n, d, direction = self.recent_pace
                f.update(pace_lap=n, pace_delta=d, pace_direction=direction)
            if k in PACE and "delta_to_best_seconds" in data and "relative_to_best" in story:
                f.update(
                    best_delta=data["delta_to_best_seconds"],
                    best_direction=story["relative_to_best"],
                )
            return replace(p, race_fields=tuple(f.items()))
        if pos and k in MOVES | {"FIELD_FACT", "FINISH"}:
            if (
                k == "FIELD_FACT"
                and self.position is None
                and lap
                and lap > 1
                and not f.get("net_places")
                and _positive(f.get("front_gap_seconds"))
                and _positive(f.get("rear_gap_seconds"))
            ):
                f["first_race_snapshot"] = 1
            old = _place(data.get("old_position"))
            if self.position != pos:
                self.field_sample = None
            if isinstance(net := f.get("net_places"), int) and (base := _place(pos + net)):
                if self.initial and self.initial != base:
                    self.opening_path.clear()
                    self.opening = None
                    self.milestones.clear()
                self.initial = base
            if old and self.position and old != self.position and pos != self.position:
                # A discontinuity can be a new scoring scope. Don't join incompatible ranks.
                self.initial = old
                self.opening_path.clear()
                self.opening = None
                self.milestones.clear()
            self.initial = self.initial or old or pos
            self.position = pos
            if lap == 1:
                self.opening = pos
                if not self.opening_path or self.opening_path[-1] != pos:
                    self.opening_path = [*self.opening_path, pos][-6:]
            if k in MOVES:
                # One correlation describes one scoring move. A revised opponent
                # (including an anonymous one) supersedes the earlier attribution.
                self.milestones = [m for m in self.milestones if m[0] != p.correlation_id]
            if k in MOVES and lap and "opponent" in f:
                pair = (str(f["opponent_id"]), str(f["opponent"]))
                seen = self.rivals.get(pair)
                if seen and seen.side == "ahead" and 0 <= now - seen.last <= 120000:
                    f["chased"] = pair[1]
                    if seen.lap:
                        f["chase_lap"] = seen.lap
                    if (
                        seen.first_gap
                        and seen.closest_gap
                        and seen.first_gap - seen.closest_gap >= 0.5
                    ):
                        f.update(
                            chase_initial_seconds=round(seen.first_gap, 2),
                            chase_close_seconds=max(0.01, round(seen.closest_gap, 2)),
                        )
                    marker = (p.correlation_id, pair, pos, lap)
                    if not any(m[1:] == marker[1:] for m in self.milestones):
                        self.milestones = [*self.milestones, marker][-3:]
            if k == "FIELD_FACT":
                a, b = _positive(f.get("front_gap_seconds")), _positive(f.get("rear_gap_seconds"))
                if a and b:
                    if self.field_sample:
                        last, prior, front, rear = self.field_sample
                        if prior == pos and 15000 <= now - last <= 180000:
                            f.update(earlier_front=front, earlier_rear=rear)
                    self.field_sample = (now, pos, a, b)
        if k in TIMING:
            for i, pair in enumerate(p.actors[1:], 1):
                side = "behind" if k == "HUNTED" or i == 2 else "ahead"
                raw = (
                    data.get("gap_seconds")
                    if k == "HUNTING"
                    else story.get("rear_gap_seconds" if side == "behind" else "front_gap_seconds")
                )
                self._rival(pair, side, lap, now, _positive(raw), f)
        if k in MOVES | TIMING | PACE | {"FIELD_FACT", "FINISH"}:
            if self.initial and self.position:
                # At the finish use only the producer's same-scope baseline.
                if k != "FINISH" or "net_places" in f:
                    f.update(
                        first_rank=self.initial,
                        latest_rank=self.position,
                        change=self.initial - self.position,
                    )
                    if self.opening:
                        f.update(
                            opening_rank=self.opening, opening_change=self.initial - self.opening
                        )
            if self.recent_pace and lap and 0 <= lap - self.recent_pace[0] <= 1:
                n, direction_delta, direction = self.recent_pace
                f.update(pace_lap=n, pace_delta=direction_delta, pace_direction=direction)
            if k in PACE and lap == 1 and len(self.opening_path) > 1:
                f["first_step"] = self.opening_path[0]
            if k == "FINISH" and "change" in f:
                for i, (_, target, place, number) in enumerate(self.milestones):
                    if (
                        (last_rival := self.rivals.get(target))
                        and last_rival.side == "behind"
                        and 0 <= now - last_rival.last <= 120000
                    ):
                        f[f"behind_{i}"] = 1
                    f.update({f"rival_{i}": target[1], f"rank_{i}": place, f"lap_{i}": number})
        return replace(
            p,
            race_fields=tuple(f.items()),
            expires_ms=p.expires_ms + (FINISH_EXTRA_MS if k == "FINISH" else 0),
        )

    def _rival(
        self, pair: Pair, side: str, lap: int | None, now: int, gap: float | None, f: Facts
    ) -> None:
        prior = self.rivals.get(pair)
        if not prior or now - prior.last > 180000 or prior.side != side:
            change = prior.side if prior and now - prior.last <= 180000 else None
            prior = Rival(side, lap, now, gap, now, gap, gap, change)
            self.rivals[pair] = prior
            if len(self.rivals) > 96:
                self.rivals.pop(next(iter(self.rivals)))
        if gap:
            prior.first_gap = prior.first_gap or gap
            prior.closest_gap = min(gap, prior.closest_gap or gap)
        if prior.changed_from and now - prior.stamp < 60000:
            f[side + "_previous_side"] = prior.changed_from
        if prior.lap:
            f[side + "_since_lap"] = prior.lap
        if gap and prior.gap and 12000 <= now - prior.stamp <= 180000:
            f[side + "_earlier_gap"] = round(prior.gap, 2)
            f[side + "_direction"] = "narrowed" if gap < prior.gap else "widened"
        if gap and (not prior.gap or now - prior.stamp >= 90000):
            prior.stamp = now
            prior.gap = gap
            prior.changed_from = None
        prior.last = now


def retains_observation(previous: Microplan, fresh: Microplan | None, phase: str) -> bool:
    """5.9 describes elapsed timing samples and confirmed results, never a live moving gap."""
    if phase == "EXIT":
        return previous.beat_id in TIMING | RESULTS
    if not fresh or phase not in {"UPDATE", "COMPACT", "ACTIVE"}:
        return False
    if previous.beat_id in MOVES:
        old, new = dict(previous.race_fields), dict(fresh.race_fields)
        if any(old.get(key) != new.get(key) for key in ("opponent_id", "opponent")):
            return False
    return (
        previous.beat_id == fresh.beat_id
        and previous.beat_id in TIMING | MOVES
        and previous.actors == fresh.actors
        and dict(previous.story_fields).get("epoch") == dict(fresh.story_fields).get("epoch")
        and dict(previous.story_fields).get("session") == dict(fresh.story_fields).get("session")
        and (
            previous.input_fields == fresh.input_fields
            or (
                previous.beat_id == "HUNTING"
                and dict(previous.input_fields).get("current_position")
                == dict(fresh.input_fields).get("current_position")
            )
        )
    )


def correct_snapshots(p: Microplan, current: dict[tuple[str, str], Microplan]) -> None:
    """A cancellation, change of order or a different opponent always beats continuity."""

    def sides(plan: Microplan) -> dict[str, Pair]:
        return (
            {
                "behind" if plan.beat_id == "HUNTED" or i == 2 else "ahead": pair
                for i, pair in enumerate(plan.actors[1:], 1)
            }
            if plan.beat_id in TIMING
            else {}
        )

    finish = p.beat_id == "FINISH" or dict(p.story_fields).get("flag") == "checkered"
    new = sides(p)
    rank = dict(p.input_fields).get("current_position")
    for key, old in list(current.items()):
        if old.beat_id not in TIMING or old.session_id != p.session_id:
            continue
        if finish:
            del current[key]
            continue
        if not same_subject(old.actors[0], p.actors[0]):
            continue
        prior = sides(old)
        old_rank = dict(old.input_fields).get("current_position") or dict(old.race_fields).get(
            "latest_rank"
        )
        if (
            p.beat_id in MOVES
            or (rank and old_rank and rank != old_rank)
            or any(prior[side] != new[side] for side in prior.keys() & new.keys())
            or any(
                pair == prior.get("behind" if side == "ahead" else "ahead")
                for side, pair in new.items()
            )
        ):
            del current[key]


def hold_for_story(p: Microplan, recent: deque[tuple[int, Microplan]], now: int) -> bool:
    """Protect space for results. Only actual playback advances recent."""
    k = p.beat_id
    if not recent or k == "FINISH" or k == "SESSION_FLAG":
        return False
    elapsed = now - recent[-1][0]
    if k in TIMING | PACE | {"FIELD_FACT"} and elapsed < (27000 if k in TIMING else 16000):
        return True
    if (
        k in MOVES
        and elapsed < 18000
        and recent[-1][1].beat_id == k
        and "chased" not in dict(p.race_fields)
    ):
        return True
    if k in TIMING:
        f = dict(p.race_fields)
        for t, old in reversed(recent):
            if now - t >= 72000:
                break
            if old.beat_id in TIMING:
                same = set(old.actors[1:]) & set(p.actors[1:])
                if same and now - t < 44000:
                    return True
                if old.actors == p.actors and old.beat_id == k:
                    return True
                if same and not any(x.endswith(("_previous_side", "_earlier_gap")) for x in f):
                    return True
    return False
