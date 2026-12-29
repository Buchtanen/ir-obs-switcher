"""Race editorial choices cross the normal 5.7 transport, reducer and TTS bridge."""

import json
from dataclasses import replace

import pytest
from test_director_56 import event, send
from test_director_57 import source, story57
from test_director_race_feedback import race
from test_director_story import projected
from test_remote_commentary_runtime import drain

from irswitch.events.director_57 import RaceHistory
from irswitch.events.director_delivery import brief_57, check_57, system_57
from irswitch.events.director_memory import DirectorMemory
from irswitch.events.narrative_tts_bridge import _bridge_utterance
from irswitch.events.stream import freeze_accepted_event


def attach(b, fields):
    return replace(b, events=(replace(b.events[0], director_fields=fields),))


def test_revisit_needs_a_new_observation_and_a_quiet_lane():
    h = RaceHistory()
    b = race(1, "FIELD_FACT", position=30, lap=1)
    first = source(b)
    assert not h.observe(first, hero=0, lap=1)
    next_check = source(race(2, "FIELD_FACT", position=30, lap=1))
    next_check.monotonic_ms = first.monotonic_ms + 38000
    fields = h.observe(next_check, hero=0, lap=1)
    assert dict(fields)["prior_check_seconds"] == 38
    p = projected(attach(b, fields))
    previous = projected(b)
    memory = DirectorMemory()
    memory.played(previous, 1000)
    assert memory.repeats(p, 39000)
    memory.editorial = True
    assert memory.repeats(p, 16000)
    assert not memory.repeats(p, 39000)
    assert memory.repeats(previous, 39000)
    memory.played(p, 39000)
    assert memory.repeats(p, 77000)
    assert "prior_check_seconds" not in dict(
        h.observe(source(race(3, "FIELD_FACT", runEpoch=2)), hero=0, lap=2)
    )


def test_lap_analysis_checks_each_comparison_independently():
    p = projected(race(1, "LAP_COMPLETE", lapTime=73.1, lap=3, bestLap=72, deltaToBest=1.1))
    p = replace(p, race_fields=(("pace_change", "quicker"), ("previous_lap_delta", 1.0)))
    packet = brief_57(p, (), 0)
    assert packet["max_words"] > 24 and "two sentences" in system_57(packet).lower()
    lead = "Across the line, Buchtanen clocks 1:13.100 on lap 3. "
    line = lead + "That is 1 second quicker than the previous lap."
    assert not check_57(line, p, packet)
    for wrong in (
        "That is 1 second slower than the previous lap.",
        "That is 1 second quicker than the personal best.",
        "That is 5 seconds quicker than the previous lap.",
        "That is 1 second quicker after a pass.",
        "The previous lap was 1 second quicker.",
        "That is 1 second quicker than the previous lap on fresh rubber.",
        "That is 1 second quicker than the previous lap. It is a record.",
    ):
        assert check_57(lead + wrong, p, packet)
    assert check_57(line.replace("1:13.100", "1:12.300"), p, packet)
    assert check_57(line.replace("That is", "Mori is"), p, packet)
    best = replace(p, race_fields=())
    assert check_57(lead + "His personal best is 1.1 seconds slower.", best, brief_57(best, (), 0))
    p = replace(p, race_fields=(("pace_change", "slower"), ("previous_lap_delta", 0.073)))
    assert not check_57(
        lead + "That is 0.073 seconds slower than the previous lap.", p, brief_57(p, (), 0)
    )


