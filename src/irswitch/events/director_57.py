"""Bounded race facts observed once by the producer, before either output is scheduled."""

from __future__ import annotations

from dataclasses import dataclass, field

from irswitch.events.commentary_microplan import PLAN_TTL_MS, _place, _positive
from irswitch.events.envelope import EventEnvelope

Fields = tuple[tuple[str, str | int | float], ...]
FRONT = {"HUNTING", "ATTACK_RANGE", "APPROACH"}
DUELS = FRONT | {"HUNTED", "SIDE_BY_SIDE", "BATTLE_FOR_POSITION"}
MOVES = {"POSITION_GAINED", "POSITION_LOST"}
DUEL_TURN_MS = 4500
PIT_CHECK_MS = 32_000


def same_subject(a: tuple[str, str], b: tuple[str, str]) -> bool:
    """Battle sources can use a car index where position sources use the player alias."""
    return a[1] == b[1] and (a[0] == b[0] or "player" in (a[0], b[0]))


def slot(kind: str) -> tuple[int, int, int]:
    """Target seconds and maximum written words. Long slots need actual evidence."""
    if kind in {"INCIDENT", "SESSION_FLAG", "SIDE_BY_SIDE", "ATTACK_RANGE", "INCIDENT_AFTERMATH"}:
        return 1, 2, 6
    if kind in MOVES | {"BACK_UNDER_WAY", "PIT_ENTRY", "PIT_EXIT", "FINAL_LAP"}:
        return 2, 3, 8
    if kind in DUELS or kind == "FIELD_FACT":
        return 3, 5, 12
    if kind == "FINISH":
        return 12, 20, 44
    if kind == "LAP_COMPLETE":
        return 8, 12, 24
    return 5, 8, 18


@dataclass
class Duel:
    side: str
    first_lap: int | None
    gap: float | None
    correlation: str | None = None
    turn_until: int = -1
    resolved: bool = False


