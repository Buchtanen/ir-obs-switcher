from dataclasses import replace

import pytest

from irswitch.events.envelope import make_envelope
from irswitch.events.lap import LapEmitter
from irswitch.events.overtake import OvertakeClassifierEmitter
from irswitch.events.position import PositionEmitter
from irswitch.iracing.telemetry import extract_telemetry
from irswitch.overlay.models import RaceState, TelemetrySnapshot
from irswitch.overlay.settings import BattleSettings, EventPrioritySettings, EventSettings
from irswitch.race.aftermath import IncidentAftermathFsm
from irswitch.race.context import RaceContextAnalyzer
from irswitch.race.openings import Openings


def field() -> TelemetrySnapshot:
    return TelemetrySnapshot(
        connected=True,
        timestamp=1.0,
        session_state=4,
        session_type="Race",
        player_car_idx=0,
        position=1,
        class_position=1,
        player_car_class=1,
        car_idx_position=(1, 2, 3, 4),
        car_idx_class_position=(1, 2, 1, 3),
        car_idx_class=(1, 1, 2, 1),
        car_idx_driver_name=("A", "B", "C", "D"),
        car_idx_lap_completed=(8, 8, 8, 7),
        car_idx_lap_dist_pct=(0.2, 0.21, 0.23, 0.99),
        car_idx_track_surface=(3, 3, 3, 3),
    )


def test_order_moves_before_line_and_keeps_classes_and_laps_separate() -> None:
    a = RaceContextAnalyzer()
    snap = field()
    state = a.analyze(snap)
    assert (state.position, state.class_position, state.leader_car_idx) == (3, 2, 1)
    assert state.opponent_ahead and state.opponent_ahead.car_idx == 1
    assert state.gap_ahead and state.gap_ahead > 0
    assert snap.position == 1
    assert a.analyze(replace(snap, session_state=5)).position == 1
    assert a.analyze(replace(snap, session_type="Practice")).position == 1


def test_lap_wrap_dropout_and_pit_teleport_do_not_invent_passes() -> None:
    a = RaceContextAnalyzer()
    snap = replace(field(), car_idx_lap_dist_pct=(0.985, 0.99, 0.94, 0.50))
    assert a.analyze(snap).class_position == 2
    wrap = replace(snap, timestamp=2.0, car_idx_lap_dist_pct=(0.995, 0.001, 0.95, 0.51))
    assert a.analyze(wrap).class_position == 2
    drop = replace(wrap, timestamp=2.3, car_idx_lap_dist_pct=(0.996, None, 0.96, 0.52))
    assert a.analyze(drop).class_position == 2
    a.reset()
    f = replace(field(), car_idx_lap_dist_pct=(0.3, 0.19, 0.1, 0.6))
    assert a.analyze(f).position == 1
    pit = replace(
        f,
        timestamp=1.2,
        car_idx_track_surface=(3, 1, 3, 3),
        car_idx_lap_dist_pct=(0.31, 0.98, 0.11, 0.61),
    )
    assert a.analyze(pit).position == 1
    assert a.analyze(replace(f, data_quality="stale")).position == 1


def test_old_time_is_not_scored_on_the_crossing() -> None:
    em = LapEmitter(EventSettings(), EventPrioritySettings())
    last = RaceState(connected=True, lap_completed=10, last_lap_time=95.414, incidents=1)
    assert not em.tick(last, 0.0)
    crossing = replace(last, lap_completed=11)
    assert not em.tick(crossing, 95.414)
    assert not em.tick(crossing, 96.39)
    result = em.tick(replace(crossing, last_lap_time=94.820), 96.45)
    assert [(e.data["lap"], e.data["lapTime"]) for e in result] == [(11, 94.82)]


def test_stopping_while_green_needs_no_penalty_and_is_not_a_crash() -> None:
    fsm = IncidentAftermathFsm()
    moving = RaceState(
        connected=True,
        overlay_mode="RACE",
        session_state=4,
        speed_mps=35,
        incidents=0,
        player_track_surface=3,
    )
    stopped = replace(moving, speed_mps=0.0)
    facts = [
        e
        for t, s in [
            (0, moving),
            (0.5, stopped),
            (1.6, stopped),
            (2.0, stopped),
            (2.5, moving),
            (3.3, moving),
        ]
        for e in fsm.tick(s, t)
    ]
    assert [e.metrics["kind"] for e in facts] == ["stopped", "back_under_way"]
    assert not IncidentAftermathFsm().tick(replace(stopped, on_pit_road=True), 0.0)


@pytest.mark.parametrize("cls", [PositionEmitter, OvertakeClassifierEmitter])
def test_stopped_car_gets_one_settled_loss(cls):
    emitter = cls(BattleSettings(), EventPrioritySettings())
    state = RaceState(connected=True, overlay_mode="RACE", session_state=4)
    samples = [
        (0, 5, 40),
        (1, 5, 0),
        (2, 6, 0),
        (6, 6, 0),
        (7, 6, 21),
        (10, 6, 31),
        (11, 10, 31),
        (15, 10, 31),
        (16, 25, 32),
        (21, 25, 32),
        (22, 30, 36),
        (29, 30, 36),
    ]
    changes = [
        e
        for t, pos, speed in samples
        for e in emitter.tick(replace(state, class_position=pos, speed_mps=speed), float(t))
    ]
    assert [(e.data["oldPosition"], e.data["newPosition"]) for e in changes] == [(5, 30)]


