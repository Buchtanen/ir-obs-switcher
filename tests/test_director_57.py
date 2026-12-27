from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest
from test_director_56 import enabled, event, send
from test_director_race_feedback import race
from test_director_story import projected
from test_remote_commentary_runtime import drain

from irswitch.contracts.config import parse_commentary_mapping
from irswitch.events.director_57 import RaceHistory, slot
from irswitch.events.stream import thaw_envelope
from irswitch.overlay.models import BioState, RaceState
from irswitch.race.pipeline import RacePipeline


def story57(monkeypatch):
    cfg, c, sink, rt = enabled(monkeypatch)
    cfg = replace(cfg, wording_policy="director_story_57")
    monkeypatch.setattr(c, "_settings", lambda: cfg)
    return cfg, c, sink, rt


def source(batch):
    return thaw_envelope(batch.events[0].envelope)


def test_config_and_distinct_delivery_budgets(monkeypatch):
    cfg, c, _, _ = story57(monkeypatch)
    assert parse_commentary_mapping(
        {"commentary.llm.wording_policy": "director_story_57"},
        repository_root=Path(__file__).resolve().parents[1],
    ).valid
    assert cfg.uses_57 and cfg.uses_story and c.status()["profile"] == "Director/5.7"
    assert replace(cfg, provider="local").effective_wording_policy == "strict"
    assert not replace(cfg, director_56=False).uses_57
    assert [
        slot(kind)[:2]
        for kind in (
            "INCIDENT",
            "POSITION_LOST",
            "HUNTED",
            "PERSONAL_BEST",
            "LAP_COMPLETE",
            "FINISH",
        )
    ] == [(1, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 20)]


def test_history_is_event_owned_and_scoped_to_journey():
    h = RaceHistory()

    def observe(batch, lap, hero=0):
        e = source(batch)
        e.subject = replace(e.subject, car_id=str(hero))
        return dict(h.observe(e, hero=hero, lap=lap))

    observe(race(1, "FIELD_FACT", position=12), 1)
    observe(event(2, "HUNTING", gap=1.5), 2)
    progress = observe(event(3, "HUNTING", gap=0.45), 3)
    assert progress["gap_change"] == "closing" and progress["first_duel_lap"] == 2
    assert "duel_turn" not in observe(event(4, "HUNTED", target="Keller"), 7)
    swing = observe(event(5, "HUNTED"), 12)
    assert swing["duel_turn"] == "now_behind" and swing["first_duel_lap"] == 2
    assert "duel_turn" not in observe(event(6, "HUNTED"), 12)
    observe(race(7, "FIELD_FACT", position=5), 12)
    end = observe(race(8, "FINISH", position=7), 13)
    assert end["best_observed_position"] == 5 and end["net_places"] == 5
    assert "duel_turn" not in observe(event(9, "HUNTING"), 2, 3)
    assert "net_places" not in observe(race(10, "FINISH", position=9), 3, 3)


def test_same_observation_reaches_both_peers_and_resets(monkeypatch):
    cfg, c, _, _ = story57(monkeypatch)
    pipe = RacePipeline(Mock(next_stream_sequence=Mock(side_effect=range(1, 30))))
    pipe.reset_session("session", reason="initial")

    def publish(idx, lap, gap):
        pipe.capture_context(
            race=RaceState(connected=True, player_car_idx=0, lap=lap),
            bio=BioState(),
            story=None,
            telemetry_data=None,
            captured_monotonic_ms=1000,
            language="en",
            commentary_enabled=True,
            director_57=True,
        )
        e = source(event(idx, "HUNTING", gap=gap))
        e.subject = replace(e.subject, car_id="0")
        return pipe.publish_envelopes([e], source="event_engine", accepted_monotonic_ms=1000)

    publish(1, 2, 1.8)
    b = publish(2, 12, 0.5)
    p = projected(b)
    assert dict(p.race_fields)["first_duel_lap"] == 2
    assert p.race_fields == b.events[0].director_fields
    body = c._body(cfg, p)
    packet = json.loads(body["messages"][1]["content"])
    assert packet["race_story"]["first_duel_lap"] == 2
    assert packet["max_words"] == 12
    assert not any(line in json.dumps(body) for line in p.allowed)
    pipe.reset_run(1)
    assert dict(projected(publish(3, 14, 0.6)).race_fields)["first_duel_lap"] == 14


