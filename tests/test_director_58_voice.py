import json
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_director_56 import enabled, event, send
from test_director_race_feedback import race
from test_remote_commentary_runtime import drain

from irswitch.contracts.config import parse_commentary_mapping
from irswitch.events.commentary_microplan import plan_from_accepted
from irswitch.events.director_58 import brief_58, check_58, fallback_58, project_58
from irswitch.events.director_story import enrich_story
from irswitch.events.stream import freeze_accepted_event, thaw_envelope
from irswitch.overlay.bus import OverlayBus
from irswitch.overlay.models import RaceState
from irswitch.overlay.settings import OverlaySettings
from irswitch.race.runtime import RaceRuntime


def live(monkeypatch, response):
    cfg, client, sink, rt = enabled(monkeypatch)
    cfg = replace(cfg, wording_policy="director_story_58")
    monkeypatch.setattr(client, "_settings", lambda: cfg)
    requests = []

    async def post(body, *args):
        requests.append(body)
        return {"choices": [{"finish_reason": "stop", "message": {"content": response}}]}

    monkeypatch.setattr(client, "_post", post)
    return client, sink, rt, requests


def test_profile(monkeypatch):
    client, _, _, _ = live(monkeypatch, None)
    assert parse_commentary_mapping(
        {"commentary.llm.wording_policy": "director_story_58"},
        repository_root=Path(__file__).resolve().parents[1],
    ).valid
    assert client.status()["profile"] == "Director/5.8"


def test_real_session_detector_and_obs_edge_with_removed_legacy_option():
    v2 = parse_commentary_mapping(
        {
            "commentary.enabled": True,
            "commentary.llm.enabled": True,
            "commentary.llm.provider": "remote",
            "commentary.llm.base_url": "https://llm.buchtovo.cz/v1",
            "commentary.llm.director_56": True,
            "commentary.llm.wording_policy": "director_story_58",
        },
        repository_root=Path(__file__).resolve().parents[1],
    )
    assert v2.valid
    config = SimpleNamespace(overlay=OverlaySettings(), commentary_v2=v2)
    runtime = RaceRuntime(lambda: config, None, OverlayBus())
    try:
        assert not runtime._overlay_settings().commentary.stream_start
        runtime.notify_obs_stream_started(1.0)
        runtime.notify_obs_stream_started(1.1)
        assert runtime._openings.stream_serial == 1
        state = RaceState(
            connected=True, session_type="Practice", session_num=1, overlay_mode="PRACTICE"
        )
        for t, kind in [
            (1.2, "STREAM_START"),
            (15.0, "SESSION_INTRO_PRACTICE"),
            (55.0, "SESSION_INTRO_RACE"),
        ]:
            if t == 55:
                state = replace(state, session_type="Race", session_num=2, overlay_mode="RACE")
            records = runtime._collect_commentary_sidecars(state, t)
            assert [r.envelope.event_type for r in records] == [kind]
            runtime._openings.note_played(records[0].envelope.correlation_id, t + 0.5)
    finally:
        runtime._close_commentary_sink()


