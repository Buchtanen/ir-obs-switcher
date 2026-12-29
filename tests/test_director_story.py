"""An original call must survive the real remote -> reducer -> speech path."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from test_director_56 import enabled, event, send
from test_director_race_feedback import race
from test_remote_commentary_runtime import drain

from irswitch.contracts.config import parse_commentary_mapping
from irswitch.events.commentary_microplan import Microplan
from irswitch.events.narrative_shadow_adapter import adapt_batch_for_shadow


def setup_story(monkeypatch):
    cfg, client, sink, runtime = enabled(monkeypatch)
    cfg = replace(cfg, wording_policy="director_story")
    monkeypatch.setattr(client, "_settings", lambda: cfg)
    return cfg, client, sink, runtime


def test_story_requires_remote_opt_in_and_director(monkeypatch):
    cfg, _, _, _ = setup_story(monkeypatch)
    result = parse_commentary_mapping(
        {"commentary.llm.wording_policy": "director_story"},
        repository_root=Path(__file__).resolve().parents[1],
    )
    assert result.valid
    assert cfg.uses_story and not cfg.uses_brief
    for other in (
        replace(cfg, director_56=False),
        replace(cfg, provider="local"),
        replace(cfg, enabled=False),
    ):
        assert other.effective_wording_policy == "strict"


def projected(batch):
    pub = adapt_batch_for_shadow(
        batch, narrative_run_active=True, director_56=True, director_story=True
    )
    return Microplan.from_dict(pub.events[0].payload["microplan"])


def test_packet_binds_both_sides_and_cannot_expose_copy_or_raw_telemetry(monkeypatch):
    cfg, client, _, _ = setup_story(monkeypatch)
    p = projected(race(1, "BATTLE_FOR_POSITION", freeText="secret raw field"))
    p = replace(p, allowed=("secret reference",), facts=(("id", "secret claim"),))
    body = client._body(cfg, p)
    assert "secret" not in json.dumps(body)
    packet = json.loads(body["messages"][1]["content"])
    assert packet["roles"] == {"featured": "Alex", "ahead": "Mori", "behind": "Vega"}
    assert packet["now"]["front_gap_seconds"] == 0.71
    assert packet["now"]["rear_gap_seconds"] == 0.47
    assert packet["now"]["closer_side"] == "behind"
    assert packet["now"]["current_position"] == 7


def test_context_tracks_actual_playback_and_same_rival_only(monkeypatch):
    cfg, client, _, _ = setup_story(monkeypatch)
    clock = 123.0
    client._clock = lambda: clock
    old = projected(event(1, "HUNTING", gap=1.6))
    new = projected(event(2, "HUNTING", gap=0.4))

    def packet(p):
        return json.loads(client._body(cfg, client._request_plan(p))["messages"][1]["content"])

    client.note_selection(old, "Old private copy.", generated=True)
    assert not packet(new)["previous"]
    client.note_spoken(old)
    clock += 24
    story = packet(new)
    assert story["now"]["gap_reduction_seconds"] == 1.2
    assert story["development"] == "gap_more_than_halved_since_previous_call"
    assert story["previous"][0]["seconds_ago"] == 24
    namesake = replace(new, actors=(("80", new.subject), *new.actors[1:]))
    assert not packet(namesake)["previous"]
    assert "gap_reduction_seconds" not in packet(namesake)["now"]
    assert "Old private" not in json.dumps(story)
    assert not packet(replace(new, session_id="different"))["previous"]
    other = projected(event(3, "HUNTING", gap=0.7, target="Keller"))
    assert "gap_reduction_seconds" not in packet(other)["now"]
    assert "Mori" not in json.dumps(packet(other))
    clock += 121
    assert not packet(new)["previous"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "line,ok",
    [
        ("Buchtanen has Mori breathing down his neck.", True),
        ("Mori keeps Buchtanen under pressure.", True),
        ("Mori has Buchtanen breathing down his neck.", False),
        ("Buchtanen chases Mori into the lead.", False),
        ("Mori hits Buchtanen under braking.", False),
        ("Buchtanen has Rossi right behind him.", False),
        ("Buchtanen has Mori and Silva behind.", False),
        ("Buchtanen trails Mori by 4 seconds.", False),
        ("SKIP", None),
    ],
)
async def test_original_line_to_voice_and_failure_paths(monkeypatch, line, ok):
    _, client, sink, runtime = setup_story(monkeypatch)

    async def post(body, *args):
        assert "choose one" not in json.dumps(body).lower()
        assert "Buchtanen is under pressure from Mori" not in json.dumps(body)
        return {"choices": [{"finish_reason": "stop", "message": {"content": line}}]}

    monkeypatch.setattr(client, "_post", post)
    send(runtime, event(1))
    await drain(runtime, 20)
    attempt = client.status()["lastAttempt"]
    assert attempt["reason"] == (
        "model_skip" if ok is None else "accepted_director_story" if ok else "grounding_rejected"
    )
    assert [s.text for s in sink.spoken] == (
        [] if ok is None else [line if ok else "Buchtanen is under pressure from Mori."]
    )
    if ok:
        assert not attempt["strictWouldAccept"]
    await client.close()
    await runtime.wait_effects_idle()


@pytest.mark.parametrize(
    "kind,line",
    [
        ("POSITION_GAINED", "Buchtanen slips from P6 to P7."),
        ("POSITION_GAINED", "Buchtanen climbs from P7 to P5."),
        ("POSITION_GAINED", "Buchtanen passes Silva to reach P6."),
        ("HUNTING", "Mori is right on Buchtanen's tail."),
        ("HUNTING", "Buchtanen closes on Mori, 0.29 seconds behind."),
        ("HUNTING", "Buchtanen closes on Mori after a rolling restart."),
        ("HUNTING", "Buchtanen is closing on Mori, with no pass confirmed."),
        ("HUNTING", "Buchtanen now has Mori just 0.28 seconds behind."),
        ("HUNTING", "Buchtanen pulls clear of Mori."),
        ("HUNTING", "Buchtanen loses ground as Mori stretches the gap to 0.28 seconds."),
        ("HUNTING", "Buchtanen heads Mori by 0.28 seconds."),
        ("HUNTED", "Mori pulls clear of Buchtanen."),
        ("HUNTED", "Buchtanen trails Mori by 0.28 seconds."),
        ("HUNTING", "Buchtanen is closing on Mori as the featured driver."),
        ("HUNTING", "Buchtanen is chasing Mori, who has opened a 0.28-second gap."),
        ("HUNTING", "Buchtanen is chasing Mori, who is now behind."),
        ("HUNTING", "Buchtanen is chasing Mori, down by 0.32 seconds."),
        ("HUNTING", "Mori is following Buchtanen into the pits."),
        ("HUNTING", "Buchtanen closes on Mori on lap 98."),
        ("HUNTING", "Buchtanen runs ahead of Mori."),
        ("HUNTED", "Mori is 0.5 seconds ahead of Buchtanen."),
        ("HUNTED", "Mori is just ahead of Buchtanen."),
        ("POSITION_LOST", "Buchtanen drops to P7 with three drivers ahead."),
        ("LAP_COMPLETE", "Buchtanen posts 1:14.100, with no rival pressure established."),
        ("LAP_COMPLETE", "Buchtanen sets a lap record with 1:14.100."),
        ("INCIDENT", "Buchtanen has picked up four separate incidents."),
    ],
)
def test_bad_calls_rejected(kind, line):
    from irswitch.events.director_story import story_reasons

    assert story_reasons(line, projected(event(1, kind)))


def test_reversed_three_car_line_is_rejected():
    from irswitch.events.director_story import story_reasons

    p = projected(race(1, "BATTLE_FOR_POSITION"))
    assert not story_reasons("Mori ahead and Vega behind, Alex is boxed in at P7.", p)
    assert not story_reasons("Mori ahead and Vega close behind, Alex is boxed in at P7.", p)
    assert story_reasons("Vega ahead and Mori behind, Alex is boxed in at P7.", p)
    assert story_reasons("Mori trails Alex and Vega is out in front.", p)
    assert story_reasons("Mori ahead of Alex, with Vega out in front.", p)
    assert story_reasons("Mori is 0.71 seconds ahead of Alex, with Vega just 0.47 behind in P7.", p)
    assert story_reasons("Mori is ahead of Alex with Vega behind in P7.", p)
    assert story_reasons("Mori is ahead of Alex, with Vega holding P7.", p)
    assert story_reasons("Mori is 0.71 seconds ahead of Alex with Vega 0.47 seconds behind.", p)
    assert story_reasons("Mori ahead and Vega behind, Alex is boxed in at P9.", p)


def test_boundaries_and_new_gaps_cannot_resurrect_stale_measurements(monkeypatch):
    from irswitch.events.director_memory import update_battle

    cfg, client, _, _ = setup_story(monkeypatch)
    clock = 1.0
    client._clock = lambda: clock
    p = projected(race(1, "HUNTING", gap=1.7, runEpoch=1))
    client.note_selection(p, p.allowed[0], generated=False)
    client.note_spoken(p)
    clock += 10
    new = projected(race(2, "HUNTING", gap=0.5, runEpoch=2))
    assert client._request_plan(new) == new
    assert not json.loads(client._body(cfg, new)["messages"][1]["content"])["previous"]
    a = projected(race(1, "BATTLE_FOR_POSITION"))
    b = projected(race(2, "BATTLE_FOR_POSITION", rearGap=0.27))
    assert update_battle(a, b, phase="UPDATE") != a


def test_unrelated_incident_is_not_the_origin_of_a_pursuit(monkeypatch):
    cfg, client, _, _ = setup_story(monkeypatch)
    old = projected(race(1, "INCIDENT_AFTERMATH"))
    client.note_selection(old, old.allowed[0], generated=False)
    client.note_spoken(old)
    current = projected(event(2, "HUNTING"))
    assert "rolling" not in client._body(cfg, current)["messages"][1]["content"]


def test_snapshot_must_not_announce_a_pass_or_swap_the_two_gaps():
    from irswitch.events.director_story import story_reasons

    p = projected(race(1, "BATTLE_FOR_POSITION"))
    assert story_reasons("Mori is 0.47 seconds ahead of Alex with Vega behind.", p)
    assert not story_reasons("Mori is 0.71 seconds ahead of Alex with Vega behind.", p)


@pytest.mark.parametrize(
    "kind,line",
    [
        ("FIELD_FACT", "Buchtanen is P7 on lap 2 and faces pressure."),
        ("HUNTING", "Under pressure, Buchtanen is closing on Mori."),
        ("BATTLE_FOR_POSITION", "Mori is ahead of Alex in P7, while Vega closes in behind."),
    ],
)
def test_pressure_and_movement_need_director_evidence(kind, line):
    from irswitch.events.director_story import story_reasons

    p = projected(race(1, kind))
    assert story_reasons(line, p)


def test_do_not_speak_a_reduction_as_an_absolute_gap(monkeypatch):
    from irswitch.events.director_story import story_reasons

    p = projected(event(1, "HUNTING", gap=0.77))
    p = replace(p, input_fields=(*p.input_fields, ("gap_reduction_seconds", 0.64)))
    assert story_reasons("Buchtanen is now 0.64 seconds behind Mori.", p)
    assert story_reasons("Buchtanen has cut 0.77 seconds off the gap to Mori.", p)
    assert not story_reasons("Buchtanen has cut 0.64 seconds off the gap to Mori.", p)
    assert not story_reasons("Buchtanen trails Mori by 0.77 seconds.", p)
    assert story_reasons("Buchtanen trails Mori by 0.64 seconds.", p)
    assert not story_reasons("Buchtanen has cut Mori's lead by 0.64 seconds.", p)
    assert story_reasons("Buchtanen has cut Mori's lead by 0.77 seconds.", p)
    assert story_reasons("Buchtanen chases Mori as the gap widens to 0.77 seconds.", p)
    assert story_reasons("Buchtanen has cut Mori's lead by 0.64 seconds to 0.77 seconds.", p)


def test_position_same_numbers_on_new_lap_are_a_fresh_story():
    from irswitch.events.director_memory import DirectorMemory

    memory = DirectorMemory()
    old = replace(projected(event(1, "POSITION_GAINED")), story_fields=(("lap_number", 2),))
    new = replace(old, story_fields=(("lap_number", 3),))
    current = {}
    assert memory.position("player", old, current) == old
    assert memory.position("player", new, current) == new
    assert memory.position("player", new, current) is None


def test_incident_count_at_the_end_of_a_sentence_must_still_match():
    from irswitch.events.director_story import story_reasons

    p = projected(race(1, "INCIDENT_AFTERMATH"))
    assert story_reasons("Buchtanen is moving again with his incident total at 99.", p)
    assert not story_reasons("Buchtanen is moving again with his incident total at 4.", p)
    assert not story_reasons("Buchtanen is rolling with a total of 4 incident points.", p)
    assert story_reasons("Buchtanen adds 4 incident points.", p)


def test_story_distinguishes_elapsed_service_time_from_a_deadline():
    from irswitch.events.director_story import story_reasons

    p = projected(
        race(
            1,
            "FIELD_FACT",
            fact="repairs",
            optionalRepairRequired=True,
            mandatoryRepairRequired=False,
            repairServiceActive=True,
            optionalRepairSeconds=14.32,
        )
    )
    assert story_reasons(
        "Optional repairs loom for Buchtanen with a 14.32-second window to address them.", p
    )
    assert not story_reasons("Buchtanen has 14.32 seconds of optional repairs remaining.", p)


def test_flag_rejects_an_invented_finish_and_never_relies_on_copy():
    from irswitch.events.director_story import story_reasons

    p = projected(race(1, "SESSION_FLAG", kind="green"))
    assert not story_reasons("Race control brings out the green flag.", p)
    assert story_reasons("Race control shows the checkered flag.", p)


def test_story_silence_never_reverts_to_generic_fallback(monkeypatch):
    from irswitch.events.commentary_model import ModelSkip

    cfg, client, _, _ = setup_story(monkeypatch)
    for token in ("SKIP", "Skip.", "skip"):
        response = {"choices": [{"finish_reason": "stop", "message": {"content": token}}]}
        assert isinstance(client._text(cfg, response, projected(event(1))), ModelSkip)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "line,ok",
    [
        ("Buchtanen gains 2 places to P7.", True),
        ("Buchtanen drops 3 places to P7.", False),
        ("Buchtanen gains 3 places to P7.", False),
        ("Buchtanen runs P7 on lap 78.", False),
    ],
)
async def test_numeric_roles_are_checked_against_the_frozen_packet(monkeypatch, line, ok):
    _, client, sink, runtime = setup_story(monkeypatch)
    previous = projected(race(1, "FIELD_FACT", position=9))
    client.note_selection(previous, previous.allowed[0], generated=False)
    client.note_spoken(previous)

    async def post(body, *args):
        assert json.loads(body["messages"][1]["content"])["now"]["positions_up"] == 2
        client._played_context.clear()
        return {"choices": [{"finish_reason": "stop", "message": {"content": line}}]}

    monkeypatch.setattr(client, "_post", post)
    send(runtime, race(2, "FIELD_FACT", lap=3))
    await drain(runtime, 20)
    assert client.status()["lastAttempt"]["accepted"] is ok
    assert (sink.spoken[0].text == line) is ok
    await client.close()
    await runtime.wait_effects_idle()