def test_pace_recovery_and_malformed_input():
    h = RaceHistory()

    def add(idx, beat, **m):
        e = source(race(idx, beat, **m))
        return dict(h.observe(e, hero=0, lap=idx))

    add(1, "LAP_COMPLETE", lap=1, lapTime=75.1)
    assert add(2, "LAP_COMPLETE", lap=2, lapTime=74.1)["pace_change"] == "quicker"
    assert "pace_change" not in add(3, "LAP_COMPLETE", lap=3, lapTime=-1)
    add(4, "INCIDENT_AFTERMATH", kind="stopped")
    assert add(5, "BACK_UNDER_WAY")["recovery"] == "after_stop"


@pytest.mark.asyncio
async def test_no_forced_comment_for_still_rolling(monkeypatch):
    from irswitch.events.commentary_model import ModelSkip

    _, c, _, _ = story57(monkeypatch)
    post = Mock()
    monkeypatch.setattr(c, "_post", post)
    assert isinstance(await c.realize(projected(race(1, "INCIDENT_AFTERMATH"))), ModelSkip)
    post.assert_not_called()
    assert c.status()["lastAttempt"]["reason"] == "director_skip"
    await c.close()


def test_comparison_requires_digits_and_direction():
    from irswitch.events.director_delivery import brief_57, check_57

    p = projected(race(1, "LAP_COMPLETE", lap=6, lapTime=74.1, bestLap=74.08, deltaToBest=0.02))
    packet = brief_57(p, (), 0)
    assert check_57("Buchtanen is half a hundredth slower than his best.", p, packet)
    assert not check_57("Buchtanen is 0.02 seconds slower than his best.", p, packet)


@pytest.mark.asyncio
async def test_remote_original_reaches_speech_with_actor_and_limit(monkeypatch):
    cfg, c, sink, rt = story57(monkeypatch)

    async def post(body, *args):
        data = json.loads(body["messages"][1]["content"])
        assert data["max_words"] == 8 and data["now"]["new_position"] == 6
        return {
            "choices": [
                {"finish_reason": "stop", "message": {"content": "Up to P6 goes Buchtanen."}}
            ]
        }

    monkeypatch.setattr(c, "_post", post)
    send(rt, event(1, "POSITION_GAINED"))
    await drain(rt, 20)
    assert c.status()["lastAttempt"]["reason"] == "accepted_director_story_57"
    assert [u.text for u in sink.spoken] == ["Up to P6 goes Buchtanen."]
    await c.close()
    await rt.wait_effects_idle()


@pytest.mark.asyncio
async def test_prepared_audio_text_is_single_use_and_never_stale(monkeypatch):
    cfg, c, _, _ = story57(monkeypatch)
    calls = []

    async def post(*args):
        calls.append(1)
        return {
            "choices": [
                {"finish_reason": "stop", "message": {"content": "Up to P6 goes Buchtanen."}}
            ]
        }

    monkeypatch.setattr(c, "_post", post)
    p = projected(event(1, "POSITION_GAINED"))
    assert c.prepare(p)
    await asyncio.sleep(0.02)
    assert await c.realize(p) == "Up to P6 goes Buchtanen."
    assert len(calls) == 1
    newer = projected(event(2, "POSITION_GAINED"))
    assert c.prepare(newer)
    await asyncio.sleep(0.02)
    c._clock = lambda: newer.expires_ms / 1000 + 1
    assert await c.realize(newer) is None
    await c.close()