def test_unheard_attempt_leaves_audience_clock_running(monkeypatch):
    from irswitch.contracts.command import NarrativeCommand
    from irswitch.events.narrative_realization_bridge import realization_result_payload
    from irswitch.events.narrative_tts_bridge import _tts_callback

    _, _, rt, _ = live(monkeypatch, None)
    send(rt, event(1, "HUNTING"))
    rt.reduce_next()
    token = rt.current_realization_token()
    now = int(time.monotonic() * 1000)
    rt.admit(
        NarrativeCommand.realization_result(
            "test:ok",
            "REALIZATION_SUCCEEDED",
            now,
            request_id=token["requestId"],
            request_ordinal=token["requestOrdinal"],
            dispatch_generation=token["dispatchGeneration"],
            result=realization_result_payload(token, "Closing on Mori.", backend="qwen_compiled"),
        )
    )
    rt.reduce_next()
    u = rt.current_utterance_token()
    assert u
    rt.admit(_tts_callback("SPEECH_FAILED", u, mono_ms=now, backend="null", worker_sequence=1))
    result = rt.reduce_next()
    assert "effect:arm_silence_deadline" not in result.effects


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("kind", "mode", "line"),
    [
        ("STREAM_START", "GENERIC", "Welcome to the live broadcast from Okayama."),
        ("SESSION_INTRO_PRACTICE", "PRACTICE", "Practice is under way at Okayama."),
        ("SESSION_INTRO_RACE", "RACE", "Time for the race at Okayama with 30 cars."),
    ],
)
async def test_opening_reaches_the_speaker_without_named_subject(monkeypatch, kind, mode, line):
    _, sink, rt, requests = live(monkeypatch, line)
    batch = event(1, kind, mode=mode)
    e = thaw_envelope(batch.events[0].envelope)
    e.subject = replace(e.subject, display_name=None, car_id="player")
    e.target = None
    e.metrics = {"track": "Okayama", "field_size": 30}
    batch = replace(
        batch,
        events=(
            freeze_accepted_event(
                e,
                audiences=("commentary",),
                source="stream_start" if kind == "STREAM_START" else "session_brief",
                source_ordinal=0,
            ),
        ),
    )
    send(rt, batch)
    await drain(rt, 20)
    assert requests and [u.text for u in sink.spoken] == [line]


@pytest.mark.asyncio
async def test_nameless_result_works_even_with_authored_fallback(monkeypatch):
    _, sink, rt, requests = live(monkeypatch, "Richard wins the race in P1.")
    send(rt, race(1, "FINISH", position=28))
    await drain(rt, 20)
    assert "Buchtanen" not in json.dumps(requests)
    assert sink.spoken and "P28" in sink.spoken[0].text
    assert "Buchtanen" not in sink.spoken[0].text


@pytest.mark.asyncio
async def test_nameless_pursuit_keeps_opponent_and_no_canned_menu(monkeypatch):
    text = "Closing on Mori, the gap is 0.28 seconds."
    _, sink, rt, requests = live(monkeypatch, text)
    send(rt, event(1, "HUNTING"))
    await drain(rt, 20)
    assert [u.text for u in sink.spoken] == [text]
    assert "Buchtanen" not in json.dumps(requests)
    assert "candidates" not in json.dumps(requests)


def project(batch, **fields):
    a = batch.events[0]
    envelope = thaw_envelope(a.envelope)
    plan = plan_from_accepted(a, batch, director_56=True)
    if plan:
        plan = replace(enrich_story(plan, envelope, batch), race_fields=tuple(fields.items()))
    return project_58(a, batch, envelope, plan)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("batch", "line"),
    [
        (
            lambda: race(1, "BATTLE_FOR_POSITION"),
            "Mori is 0.71 seconds ahead, with Vega 0.47 seconds behind. The tighter gap is at the rear.",
        ),
        (
            lambda: race(1, "FIELD_FACT", frontGap=0.88, rearGap=0.51, confirmedLapTime=94.820),
            "In P7 the car ahead is 0.88 seconds away, with 0.51 seconds behind. The last lap was a 1:34.820.",
        ),
        (
            lambda: race(1, "BACK_UNDER_WAY", kind="back_under_way", previouslyStopped=True),
            "Moving again after the stop.",
        ),
        (lambda: race(1, "OVERTAKE", oldPosition=8, newPosition=7), "Up one place to P7."),
        (
            lambda: race(
                1, "LAP_COMPLETE", lap=11, lapTime=94.82, bestLap=94.763, deltaToBest=0.057
            ),
            "Lap 11 comes in at 1:34.820. That's 0.057 seconds slower than the personal best.",
        ),
    ],
)
async def test_fact_based_analysis_and_changes_reach_voice(monkeypatch, batch, line):
    _, sink, rt, requests = live(monkeypatch, line)
    send(rt, batch())
    await drain(rt, 20)
    assert requests and [u.text for u in sink.spoken] == [line]