@pytest.mark.asyncio
async def test_long_form_at_the_real_speech_boundary(monkeypatch):
    cfg, c, sink, rt = story57(monkeypatch)
    batch = attach(race(1, "FIELD_FACT", lap=10, position=30), (("best_observed_position", 26),))
    line = "On lap 10, Buchtanen is running in P30. Earlier in this race the best position we saw was P26."
    requests = []

    async def post(body, *args):
        requests.append(body)
        return {"choices": [{"finish_reason": "stop", "message": {"content": line}}]}

    monkeypatch.setattr(c, "_post", post)
    send(rt, batch)
    await drain(rt, 20)
    assert [u.text for u in sink.spoken] == [line]
    assert sink.spoken[0].recap
    assert requests[0]["max_tokens"] == 512
    assert json.loads(requests[0]["messages"][1]["content"])["max_words"] >= 32
    p = projected(batch)
    assert not any(t in json.dumps(requests) for t in p.allowed)
    for bad in (
        line.replace("P26", "P28"),
        line.replace("P30", "P26"),
        line.replace("Earlier", "On the grid earlier"),
        line.replace("was P26", "was P26 after a penalty"),
        line.replace("is running in", "started in"),
        line.split(". ")[0] + ". The other driver's earlier best position was P26.",
    ):
        assert check_57(bad, p, c._story(p))
    await c.close()
    await rt.wait_effects_idle()


def test_single_actor_openings_and_unsupported_duel_duration(monkeypatch):
    cfg, c, _, _ = story57(monkeypatch)
    p = projected(event(1, "HUNTING", gap=0.4))
    c.note_selection(p, "Buchtanen is closing on Mori.", generated=True)
    c.note_spoken(p)
    for plan in (
        p,
        projected(event(2, "POSITION_GAINED")),
        projected(race(3, "FIELD_FACT", position=28)),
    ):
        packet = c._story(plan)
        assert "name" in system_57(packet).lower()
        assert "opening" in packet
        assert "driver first" not in packet["delivery"]
        assert "Buchtanen is closing on Mori." not in json.dumps(packet)
    assert check_57("Buchtanen is hunting Mori, closing the gap with every run.", p, c._story(p))
    assert check_57("Mori is chasing Buchtanen.", p, c._story(p))
    assert not _bridge_utterance(
        "A. B.", {"utteranceId": "u", "director57": True, "microplan": p.to_dict()}, locale="en"
    ).recap


def pit(sequence, kind, phase="UPDATE", **metrics):
    batch = race(sequence, kind)
    e = source(batch)
    e.correlation_id = "pit:1"
    e.target = None
    e.phase = phase
    e.metrics = {"onPitRoad": kind == "PIT_STOPPED", "entryPosition": 30, "runEpoch": 1, **metrics}
    item = freeze_accepted_event(
        e, audiences=("commentary",), source="event_engine", source_ordinal=0
    )
    return replace(batch, events=(item,))


def test_pit_checkpoint_is_bounded_and_does_not_claim_service_time():
    h = RaceHistory()
    b = pit(1, "PIT_STOPPED", pitDurationProxy=785.5)
    e = source(b)

    def observe(at):
        e.monotonic_ms = at
        return h.observe(e, hero=0, lap=9)

    assert not observe(0)
    assert not observe(33000)  # no contiguous updates
    for at in range(34000, 65000, 1000):
        assert not observe(at)
    fields = observe(65000)
    p = projected(attach(b, fields))
    packet = brief_57(p, (), 0)
    assert not check_57("Still stationary in the pit lane is Buchtanen.", p, packet)
    assert "785" not in json.dumps(packet)
    assert check_57("Buchtanen is stopped for 32 seconds in the pits.", p, packet)
    assert check_57("Buchtanen has finished repairs in the pit lane.", p, packet)
    assert check_57(
        "Buchtanen is not stopped in the pit lane. The entry position was P30.", p, packet
    )
    assert check_57(
        "Buchtanen has been stationary in the pits for 30 laps. The entry position was P30.",
        p,
        packet,
    )
    for at in range(66000, 70000, 1000):
        assert observe(at) == fields
    assert not observe(70000)
    end = pit(2, "PIT_OUTCOME", "RESULT", exitPosition=30, positionDelta=0)
    out = source(end)
    out.monotonic_ms = 71000
    outcome = projected(attach(end, h.observe(out, hero=0, lap=9)))
    packet = brief_57(outcome, (), 0)
    assert not check_57(
        "Out of the pit lane, Buchtanen is P30. The entry position was also P30.", outcome, packet
    )
    assert check_57(
        "Out of the pit lane, Buchtanen is P30. The entry position was P28.", outcome, packet
    )


