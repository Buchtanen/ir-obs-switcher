"""Regression scenes for repeated commentary during a race."""

from dataclasses import replace

import pytest
from test_director_56 import enabled, event, publication, send
from test_remote_commentary_runtime import drain

from irswitch.events.commentary_microplan import plan_from_accepted
from irswitch.events.director_brief import build_brief
from irswitch.events.director_memory import DirectorMemory
from irswitch.events.envelope import EventSubject
from irswitch.events.stream import freeze_accepted_event, thaw_envelope


def race(seq, event_type, **metrics):
    kind = event_type
    batch = event(seq, kind, phase="ACTIVE")
    e = thaw_envelope(batch.events[0].envelope)
    if kind == "BATTLE_FOR_POSITION":
        e.subject = EventSubject(car_id="0", display_name="Alex")
        e.target = None
        e.metrics = {
            "heroCarIdx": 0,
            "heroPosition": 7,
            "position": 7,
            "frontTargetCarIdx": 4,
            "frontTargetName": "Mori",
            "frontTargetPosition": 6,
            "frontGap": 0.71,
            "rearTargetCarIdx": 9,
            "rearTargetName": "Vega",
            "rearTargetPosition": 8,
            "rearGap": 0.47,
        }
    elif kind == "FIELD_FACT":
        e.target = None
        e.metrics = {"fact": "position", "position": 7, "lap": 2}
    elif kind == "INCIDENT_AFTERMATH":
        e.target = None
        e.metrics = {"kind": "rolling", "motionVerified": True, "value": 1, "total": 4}
    elif kind == "FINISH":
        e.target = None
        e.metrics = {"position": 7}
    e.metrics.update(metrics)
    accepted = freeze_accepted_event(
        e, audiences=("commentary",), source="event_engine", source_ordinal=0
    )
    return replace(batch, events=(accepted,))


def plan(batch):
    return plan_from_accepted(batch.events[0], batch, director_56=True)


@pytest.mark.asyncio
async def test_two_rivals_take_priority_over_an_isolated_pressure_call(monkeypatch):
    _, client, sink, rt = enabled(monkeypatch)

    async def post(*args):
        return {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": "Mori ahead, Vega behind, Alex holds P7."},
                }
            ]
        }

    monkeypatch.setattr(client, "_post", post)
    send(rt, publication(race(1, "BATTLE_FOR_POSITION"), event(2, "HUNTED")))
    await drain(rt, 20)
    assert [s.text for s in sink.spoken] == ["Mori ahead, Vega behind, Alex holds P7."]
    assert client.status()["lastAttempt"]["accepted"]
    send(rt, race(3, "BATTLE_FOR_POSITION", rearGap=0.41))
    assert "plan_dispatched" not in rt.reduce_next().effects
    await client.close()
    await rt.wait_effects_idle()


def test_three_car_order_and_position_are_bound(monkeypatch):
    p = plan(race(1, "BATTLE_FOR_POSITION"))
    assert p is not None
    assert p.actors == (("0", "Alex"), ("4", "Mori"), ("9", "Vega"))
    brief = build_brief(p)
    assert brief.profile == "C"
    assert not brief.accepts("Vega ahead, Mori behind, Alex holds P7.")
    assert not brief.accepts("Mori ahead, Vega behind, Alex holds P6.")
    _, _, _, rt = enabled(monkeypatch)
    send(rt, race(1, "BATTLE_FOR_POSITION"))
    rt.reduce_next()
    assert rt.current_realization_token()
    send(rt, race(1, "BATTLE_FOR_POSITION", rearTargetName="Mori"))
    rt.reduce_next()
    assert rt.current_realization_token() is None


@pytest.mark.parametrize(
    "invalid",
    [
        {"heroCarIdx": 3},
        {"rearTargetCarIdx": 4},
        {"frontTargetName": "Vega"},
        {"rearTargetName": None},
        {"frontGap": -1},
        {"rearGap": None},
        {"frontTargetPosition": 8},
        {"rearTargetPosition": 9},
        {"position": 6},
    ],
)
def test_incomplete_or_conflicting_groups_are_silent(invalid):
    assert plan(race(1, "BATTLE_FOR_POSITION", **invalid)) is None


@pytest.mark.asyncio
async def test_new_relation_epoch_cannot_replay_same_call(monkeypatch):
    _, client, sink, rt = enabled(monkeypatch)

    async def post(*args):
        return {
            "choices": [
                {"finish_reason": "stop", "message": {"content": "Buchtanen is closing on Mori."}}
            ]
        }

    monkeypatch.setattr(client, "_post", post)
    for i in (1, 2, 3):
        send(rt, event(i, "HUNTING", gap=None, correlation=f"changed:{i}"))
        await drain(rt)
    assert [s.text for s in sink.spoken] == ["Buchtanen is closing on Mori."]
    assert client.status()["totalAttempts"] == 1
    send(rt, event(4, "HUNTING", target="Silva"))
    assert "plan_dispatched" in rt.reduce_next().effects
    await client.close()
    await rt.wait_effects_idle()


