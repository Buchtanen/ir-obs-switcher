"""Live race classification between scoring updates, in fractional completed laps."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from irswitch.overlay.models import TelemetrySnapshot
from irswitch.overlay.session import overlay_mode_from_session_type
from irswitch.race.opponents import race_distance


@dataclass
class _Progress:
    distance: float
    at: float
    frozen: bool = False


class LiveOrder:
    """Keep the original scoring slots for unseen cars. Never sort a map by percentage alone."""

    def __init__(self) -> None:
        self._cars: dict[int, _Progress] = {}
        self._identity: tuple[object, ...] | None = None
        self._previous: dict[int, int] = {}

    def reset(self) -> None:
        self._cars.clear()
        self._previous.clear()
        self._identity = None

    def _sample(self, s: TelemetrySnapshot, i: int) -> float | None:
        prior = self._cars.get(i)
        surface = s.car_idx_track_surface[i] if i < len(s.car_idx_track_surface) else None
        now = s.timestamp
        if prior and (now < prior.at or now - prior.at > 2.0 and not prior.frozen):
            prior = None
            self._cars.pop(i, None)
        raw = race_distance(s, i)
        if surface == -1 or raw is None or not math.isfinite(raw):
            return prior.distance if prior and now - prior.at <= 2.0 else None
        if prior:
            change = raw - prior.distance
            # The lap and fractional distance can be sampled on opposite sides of the line.
            if abs(change) > 0.5 and (prior.distance % 1 > 0.88 or raw % 1 > 0.88):
                corrected = raw - round(change)
                if abs(corrected - prior.distance) < 0.10:
                    raw = corrected
                    change = raw - prior.distance
            towing = i == s.player_car_idx and (s.player_tow_time or 0) > 0
            pit = surface == 1 or (i < len(s.car_idx_on_pit_road) and s.car_idx_on_pit_road[i])
            if towing or (pit and (prior.frozen or abs(change) > 0.12)):
                prior.frozen = True
                prior.at = now
                return prior.distance
            if not prior.frozen and abs(change) > 0.16:
                # Reject an isolated discontinuity. Expire the hold on the original clock.
                return prior.distance
        self._cars[i] = _Progress(raw, now)
        return raw

    def project(self, s: TelemetrySnapshot) -> TelemetrySnapshot:
        hero = s.player_car_idx
        identity = (s.subsession_id, s.session_num, s.track_id, hero)
        if (
            not s.connected
            or hero is None
            or hero < 0
            or s.session_state != 4
            or overlay_mode_from_session_type(s.session_type) != "RACE"
            or s.data_quality != "ok"
            or (s.stale_for_ms or 0) > 2000
        ):
            self.reset()
            return s
        if self._identity != identity:
            self.reset()
            self._identity = identity
        overall = list(s.car_idx_position)
        classes = list(s.car_idx_class_position)
        if hero >= max(len(overall), len(classes)):
            return s
        overall.extend([None] * (len(classes) - len(overall)))
        overall[hero] = overall[hero] or s.position
        if hero < len(classes):
            classes[hero] = classes[hero] or s.class_position
        progress = {}
        for i, rank in enumerate(overall):
            if not rank and not (i < len(classes) and classes[i]):
                continue
            d = self._sample(s, i)
            if d is not None:
                progress[i] = d
        if hero not in progress or len(progress) < 2:
            return s
        # Exact ties retain the last observed order, or the official order at bootstrap.
        order = sorted(
            progress, key=lambda i: (-progress[i], self._previous.get(i, overall[i] or i))
        )

        def assign(indices: list[int], places: list[int | None]) -> None:
            slots = sorted(p for i in indices if (p := places[i]) is not None)
            if len(slots) == len(indices) and len(set(slots)) == len(indices):
                for i, p in zip(indices, slots, strict=True):
                    places[i] = p

        assign([i for i in order if overall[i]], overall)
        self._previous = {i: overall[i] or i for i in order}
        groups: dict[int, list[int]] = {}
        for i in order:
            if i >= len(classes) or not classes[i]:
                continue
            cls = s.car_idx_class[i] if i < len(s.car_idx_class) else None
            if cls is not None:
                groups.setdefault(cls, []).append(i)
        for group in groups.values():
            assign(group, classes)
        if (
            not groups
            and len(classes) == len(overall)
            and s.car_idx_class_position == s.car_idx_position
        ):
            classes = overall.copy()
        laps = list(s.car_idx_lap_completed)
        pcts = list(s.car_idx_lap_dist_pct)
        for i, d in progress.items():
            if i < len(laps) and i < len(pcts) and laps[i] is not None and pcts[i] is not None:
                laps[i] = int(d)
                pcts[i] = d % 1
        return replace(
            s,
            position=overall[hero] or s.position,
            class_position=(classes[hero] if hero < len(classes) else None) or s.class_position,
            car_idx_position=tuple(overall),
            car_idx_class_position=tuple(classes),
            car_idx_lap_completed=tuple(laps),
            car_idx_lap_dist_pct=tuple(pcts),
        )