@pytest.mark.asyncio
async def test_two_sentence_finish_is_verified_and_only_earlier_position_is_allowed(monkeypatch):
    cfg, c, sink, rt = story57(monkeypatch)
    batch = race(1, "FINISH")
    batch = replace(
        batch, events=(replace(batch.events[0], director_fields=(("best_observed_position", 4),)),)
    )
    line = "Buchtanen finishes in P7. Earlier Buchtanen ran as high as P4."

    async def post(*args):
        return {"choices": [{"finish_reason": "stop", "message": {"content": line}}]}

    monkeypatch.setattr(c, "_post", post)
    send(rt, batch)
    await drain(rt, 20)
    assert [u.text for u in sink.spoken] == [line]
    p = projected(batch)
    from irswitch.events.director_delivery import check_57

    assert check_57(line.replace("P4", "P1"), p, c._story(p))
    assert check_57(line.replace("ran", "started"), p, c._story(p))
    assert check_57(line.replace("Earlier Buchtanen ran", "Earlier Mori ran"), p, c._story(p))
    for bad in [
        line.replace("finishes", "started"),
        line.replace("finishes", "takes the grid"),
        line.replace("ran as high as", "was never in"),
        line.replace("P4.", "P4 for 4 laps."),
        line.replace("P4.", "P4 for the entire race."),
    ]:
        assert check_57(bad, p, c._story(p))
    await c.close()
    await rt.wait_effects_idle()


def test_expiry_after_synthesis_blocks_only_unstarted_speech(monkeypatch):
    import time
    from contextlib import nullcontext

    from irswitch.commentary import tts
    from irswitch.events.narrative_tts_bridge import _bridge_utterance
    from irswitch.overlay.settings import CommentarySettings

    p = projected(race(1, "FINISH"))
    moved = False
    token = {"microplan": p.to_dict(), "director57": True, "obsolete": lambda: moved}
    line = "Buchtanen finishes in P7. Earlier Buchtanen ran as high as P4."
    u = _bridge_utterance(line, token, locale="en")
    assert u.source_event == p.event_id
    assert u.start_by_ms == p.expires_ms
    monkeypatch.setattr(tts, "duck_for_speech", lambda *_: nullcontext(Mock()))
    voice = tts.ProcessTtsSink(settings=replace(CommentarySettings(), tts_backend="supertonic"))
    parts = []

    def synth(text, **kwargs):
        nonlocal moved
        parts.append(text)
        moved = True
        return tts.TtsResult("supertonic", not kwargs["cancelled"]())

    monkeypatch.setattr(tts, "speak_text", synth)
    voice._speak(u)
    assert len(parts) == 1 and not voice.last_result.spoken
    parts.clear()
    voice._speak(replace(u, obsolete=None, start_by_ms=int(time.monotonic() * 1000) + 5000))
    assert len(parts) == 2 and voice.last_result.spoken
    # SAPI and eSpeak check cancellation while their subprocess is speaking.
    # A start deadline cannot interrupt an utterance already in progress.
    parts.clear()
    moved = False
    voice.settings = replace(voice.settings, tts_backend="sapi")
    voice._speak(u)
    assert len(parts) == 1 and voice.last_result.spoken


@pytest.mark.asyncio
async def test_failed_pcm_is_not_played_history(monkeypatch):
    from irswitch.commentary.tts import ProcessTtsSink, TtsResult
    from irswitch.events.narrative_tts_bridge import build_tts_effect
    from irswitch.overlay.settings import CommentarySettings

    sink = ProcessTtsSink(settings=replace(CommentarySettings(), tts_backend="supertonic"))
    monkeypatch.setattr(
        sink,
        "enqueue",
        lambda u: sink._results.update({u.event_id: TtsResult("supertonic", False)}),
    )
    worker = build_tts_effect(sink, backend="supertonic")
    p = projected(event(1, "HUNTING"))
    token = {
        "utteranceId": "u",
        "utteranceOrdinal": 1,
        "backendGeneration": 1,
        "dispatchGeneration": 1,
        "text": p.allowed[0],
        "microplan": p.to_dict(),
        "director57": True,
    }
    assert [c.kind async for c in worker(token)] == ["SPEECH_FAILED"]


def test_new_position_or_epoch_invalidates_queued_result(monkeypatch):
    _, _, _, rt = story57(monkeypatch)
    for i, corrected in enumerate(
        [race(2, "FIELD_FACT", position=10, runEpoch=1), race(4, "HUNTING", runEpoch=2)]
    ):
        send(rt, race(1 + i * 2, "POSITION_GAINED", runEpoch=1))
        rt.reduce_next()
        assert any(p.beat_id == "POSITION_GAINED" for p in rt._current_microplans.values())
        send(rt, corrected)
        rt.reduce_next()
        assert not any(p.beat_id == "POSITION_GAINED" for p in rt._current_microplans.values())