def test_pressure_both_roles_exact_gaps_and_comparison():
    p = project(race(3, "BATTLE_FOR_POSITION"), closer_side="behind")
    packet = brief_58(p, (), 0)
    for bad in [
        "Vega ahead, Mori behind.",
        "Mori 0.47 seconds ahead and Vega 0.71 seconds behind.",
        "Mori ahead, Vega behind. The tighter gap is in front.",
        "Mori ahead, Vega behind. The car is closing fast.",
        "Mori ahead, Vega behind. Alex is in P7.",
    ]:
        assert check_58(bad, p, packet), bad


def test_finish_does_not_conflate_lowest_with_best_or_grid():
    p = project(
        race(4, "FINISH", position=28),
        recovery="resumed_after_stop",
        best_observed_position=5,
        lowest_observed_position=30,
    )
    packet = brief_58(p, (), 0)
    assert not check_58("Across the line in P28. A recovery from P30 after the stop.", p, packet)
    for line in [
        "Across the line in P5.",
        "Finishes P28. Started in P5.",
        "Finishes P28. A recovery from P5 after the stop.",
    ]:
        assert check_58(line, p, packet)
    assert "P30" in fallback_58(p)


def test_openings_reject_invented_conditions_and_filler():
    p = project(race(3, "STREAM_START", track="Okayama"))
    packet = brief_58(p, (), 0)
    for line in [
        "Welcome to Okayama, with 13 minutes to race.",
        "Welcome to Okayama. The circuit setting is ready for viewers.",
        "Welcome to Okayama. Expect rain on lap 3.",
    ]:
        assert check_58(line, p, packet)


def test_impact_needs_qualified_language():
    p = project(race(3, "INCIDENT_AFTERMATH", incidentClass="probable_impact", value=2))
    packet = brief_58(p, (), 0)
    assert not check_58("The sudden slowdown suggests possible contact.", p, packet)
    assert check_58("A collision with Mori.", p, packet)
    assert check_58(
        "The sudden slowdown suggests possible contact, with the car now rolling again.", p, packet
    )
    p = project(
        race(
            4,
            "INCIDENT_AFTERMATH",
            incidentClass="track_limits",
            kind="off_track",
            surface=0,
            tow=False,
        )
    )
    assert check_58("Possible contact.", p, brief_58(p, (), 0))


def test_car_relative_language_preserves_directions():
    p = project(race(1, "FIELD_FACT", frontGap=0.88, rearGap=0.51))
    packet = brief_58(p, (), 0)
    valid = "In P7, 0.88 seconds behind the car ahead and 0.51 seconds ahead of the car behind. There is less room behind."
    assert not check_58(valid, p, packet)
    assert check_58(valid.replace("0.88", "0.51"), p, packet)
    assert check_58(valid.replace("0.51", "0.88"), p, packet)


def test_current_lap_can_locate_a_gap_comparison_only_when_supplied():
    p = project(race(1, "FIELD_FACT", position=5, lap=12, frontGap=1.4, rearGap=2.14))
    packet = brief_58(p, (), 0)
    line = (
        "The car is running P5 on lap 12, with 1.4 seconds ahead and 2.14 seconds behind. "
        "The smaller gap ahead leaves less room in front."
    )
    assert not check_58(line, p, packet)
    assert check_58(line.replace("lap 12", "lap 13"), p, packet)
    assert check_58(line.replace("lap 12", "lap 120"), p, packet)
    assert check_58(line.replace("lap 12", "lap 12 earlier"), p, packet)


@pytest.mark.asyncio
async def test_remote_startup_retries_only_one_transient_timeout(monkeypatch):
    client, _, _, _ = live(monkeypatch, None)
    cfg = replace(client.settings(), warmup=True)
    monkeypatch.setattr(client, "_settings", lambda: cfg)
    calls = []

    async def post(body, headers, timeout):
        calls.append(timeout)
        if len(calls) == 1:
            raise TimeoutError
        return {"choices": [{"finish_reason": "stop", "message": {"content": "OK"}}]}

    monkeypatch.setattr(client, "_post", post)
    client.start()
    await client._shadow
    assert client.status()["preflight"] == "ready" and calls == [cfg.timeout_s] * 2
    await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["INCIDENT", "FIELD_FACT"])