def test_openings_retry_unheard_and_serialize_until_confirmed():
    brief = make_envelope(
        event_type="SESSION_INTRO_PRACTICE",
        phase="ENTER",
        mode="PRACTICE",
        priority=25,
        monotonic_ms=1000,
    )
    state = RaceState(connected=True, session_type="Practice", session_num=1)
    queue = Openings()
    queue.start_stream(1)
    a = queue.offer(state, 1, brief, "Okayama")
    assert a and a.event_type == "STREAM_START"
    assert not queue.offer(state, 3, None, "Okayama")
    b = queue.offer(state, 10, None, "Okayama")
    assert b and b.correlation_id == a.correlation_id
    queue.note_played(b.correlation_id, 11)
    assert not queue.offer(state, 22, None, "Okayama")
    c = queue.offer(state, 24, None, "Okayama")
    assert c and c.event_type == brief.event_type
    queue.note_played(c.correlation_id, 25)
    assert not queue.offer(state, 42, None, "Okayama")


@pytest.mark.parametrize(
    ("points", "loss", "surface", "result"),
    [
        (1, 2.0, 0, "track_limits"),
        (2, 18.0, 3, "probable_impact"),
        (2, 3.0, 3, None),
        (1, 19.0, 0, "track_limits"),
    ],
)
def test_collision_requires_both_evidence_and_an_abrupt_drop(points, loss, surface, result):
    analyzer = RaceContextAnalyzer()
    fsm = IncidentAftermathFsm()
    emitted = []
    for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8):
        state = analyzer.analyze(
            replace(field(), timestamp=t, speed_mps=40.0 if t < 0.6 else 40.0 - loss)
        )
        emitted.extend(
            fsm.tick(
                replace(
                    state,
                    incidents=0 if t < 0.6 else points,
                    player_track_surface=3 if t < 0.6 else surface,
                ),
                t,
            )
        )
    assert emitted and emitted[0].metrics.get("incidentClass") == result


def test_missing_sdk_class_array_uses_roster_ids():
    snap = extract_telemetry(
        {
            "PlayerCarIdx": 0,
            "CarIdxPosition": [1, 2, 3],
            "CarIdxClassPosition": [1, 2, 1],
            "CarIdxLapCompleted": [3, 3, 3],
            "CarIdxLapDistPct": [0.20, 0.22, 0.21],
            "DriverInfo": {
                "Drivers": [{"CarIdx": idx, "CarClassID": cid} for idx, cid in enumerate([8, 8, 7])]
            },
        },
        2.0,
    )
    state = RaceContextAnalyzer().analyze(replace(snap, session_type="Race", session_state=4))
    assert (state.position, state.class_position) == (3, 2)
    assert state.opponent_ahead and state.opponent_ahead.car_idx == 1


def test_class_order_works_if_only_class_scoring_is_available():
    state = RaceContextAnalyzer().analyze(replace(field(), car_idx_position=(), position=None))
    assert state.position is None and state.class_position == 2


def test_standing_still_lets_cars_pass_between_unchanged_scoring_updates():
    analyzer = RaceContextAnalyzer()
    snap = replace(field(), car_idx_lap_dist_pct=(0.3, 0.28, 0.20, 0.99))
    assert analyzer.analyze(snap).class_position == 1
    change = replace(
        snap, timestamp=1.6, speed_mps=0.0, car_idx_lap_dist_pct=(0.30, 0.31, 0.22, 0.01)
    )
    assert analyzer.analyze(change).class_position == 2
    assert analyzer.analyze(replace(change, session_state=5)).class_position == 1


@pytest.mark.parametrize("stops", [True, False])
def test_impact_is_announced_once_even_as_off_track_escalates(stops):
    a = IncidentAftermathFsm()
    state = RaceState(
        connected=True,
        overlay_mode="RACE",
        session_state=4,
        incidents=0,
        speed_mps=46,
        player_track_surface=3,
    )
    a.tick(state, 0.0)
    if stops:
        a.tick(replace(state, incidents=1, player_track_surface=0), 0.2)
    off = replace(
        state,
        incidents=4,
        player_track_surface=0,
        speed_mps=0 if stops else 18,
        impact_speed_loss_mps=28,
    )
    tail = replace(off, impact_speed_loss_mps=None, player_track_surface=0 if stops else 3)
    updates = a.tick(off, 0.4) + a.tick(tail, 0.7) + a.tick(tail, 1.9)
    assert sum(e.metrics.get("incidentClass") == "probable_impact" for e in updates) == 1
    result = updates[-1].metrics
    assert result["total"] == 4 and result["kind"] == ("stopped" if stops else "rejoined")