def test_exit_must_keep_the_roles_and_direction():
    p = projected(attach(pit(1, "PIT_OUTCOME", "RESULT", exitPosition=33), (("pit_result", 1),)))
    packet = brief_57(p, (), 0)
    lead = "Buchtanen is leaving the pit lane in P33. "
    assert not check_57(lead + "His entry position was P30.", p, packet)
    assert check_57(lead + "His entry position was also P30.", p, packet)
    assert check_57(lead + "The other driver entered in P30.", p, packet)
    assert check_57(lead.replace("is", "is not") + "His entry position was P30.", p, packet)


def test_no_duration_inferred_from_matching_observations():
    p = projected(
        attach(race(1, "FIELD_FACT", lap=10, position=30), (("prior_check_seconds", 38),))
    )
    packet = brief_57(p, (), 0)
    assert check_57(
        "Buchtanen has been P30 for 10 laps. The last check put him P30 38 seconds ago.", p, packet
    )
    assert not check_57(
        "Lap 10 sees Buchtanen in P30. He was in the same position 38 seconds ago.", p, packet
    )
    for invention in (
        "Smoke curls across the track",
        "The field stretches away",
        "Fighting for grip",
    ):
        assert check_57(
            invention + " as Buchtanen runs P30 on lap 10. He was P30 38 seconds ago.", p, packet
        )


def test_position_after_an_excursion_uses_a_new_reference():
    history = RaceHistory()
    b = race(1, "FIELD_FACT", lap=10, position=30)
    history.observe(source(b), hero=0, lap=10)
    e = source(race(2, "INCIDENT_AFTERMATH", kind="rejoined"))
    e.monotonic_ms = history.last_ms + 9000
    history.observe(e, hero=0, lap=10)
    fresh = source(b)
    fresh.monotonic_ms = history.last_ms + 33000
    assert "prior_check_seconds" not in dict(history.observe(fresh, hero=0, lap=10))


@pytest.mark.parametrize("by_index", [False, True])
def test_keep_a_short_position_call_near_a_duel(monkeypatch, by_index):
    _, client, _, _ = story57(monkeypatch)
    previous = projected(event(1, "HUNTING"))
    if by_index:
        previous = replace(previous, actors=(("0", previous.subject), previous.actors[1]))
    client.note_selection(previous, "Closing quickly, Buchtanen hunts Mori.", generated=True)
    client.note_spoken(previous)
    p = projected(
        attach(race(2, "FIELD_FACT", lap=4, position=30), (("best_observed_position", 27),))
    )
    assert "comparison" not in client._story(p)
    assert client._story(p)["max_words"] == 12
    assert client._body(client._settings(), p)["max_tokens"] == 256
    assert check_57(
        "Pressure flips, Buchtanen hunts Mori, finding the way through.",
        previous,
        client._story(previous),
    )


def test_revisit_can_put_the_last_completed_lap_in_context():
    h = RaceHistory()
    b = race(2, "FIELD_FACT", lap=8, position=26)
    h.observe(source(race(1, "LAP_COMPLETE", lapTime=95.9332, lap=7)), hero=0, lap=8)
    t = h.last_ms + 1000
    for i, lap in enumerate([8, 8, 9]):
        e = source(b)
        e.metrics["lap"] = lap
        e.monotonic_ms = t + 38000 * i
        fields = h.observe(e, hero=0, lap=lap)
        if i != 1:
            assert "prior_lap_time" not in dict(fields)
            continue
        p = projected(attach(b, fields))
        packet = brief_57(p, (), 0)
        assert packet["comparison"]["lap_time"] == "1:35.933"
        line = "On lap 8, Buchtanen runs P26. The previous lap took 1:35.933."
        assert not check_57(line, p, packet)
        for bad in (
            "The next lap",
            "The personal best",
            "His rival's previous lap",
            "His team-mate's previous lap",
            "The previous lap under a safety car",
            "The previous lap in qualifying",
        ):
            assert check_57(line.replace("The previous lap", bad), p, packet)
        assert check_57(line.replace("1:35.933", "1:35.934"), p, packet)
        assert check_57(line.replace("1:35.933", "1:35.933 minutes"), p, packet)