@dataclass
class RaceHistory:
    """Observation history is separate from editorial history of accepted speech."""

    identity: tuple[str, int, str, int | None] | None = None
    first: int | None = None
    best: int | None = None
    lowest: int | None = None
    green: int | None = None
    previous_lap: tuple[int, float] | None = None
    stopped: bool = False
    returned: bool = False
    duels: dict[tuple[str, str], Duel] = field(default_factory=dict)
    last_ms: int = -1
    best_time: float | None = None
    driver: str | None = None
    in_class: bool | None = None
    position_check: tuple[int, int, int] | None = None
    pit_watch: tuple[str, int, int] | None = None

    def _pit_observation(self, e: EventEnvelope) -> Fields:
        """A continuous stop yields one editorial window. The proxy isn't service time."""
        m = e.metrics
        stamp = e.monotonic_ms
        if e.event_type == "PIT_STOPPED" and e.correlation_id and m.get("onPitRoad") is True:
            watch = self.pit_watch
            start = stamp
            if watch and watch[0] == e.correlation_id and 0 <= stamp - watch[2] <= 2000:
                start = watch[1]
            self.pit_watch = (e.correlation_id, start, stamp)
            if PIT_CHECK_MS <= stamp - start < PIT_CHECK_MS + PLAN_TTL_MS:
                return (("pit_checkpoint", 1),)
        else:
            self.pit_watch = None
            if (
                e.event_type == "PIT_OUTCOME"
                and e.phase == "RESULT"
                and m.get("onPitRoad") is False
            ):
                entry = _place(m.get("entryPosition"))
                exit_pos = _place(m.get("exitPosition"))
                if (
                    entry
                    and exit_pos
                    and m.get("positionDelta", entry - exit_pos) == entry - exit_pos
                ):
                    return (("pit_result", 1),)
        return ()

    def observe(
        self,
        e: EventEnvelope,
        *,
        hero: int | None,
        lap: int | None,
        position: int | None = None,
        class_position: int | None = None,
        player_name: str | None = None,
    ) -> Fields:
        m = e.metrics
        kind = e.event_type
        epoch = m.get("runEpoch", 0)
        if type(epoch) is not int or epoch < 0 or e.phase in {"EXIT", "CANCEL"}:
            return ()
        if (
            kind != "SESSION_FLAG"
            and e.subject.car_id != "player"
            and (hero is None or str(hero) != e.subject.car_id)
        ):
            return ()
        key = (e.session_id, epoch, e.mode, hero)
        driver = player_name or (e.subject.display_name if kind != "SESSION_FLAG" else None)
        if self.identity == key and e.monotonic_ms < self.last_ms:
            return ()
        if self.identity != key or (driver and self.driver and driver != self.driver):
            self.identity = key
            self.driver = None
            self.in_class = None
            self.position_check = None
            self.pit_watch = None
            self.first = self.green = self.best = self.lowest = None
            self.best_time = None
            self.previous_lap = None
            self.stopped = self.returned = False
            self.duels.clear()
            self.last_ms = -1
        self.driver = driver or self.driver
        self.last_ms = e.monotonic_ms
        lap = _place(lap)
        info: dict[str, str | int | float] = {}
        if e.mode == "RACE" and kind.startswith("PIT_"):
            return self._pit_observation(e)
        start = kind == "SESSION_FLAG" and m.get("kind") == "green"
        if (
            start
            or kind in MOVES | {"FINISH"}
            or kind == "FIELD_FACT"
            and m.get("fact") == "position"
        ):
            class_place = (
                _place(m.get("classPosition")) if kind == "FINISH" else _place(class_position)
            )
            pos = (
                (class_place or _place(position))
                if start
                else _place(m.get("newPosition" if kind in MOVES else "position"))
            )
            if kind == "FINISH" and class_place:
                pos = class_place
                info["class_finish"] = pos
            if pos is not None and e.mode == "RACE":
                old = _place(m.get("oldPosition")) if kind in MOVES else None
                if kind in MOVES and (
                    not old
                    or pos == old
                    or (old > pos) != (kind == "POSITION_GAINED")
                    or m.get("direction") != ("gain" if old > pos else "loss")
                ):
                    return ()
                in_class = class_place is not None
                if self.in_class is not None and self.in_class != in_class:
                    self.first = self.green = self.best = self.lowest = None
                    self.position_check = None
                    old = None
                self.in_class = in_class
                if start:
                    if self.first is None and self.green is None:
                        self.green = pos
                    return ()
                initial = self.first or self.green or old
                self.first = initial or pos
                self.best = min(self.best or self.first, old or pos, pos)
                if self.returned or self.stopped:
                    self.lowest = max(self.lowest or pos, old or pos, pos)
                if initial:
                    info.update(
                        net_places=self.first - pos,
                        baseline="green" if self.green else "first_observation",
                        best_observed_position=self.best,
                    )
                if self.returned:
                    info["recovery"] = "resumed_after_stop"
                    if kind == "FINISH" and self.lowest is not None and self.lowest > pos:
                        info["lowest_observed_position"] = self.lowest
                if kind == "FINISH" and self.best_time:
                    info["best_observed_lap"] = round(self.best_time, 3)
                if kind == "FIELD_FACT":
                    current_lap = _place(m.get("lap"))
                    if current_lap:
                        if self.position_check:
                            at, prior, prior_lap = self.position_check
                            elapsed = (e.monotonic_ms - at) // 1000
                            if prior == pos and current_lap == prior_lap and 27 <= elapsed <= 150:
                                info["prior_check_seconds"] = elapsed
                                if self.previous_lap and self.previous_lap[0] == current_lap - 1:
                                    minutes, ms = divmod(round(self.previous_lap[1] * 1000), 60000)
                                    info["prior_lap_time"] = f"{minutes}:{ms / 1000:06.3f}"
                        self.position_check = (e.monotonic_ms, pos, current_lap)
                    if initial and initial != pos:
                        info["baseline_position"] = initial
                else:
                    self.position_check = None
        if kind in {"LAP_COMPLETE", "PERSONAL_BEST"}:
            lap_no = _place(m.get("lap"))
            seconds = _positive(m.get("lapTime"))
            if seconds and lap_no:
                self.best_time = min(self.best_time or seconds, seconds)
                if self.previous_lap and lap_no == self.previous_lap[0] + 1:
                    delta = round(seconds - self.previous_lap[1], 3)
                    info["pace_change"] = (
                        "slower" if delta > 0 else "quicker" if delta < 0 else "equal"
                    )
                    info["previous_lap_delta"] = abs(delta)
                if not self.previous_lap or lap_no >= self.previous_lap[0]:
                    self.previous_lap = (lap_no, seconds)
        if kind == "INCIDENT_AFTERMATH" and m.get("kind") in {"off_track", "rejoined", "stopped"}:
            self.position_check = None
            if m.get("kind") == "stopped":
                self.stopped = True
                self.returned = False
                self.lowest = None
        if kind == "BACK_UNDER_WAY" and self.stopped:
            self.stopped = False
            self.returned = True
            self.lowest = max(self.lowest or 0, _place(m.get("position")) or 0) or None
            info["recovery"] = "after_stop"
        if kind in FRONT | {"HUNTED"}:
            side = "ahead" if kind in FRONT else "behind"
            idx = e.target.car_id if e.target else m.get("targetCarIdx")
            name = e.target.display_name if e.target else m.get("targetName")
            if (
                idx is not None
                and name
                and m.get("direction") == ("front" if side == "ahead" else "rear")
            ):
                rival = (str(idx), str(name))
                last = self.duels.get(rival)
                gap = _positive(m.get("gap"))
                first_lap = last.first_lap if last and last.first_lap else lap
                if first_lap:
                    info["first_duel_lap"] = first_lap
                # ENTER and ACTIVE can arrive in the same tick. Keep the original
                # turn visible across updates to this relation, without sliding expiry.
                turn_until = -1
                if last and last.side != side:
                    turn_until = e.monotonic_ms + DUEL_TURN_MS
                elif (
                    last
                    and not last.resolved
                    and e.correlation_id
                    and e.correlation_id == last.correlation
                    and e.phase in {"ACTIVE", "UPDATE", "COMPACT"}
                ):
                    turn_until = last.turn_until
                if turn_until > e.monotonic_ms:
                    info["duel_turn"] = "now_" + side
                elif last and last.gap and gap and abs(last.gap - gap) >= 0.05:
                    info["gap_change"] = "closing" if gap < last.gap else "opening"
                if last and last.resolved:
                    info["duel_returned"] = 1
                self.duels[rival] = Duel(side, first_lap, gap, e.correlation_id, turn_until)
                if len(self.duels) > 64:
                    self.duels.pop(next(iter(self.duels)))
        if kind in {"BATTLE_WON", "OVERTAKE"} and e.target:
            battle = self.duels.get((e.target.car_id, str(e.target.display_name)))
            if battle:
                battle.resolved = True
        if kind in DUELS and lap:
            info["current_lap"] = lap
        if kind == "BATTLE_FOR_POSITION":
            front = _positive(m.get("frontGap"))
            rear = _positive(m.get("rearGap"))
            if front and rear and round(front, 2) != round(rear, 2):
                info["closer_side"] = "ahead" if front < rear else "behind"
        return tuple(info.items())