def test_same_class_from_green_through_finish():
    h = RaceHistory()
    h.observe(
        source(race(1, "SESSION_FLAG", kind="green")), hero=0, lap=1, position=13, class_position=3
    )
    bad = source(race(2, "POSITION_GAINED", oldPosition=3, newPosition=1, direction="loss"))
    assert not h.observe(bad, hero=0, lap=1, position=11, class_position=1)
    move = source(race(3, "POSITION_GAINED", oldPosition=3, newPosition=2))
    assert dict(h.observe(move, hero=0, lap=1, position=12, class_position=2))["net_places"] == 1
    end = race(4, "FINISH", position=13, classPosition=3)
    fields = h.observe(source(end), hero=0, lap=2, position=13, class_position=3)
    assert dict(fields)["best_observed_position"] == 2
    assert dict(fields)["net_places"] == 0 and dict(fields)["class_finish"] == 3
    plan = projected(replace(end, events=(replace(end.events[0], director_fields=fields),)))
    assert dict(plan.input_fields)["finish_position"] == 3
    replacement = source(race(5, "FINISH", position=14, classPosition=4))
    replacement.subject = replace(replacement.subject, display_name="New")
    assert "net_places" not in dict(h.observe(replacement, hero=0, lap=3, class_position=4))


def test_previous_lap_and_personal_best_are_distinct():
    from irswitch.events.director_delivery import brief_57, check_57

    p = projected(race(1, "LAP_COMPLETE", lap=2, lapTime=73.1, bestLap=72, deltaToBest=1.1))
    p = replace(p, race_fields=(("pace_change", "quicker"),))
    packet = brief_57(p, (), 0)
    assert not check_57("Buchtanen is quicker than the previous lap.", p, packet)
    assert check_57("Buchtanen is slower than the lap before.", p, packet)
    assert check_57("Buchtanen is quicker than the personal best.", p, packet)


@pytest.mark.parametrize("kind", ["POSITION_LOST", "FINISH"])
def test_corrected_position_survives_obsolete_synthesis(monkeypatch, kind):
    import time

    from irswitch.contracts.command import NarrativeCommand
    from irswitch.events.narrative_realization_bridge import realization_result_payload
    from irswitch.events.narrative_tts_bridge import _tts_callback

    _, _, _, rt = story57(monkeypatch)
    send(rt, race(1, "POSITION_GAINED"))
    rt.reduce_next()
    t = rt.current_realization_token()
    now = int(time.monotonic() * 1000)
    text = t["microplan"]["allowed"][0]
    rt.admit(
        NarrativeCommand.realization_result(
            "test:ok",
            "REALIZATION_SUCCEEDED",
            now,
            request_id=t["requestId"],
            request_ordinal=t["requestOrdinal"],
            dispatch_generation=t["dispatchGeneration"],
            result=realization_result_payload(t, text, backend="authored"),
        )
    )
    rt.reduce_next()
    u = rt.current_utterance_token()
    assert u
    send(rt, race(2, kind))
    rt.reduce_next()
    assert not rt._microplan_is_current(u, now_ms=now)
    rt.admit(_tts_callback("SPEECH_FAILED", u, mono_ms=now, backend="null", worker_sequence=1))
    rt.reduce_next()
    assert rt.current_realization_token()["microplan"]["beat_id"] == kind


@pytest.mark.asyncio
async def test_history_crosses_the_overlay_wire_independently():
    from unittest.mock import AsyncMock

    from irswitch.overlay.consumer import OverlayConsumer
    from irswitch.overlay.i18n import copy_catalog_for_renderer

    b = race(1, "BATTLE_FOR_POSITION")
    fields = RaceHistory().observe(source(b), hero=0, lap=8)
    b = replace(b, events=(replace(b.events[0], audiences=("overlay",), director_fields=fields),))
    bus = Mock(publish_event=AsyncMock())
    await OverlayConsumer(Mock(), bus)._publish_batch(b)
    wire = bus.publish_event.await_args.args[0]
    assert wire["director57"]["closer_side"] == "behind"
    assert wire["format"] == "v4"
    assert copy_catalog_for_renderer("cs")["broadcast.closest_rear"] == "BLÍŽ JE SOUPEŘ VZADU"
    assert copy_catalog_for_renderer("en")["broadcast.closest_rear"] == "CLOSER BEHIND"