def test_leading_gain_is_not_the_remaining_gap():
    p = projected(event(1, "HUNTING", gap=1.48))
    plain = p
    p = replace(p, input_fields=p.input_fields + (("gap_reduction_seconds", 0.37),))
    for line in (
        "A 0.37-second gain for Buchtanen against Mori.",
        "0.37 seconds gained, Buchtanen closes on Mori.",
    ):
        assert not check_57(line, p, brief_57(p, (), 0))
        assert check_57(line.replace("0.37", "1.48"), p, brief_57(p, (), 0))
        assert check_57(line.replace("0.37", "1.48"), plain, brief_57(plain, (), 0))


def test_true_observation_needs_no_superlative():
    p = projected(
        attach(race(1, "FIELD_FACT", lap=11, position=30), (("best_observed_position", 26),))
    )
    packet = brief_57(p, (), 0)
    line = "On lap 11, Buchtanen is P30. He previously ran P26."
    assert not check_57(line, p, packet)
    assert check_57(line.replace("previously ran", "previously ran as low as"), p, packet)
    assert check_57(line.replace("previously ran", "previously ran last in"), p, packet)
    p = projected(attach(race(2, "FINISH", position=30), (("best_observed_position", 26),)))
    assert not check_57(
        "Buchtanen finishes P30. The earlier best observed was P26.", p, brief_57(p, (), 0)
    )


def test_new_lap_after_gain_still_has_a_short_update_in_a_duel(monkeypatch):
    _, client, _, _ = story57(monkeypatch)
    for kind in ("POSITION_GAINED", "HUNTED"):
        p = projected(event(1, kind))
        client.note_selection(p, p.allowed[0], generated=False)
        client.note_spoken(p)
    p = projected(attach(race(3, "FIELD_FACT", position=6, lap=8), (("baseline_position", 10),)))
    packet = client._story(p)
    assert "silence" not in packet and packet["max_words"] == 12
    assert "silence" in client._story(replace(p, race_fields=()))


def test_refresh_during_build_then_synthesis_retains_only_the_valid_pursuit():
    from irswitch.events.director_memory import confirmed_order, update_battle

    def pursuit(seq, gap, change=None):
        x = event(seq, "HUNTING", phase="UPDATE", correlation="front", gap=gap)
        fields = (("current_lap", 4),)
        if change:
            fields += (("gap_change", change),)
        return projected(attach(x, fields))

    p = pursuit(1, 0.70)
    q = update_battle(p, pursuit(2, 0.61, "closing"), phase="UPDATE")
    assert not q.input_fields and "gap_change" not in dict(q.race_fields)
    update = pursuit(3, 0.52, "closing")
    assert update_battle(q, update, phase="UPDATE") == q
    line = "Closing fast, Buchtanen is hunting Mori."
    assert confirmed_order(q, update, line)
    assert not confirmed_order(q, update, "Buchtanen trails Mori by 0.61 seconds.")
    assert not confirmed_order(q, pursuit(4, 0.7, "opening"), line)
    widening = pursuit(5, 0.83, "opening")
    assert update_battle(pursuit(4, 0.7, "opening"), widening, phase="UPDATE") == widening
    assert not confirmed_order(q, replace(update, actors=update.actors[::-1]), line)
    assert not confirmed_order(q, replace(update, race_fields=(("current_lap", 5),)), line)
    assert not confirmed_order(
        q, replace(update, race_fields=(("current_lap", 4), ("duel_turn", "now_ahead"))), line
    )