def test_progress_reopens_the_story_and_lap_numbers_do_not_repeat_position():
    memory = DirectorMemory()
    first = plan(event(1, "HUNTING", gap=1.51))
    memory.played(first, 1000)
    assert memory.repeats(plan(event(2, "HUNTING", gap=1.50)), 21000)
    assert not memory.repeats(plan(event(3, "HUNTING", gap=0.40)), 21000)
    assert not memory.repeats(plan(event(4, "HUNTED")), 21000)
    assert not memory.repeats(plan(event(5, "HUNTING", gap=1.5)), 121000)
    memory.played(plan(race(6, "FIELD_FACT")), 130000)
    repair = replace(plan(race(6, "FIELD_FACT")), input_fields=(("optional_repair_seconds", 5),))
    memory.played(repair, 150000)
    assert memory.repeats(plan(race(7, "FIELD_FACT", lap=3)), 210000)
    assert not memory.repeats(plan(race(8, "FIELD_FACT", lap=3, position=5)), 210000)
    memory.played(plan(race(9, "FINISH")), 240000)
    assert memory.repeats(plan(race(10, "FIELD_FACT", lap=6)), 600000)
    assert not memory.repeats(plan(event(11, "INCIDENT")), 600000)
    memory.clear()
    assert not memory.repeats(first, 1001)


def test_routine_lap_leaves_room_for_racing_but_results_can_break_through():
    memory = DirectorMemory()
    memory.played(plan(event(1, "HUNTED")), 1000)
    lap = plan(event(2, "LAP_COMPLETE"))
    assert memory.repeats(lap, 20000)
    assert not memory.repeats(replace(lap, session_id="other"), 20000)
    assert not memory.repeats(replace(lap, beat_id="PERSONAL_BEST"), 20000)
    assert not memory.repeats(plan(event(3, "POSITION_GAINED")), 20000)
    assert not memory.repeats(lap, 61000)


def test_verified_incident_tally_is_optional_and_cannot_reopen_same_state():
    from irswitch.events.commentary_grounding import free_grounding_reasons

    batch = race(1, "INCIDENT_AFTERMATH")
    p = plan(batch)
    line = build_brief(p).prompt().splitlines()[1]
    assert "moving" in line and "total now at 4" in line
    assert not free_grounding_reasons(line, p)
    assert free_grounding_reasons(line.replace("at 4", "at 7"), p)
    memory = DirectorMemory()
    memory.played(p, 1000)
    assert memory.repeats(plan(race(2, "INCIDENT_AFTERMATH", total=5)), 20000)
    off = plan(race(3, "INCIDENT_AFTERMATH", kind="off_track", surface=0, tow=False))
    assert not memory.repeats(off, 20000)
    assert "off the track" in off.allowed[0] and "total now at 4" in off.allowed[0]
    legacy = plan_from_accepted(batch.events[0], batch)
    assert "total" not in legacy.allowed[0]
    for bad in (None, True, 0, 1001):
        assert plan(race(4, "INCIDENT_AFTERMATH", total=bad)).allowed == legacy.allowed
    assert plan(race(5, "INCIDENT_AFTERMATH", value=5)).allowed == legacy.allowed


def test_director_off_does_not_dispatch_new_composite(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    rt._director_56_enabled = lambda: False
    send(rt, race(1, "BATTLE_FOR_POSITION"))
    rt.reduce_next()
    assert "microplan" not in (rt.current_realization_token() or {})


def test_brief_varies_the_opening_after_actual_playback(monkeypatch):
    cfg, client, _, _ = enabled(monkeypatch)
    previous = plan(event(1, "HUNTED"))
    p = plan(event(2, "HUNTED", target="Silva"))
    first = client._body(cfg, p)["messages"][1]["content"]
    client.note_selection(previous, previous.allowed[0], generated=True)
    assert first == client._body(cfg, p)["messages"][1]["content"]
    client.note_spoken(previous)
    second = client._body(cfg, p)["messages"][1]["content"]
    assert second != first and "Silva" in second and "Mori" not in second
    assert "Silva is putting pressure on Buchtanen." in second


def test_do_not_offer_the_last_opening_again_when_the_measured_gap_changes():
    p = plan(event(1, "HUNTING", gap=1.174))
    brief = build_brief(
        replace(p, input_fields=(*p.input_fields, ("gap_reduction_seconds", 0.642)))
    )
    prompt = brief.prompt(
        ("Buchtanen is now 1.415 seconds behind Mori after closing by 0.538 seconds.",)
    )
    assert "Buchtanen is now" not in prompt
    assert "1.174 seconds" in prompt and "0.642 seconds" in prompt
    assert "1.415" not in prompt and "0.538" not in prompt
    assert brief.accepts(prompt.splitlines()[1])


def test_short_calls_keep_the_gain_and_remaining_gap_on_the_right_side_of_each_bound():
    from irswitch.events.commentary_grounding import free_grounding_reasons

    p = plan(event(1, "HUNTING", gap=0.336))
    p = replace(p, input_fields=(*p.input_fields, ("gap_reduction_seconds", 0.407)))
    brief = build_brief(p)
    line = brief.prompt().splitlines()[1]
    assert "over four tenths" in line and "within half a second" in line
    assert "0.407" not in brief.prompt() and "0.336" not in brief.prompt()
    assert brief.accepts(line) and not free_grounding_reasons(line, p)
    assert all(not free_grounding_reasons(variant, p) for variant in brief.variants)
    assert not brief.accepts(line.replace("four tenths", "five tenths"))
    assert not brief.accepts(line.replace("half a second", "a tenth"))
    for gap, gain in ((0.500, 0.407), (0.336, 0.400), (0.336, 0.399)):
        current = replace(p, input_fields=(("gap_seconds", gap), ("gap_reduction_seconds", gain)))
        assert not build_brief(current).accepts(line)