def test_no_instruction_leaks_or_wrong_unattributed_recap():
    from irswitch.events.director_delivery import brief_57, check_57

    p = projected(race(1, "INCIDENT_AFTERMATH", kind="rejoined", surface=3, tow=False))
    assert check_57("Car rejoined, Buchtanen, P notation pending.", p, brief_57(p, (), 0))
    p = replace(projected(race(2, "FINISH")), race_fields=(("best_observed_position", 4),))
    lead = "Buchtanen finished in P7. "
    assert not check_57(lead + "The earlier best observed position was P4.", p, brief_57(p, (), 0))
    for who in ("His", "Her", "Their"):
        assert not check_57(
            lead + who + " earlier best observed position was P4.", p, brief_57(p, (), 0)
        )
        assert check_57(
            lead + who + " earlier best observed position was P3.", p, brief_57(p, (), 0)
        )
    assert check_57(lead + "Mori earlier ran in P4.", p, brief_57(p, (), 0))


def test_trio_order_is_current_only_without_timing_claims():
    from irswitch.events.director_memory import confirmed_order

    p = projected(race(1, "BATTLE_FOR_POSITION"))
    update = projected(race(2, "BATTLE_FOR_POSITION", frontGap=0.64))
    assert confirmed_order(p, update, p.allowed[0])
    assert not confirmed_order(p, update, "Alex holds P7, Mori 0.71 seconds ahead, Vega behind.")
    assert not confirmed_order(p, replace(update, actors=update.actors[::-1]), p.allowed[0])
    assert not confirmed_order(
        p, replace(update, input_fields=(("current_position", 8),)), p.allowed[0]
    )


def test_measured_gain_keeps_its_role():
    from irswitch.events.director_delivery import brief_57, check_57

    p = projected(event(1, "HUNTING", gap=1.48))
    p = replace(p, input_fields=p.input_fields + (("gap_reduction_seconds", 0.37),))
    for template in (
        "Buchtanen gains on Mori by {} seconds.",
        "Buchtanen claws back {} seconds on Mori.",
        "Buchtanen closes on Mori by {} seconds.",
        "Buchtanen has cut Mori’s gap by {} seconds.",
    ):
        assert not check_57(template.format(0.37), p, brief_57(p, (), 0))
        assert check_57(template.format(1.48), p, brief_57(p, (), 0))
    p = projected(race(2, "LAP_COMPLETE", lap=1))
    packet = brief_57(p, (), 0)
    assert packet["angle"] == "lap_time"
    assert check_57("Buchtanen completes a lap, with no comparison supplied.", p, packet)


def test_same_tick_activation_preserves_duel_turn_without_renewing_it():
    history = RaceHistory()

    def observe(seq, kind, phase, stamp, key):
        e = source(event(seq, kind, phase=phase, correlation=key))
        e.monotonic_ms = stamp
        return dict(history.observe(e, hero=0, lap=7))

    observe(1, "HUNTED", "ENTER", 100, "rear")
    assert observe(2, "HUNTING", "ENTER", 200, "front")["duel_turn"] == "now_ahead"
    assert observe(3, "HUNTING", "ACTIVE", 200, "front")["duel_turn"] == "now_ahead"
    assert observe(4, "HUNTING", "UPDATE", 4500, "front")["duel_turn"] == "now_ahead"
    assert "duel_turn" not in observe(5, "HUNTING", "UPDATE", 4700, "front")
    assert observe(6, "HUNTED", "ENTER", 4800, "rear2")["duel_turn"] == "now_behind"
    assert "duel_turn" not in observe(7, "HUNTED", "UPDATE", 4900, "rear3")