@pytest.mark.asyncio
async def test_opening_gap_cancels_the_closing_claim_and_its_fallback(monkeypatch):
    from unittest.mock import AsyncMock

    _, client, sink, rt = story57(monkeypatch)
    remote = AsyncMock(side_effect=RuntimeError("should not be called"))
    monkeypatch.setattr(client, "_post", remote)
    for i, gap in enumerate((0.3, 0.42, 0.53)):
        b = event(i + 1, "HUNTING", phase="UPDATE", correlation="front", gap=gap)
        if i:
            b = attach(b, (("gap_change", "opening"),))
            assert client._story(projected(b))["silence"] == "gap_opening"
        send(rt, b)
        rt.reduce_next()
        assert bool(rt.current_realization_token()) == (i == 0)
    await drain(rt, 20)
    assert not sink.spoken
    remote.assert_not_called()
    await client.close()
    await rt.wait_effects_idle()


@pytest.mark.parametrize("kind", ["PIT_STOPPED", "PIT_OUTCOME"])
def test_frozen_pit_beats_do_not_leak_into_56(monkeypatch, kind):
    cfg, client, _, rt = story57(monkeypatch)
    monkeypatch.setattr(client, "_settings", lambda: replace(cfg, wording_policy="director_story"))
    send(
        rt,
        attach(
            pit(1, kind, "RESULT" if kind == "PIT_OUTCOME" else "UPDATE", exitPosition=30),
            (("pit_result", 1), ("pit_checkpoint", 1)),
        ),
    )
    rt.reduce_next()
    assert rt.current_realization_token() is None


@pytest.mark.parametrize("stage", ["field", "trio", "stopped", "speaking"])
def test_changed_rank_and_pit_exit_survive_pending_audio(monkeypatch, stage):
    import time

    from irswitch.contracts.command import NarrativeCommand
    from irswitch.events.narrative_realization_bridge import realization_result_payload
    from irswitch.events.narrative_tts_bridge import _tts_callback

    _, _, _, rt = story57(monkeypatch)
    if stage == "field":
        initial = attach(
            race(1, "FIELD_FACT", position=30, lap=10), (("best_observed_position", 26),)
        )
        fresh = race(2, "POSITION_GAINED", oldPosition=30, newPosition=29)
    elif stage == "trio":
        initial = race(1, "BATTLE_FOR_POSITION")
        e = source(initial)
        e.subject = replace(e.subject, display_name="Buchtanen")
        item = freeze_accepted_event(
            e, audiences=("commentary",), source="event_engine", source_ordinal=0
        )
        initial = replace(initial, events=(item,))
        fresh = race(2, "POSITION_GAINED")
        assert projected(fresh).actors[0][0] == "player"
    else:
        initial = attach(pit(1, "PIT_STOPPED"), (("pit_checkpoint", 1),))
        fresh = attach(pit(2, "PIT_OUTCOME", "RESULT", exitPosition=33), (("pit_result", 1),))
    send(rt, initial)
    rt.reduce_next()
    t = rt.current_realization_token()
    now = int(time.monotonic() * 1000)
    rt.admit(
        NarrativeCommand.realization_result(
            "test:ok",
            "REALIZATION_SUCCEEDED",
            now,
            request_id=t["requestId"],
            request_ordinal=t["requestOrdinal"],
            dispatch_generation=t["dispatchGeneration"],
            result=realization_result_payload(t, t["microplan"]["allowed"][0], backend="authored"),
        )
    )
    rt.reduce_next()
    u = rt.current_utterance_token()
    assert u
    if stage == "speaking":
        rt.admit(
            _tts_callback("PLAYBACK_ACCEPTED", u, mono_ms=now, backend="null", worker_sequence=1)
        )
        rt.reduce_next()
    send(rt, fresh)
    rt.reduce_next()
    assert not rt._microplan_is_current(u, now_ms=now)
    rt.admit(
        _tts_callback(
            "SPEECH_COMPLETED" if stage == "speaking" else "SPEECH_FAILED",
            u,
            mono_ms=now,
            backend="null",
            worker_sequence=2,
        )
    )
    rt.reduce_next()
    assert rt.current_realization_token()["microplan"]["beat_id"] == source(fresh).event_type