@pytest.mark.parametrize("condition", ["shadow", "busy"])
async def test_missing_evidence_stays_silent_in_every_mode(monkeypatch, kind, condition):
    client, sink, runtime, requests = live(monkeypatch, "Unexpected filler.")
    if condition == "shadow":
        cfg = replace(client.settings(), mode="shadow")
        monkeypatch.setattr(client, "_settings", lambda: cfg)
    else:
        client._busy = True
    send(runtime, race(1, kind))
    await drain(runtime, 20)
    assert not sink.spoken
    assert not requests


@pytest.mark.parametrize(
    ("kind", "details", "line"),
    [
        ("SESSION_INTRO_RACE", {"track": "Okayama"}, "The race is over at Okayama."),
        ("SESSION_INTRO_RACE", {"track": "Okayama"}, "Richard takes the race at Okayama."),
        ("SESSION_INTRO_RACE", {"track": "Okayama"}, "The race is underway at Okayama."),
        (
            "LEADER_CHANGE",
            {"oldLeaderCarIdx": 1, "heroIsLeader": False, "targetName": "Vega"},
            "Vega does not lead.",
        ),
        (
            "LEADER_CHANGE",
            {"oldLeaderCarIdx": 1, "heroIsLeader": False, "targetName": "Vega"},
            "Vega no longer leads.",
        ),
        (
            "BACK_UNDER_WAY",
            {"kind": "back_under_way", "previouslyStopped": True},
            "Moving again after the engine failed.",
        ),
        ("FINISH", {"position": 28}, "Across the line in P28 following a stop."),
    ],
)
def test_no_free_invention_in_special_calls(kind, details, line):
    p = project(race(3, kind, **details))
    assert check_58(line, p, brief_58(p, (), 0))


@pytest.mark.asyncio
async def test_off_track_beats_the_raw_count_in_the_same_batch(monkeypatch):
    line = "The car is off track."
    _, sink, rt, _ = live(monkeypatch, line)
    batch = race(1, "INCIDENT", value=1, total=1)
    after = race(
        2,
        "INCIDENT_AFTERMATH",
        kind="off_track",
        incidentClass="track_limits",
        surface=0,
        tow=False,
        value=1,
        total=1,
    )
    combined = replace(batch, events=(*batch.events, replace(after.events[0], source_ordinal=1)))
    send(rt, combined)
    await drain(rt, 24)
    assert [u.text for u in sink.spoken] == [line]


def test_no_meta_commentary_and_no_invented_start_conditions():
    p = project(race(1, "STREAM_START", track="Okayama"))
    assert check_58("Welcome to Okayama with the car on track.", p, brief_58(p, (), 0))
    p = project(race(2, "HUNTING"))
    assert check_58(
        "Mori remains 0.28 seconds ahead, the gain is unquantified.", p, brief_58(p, (), 0)
    )


def test_recovery_rank_starts_with_the_stop_not_the_grid():
    from irswitch.events.director_57 import RaceHistory

    h = RaceHistory()

    def observe(seq, beat, **m):
        envelope = thaw_envelope(race(seq, beat, **m).events[0].envelope)
        return dict(h.observe(envelope, hero=0, lap=seq))

    observe(1, "FIELD_FACT", position=32)
    observe(2, "FIELD_FACT", position=5)
    observe(3, "INCIDENT_AFTERMATH", kind="stopped")
    observe(4, "BACK_UNDER_WAY", position=5)
    observe(5, "POSITION_LOST", oldPosition=5, newPosition=30)
    observe(6, "POSITION_GAINED", oldPosition=30, newPosition=29)
    result = observe(7, "FINISH", position=28)
    assert result["lowest_observed_position"] == 30
    assert result["best_observed_position"] == 5


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["BATTLE_FOR_POSITION", "LAP_COMPLETE"])
async def test_two_sentence_fallback_reaches_speech_without_hero(monkeypatch, kind):
    _, sink, rt, _ = live(monkeypatch, "Richard wins the race.")
    batch = race(1, kind, lap=11, lapTime=94.820, bestLap=94.763, deltaToBest=0.057)
    send(rt, batch)
    await drain(rt, 20)
    assert [u.text for u in sink.spoken] == [fallback_58(project(batch))]
    assert ". " in sink.spoken[0].text
