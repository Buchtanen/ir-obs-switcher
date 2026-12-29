"""Cross the reducer, voice-start gate and remote wording boundary without a network."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from test_director_56 import enabled, event, send
from test_director_race_feedback import plan, race
from test_remote_commentary_runtime import drain

from irswitch.contracts.command import NarrativeCommand
from irswitch.contracts.config import parse_commentary_mapping
from irswitch.events.commentary_microplan import Microplan
from irswitch.events.director_59 import brief_59, check_59, fallback_59
from irswitch.events.director_arc import RaceArc, correct_snapshots, with_opponent
from irswitch.events.narrative_realization_bridge import realization_result_payload


def live(monkeypatch, response=""):
    cfg, client, sink, rt = enabled(monkeypatch)
    cfg = replace(cfg, wording_policy="director_story_59")
    monkeypatch.setattr(client, "_settings", lambda: cfg)
    requests = []

    async def post(body, *args):
        requests.append(body)
        return {"choices": [{"finish_reason": "stop", "message": {"content": response}}]}

    monkeypatch.setattr(client, "_post", post)
    return client, sink, rt, requests


def test_profile(monkeypatch):
    client, _, _, _ = live(monkeypatch)
    assert parse_commentary_mapping(
        {"commentary.llm.wording_policy": "director_story_59"},
        repository_root=Path(__file__).resolve().parents[1],
    ).valid
    assert client.status()["profile"] == "Director/5.9"
    for change in ({"director_56": False}, {"enabled": False}, {"provider": "local"}):
        assert replace(client.settings(), **change).effective_wording_policy == "strict"


@pytest.mark.parametrize("kind", ["HUNTING", "HUNTED", "BATTLE_FOR_POSITION", "OVERTAKE"])
@pytest.mark.parametrize("phase", ["EXIT", "UPDATE", "CORRECT"])
def test_before_first_pcm(monkeypatch, kind, phase):
    _, _, rt, _ = live(monkeypatch)

    def batch(seq, phase):
        if kind in {"OVERTAKE", "BATTLE_FOR_POSITION"}:
            from irswitch.events.stream import freeze_accepted_event, thaw_envelope

            b = race(seq, kind, oldPosition=8, newPosition=7, frontGap=0.5 / seq)
            e = thaw_envelope(b.events[0].envelope)
            if kind == "BATTLE_FOR_POSITION":
                e.subject = replace(e.subject, display_name="Buchtanen")
            e.phase, e.correlation_id = phase, "same"
            return replace(
                b,
                events=(
                    freeze_accepted_event(
                        e, audiences=("commentary",), source="event_engine", source_ordinal=0
                    ),
                ),
            )
        return event(seq, kind, correlation="same", phase=phase, gap=0.5 / seq)

    send(rt, batch(1, "RESULT" if kind == "OVERTAKE" else "ENTER"))
    rt.reduce_next()
    token = rt.current_realization_token()
    plan = Microplan.from_dict(token["microplan"])
    text = fallback_59(plan)
    now = plan.expires_ms - 4100
    rt.admit(
        NarrativeCommand.realization_result(
            "r",
            "REALIZATION_SUCCEEDED",
            now,
            request_id=token["requestId"],
            request_ordinal=token["requestOrdinal"],
            dispatch_generation=token["dispatchGeneration"],
            result=realization_result_payload(token, text),
        )
    )
    assert "realization_committed" in rt.reduce_next().effects
    send(rt, event(2, "POSITION_LOST") if phase == "CORRECT" else batch(2, phase))
    rt.reduce_next()
    assert rt._microplan_is_current(rt._utterance, now_ms=now + 450) == (phase != "CORRECT")
    assert not rt._microplan_is_current(rt._utterance, now_ms=plan.expires_ms)


@pytest.mark.asyncio
async def test_whole_story_at_finish(monkeypatch):
    response = (
        "P9 at the flag after a climb from P20. That is a gain of 11 places over the race. "
        "It took 7 of those places on the opening lap alone. "
        "The chase after Mori brought the fight for P10 into focus, and the next step was P9. "
        "That puts the result in perspective after that climb through the field."
    )
    client, sink, rt, requests = live(monkeypatch, response)
    send(rt, race(1, "FINISH", position=9))
    await drain(rt)
    assert len(requests) == 1
    assert "candidate" not in json.dumps(requests)
    assert "P9" in sink.spoken[0].text
    assert sink.spoken[0].text != response  # no evidence of a climb
    await client.close()
    await rt.wait_effects_idle()


def observed(batch, *, lap=1, epoch=1, at=0, **extra):
    return replace(
        plan(batch),
        story_fields=(("session", "RACE"), ("lap_number", lap), ("epoch", epoch)),
        race_fields=tuple(extra.items()),
        expires_ms=5000 + at,
    )


def test_unsaid_pursuit_reaches_finish_without_crossing_epoch():
    arc = RaceArc()
    arc.observe(observed(race(1, "FIELD_FACT", position=7), net_places=3))
    arc.observe(observed(event(2, "HUNTING", gap=2.65), lap=2, at=80000))
    arc.observe(observed(event(3, "HUNTING", gap=0.28), lap=3, at=101000))
    move = with_opponent(observed(event(3, "POSITION_GAINED"), lap=3, at=104000), "9", "Mori")
    assert "chased" not in dict(
        arc.observe(
            replace(move, race_fields=(("opponent_id", "11"), ("opponent", "Mori")))
        ).race_fields
    )
    result = arc.observe(move)
    assert dict(result.race_fields)["chased"] == "Mori"
    assert brief_59(result, (), 104000)["evidence"]["first_deficit_seconds"] == 2.65
    assert brief_59(result, (), 104000)["evidence"]["closest_deficit_before_gain_seconds"] == 0.28
    pressure = arc.observe(observed(event(4, "HUNTED"), lap=3, at=107000))
    assert dict(pressure.race_fields)["behind_previous_side"] == "ahead"
    end = observed(race(5, "FINISH", position=6), at=130000, lap=4, net_places=4)
    finish = arc.observe(end)
    assert finish.expires_ms == end.expires_ms + 7000
    packet = brief_59(finish, (), 130000)
    assert packet["target_seconds"] == [30, 45]
    assert packet["evidence"]["opening_lap_rank"] == 7
    assert packet["evidence"]["his_race_in_order"] == [
        {
            "lap": 3,
            "he_reached": 6,
            "he_had_been_chasing": "Mori",
            "this_rival_later_behind_him": True,
        }
    ]
    assert "Mori" in fallback_59(finish)
    new = arc.observe(observed(event(6, "POSITION_GAINED"), epoch=2, lap=2))
    assert "chased" not in dict(new.race_fields)
    assert not arc.rivals and not arc.milestones and not arc.finished


def test_changing_rival_or_reversing_roles_replaces_the_pending_snapshot():
    old = observed(event(1, "HUNTING"))
    current = {("session", "old"): old}
    correct_snapshots(observed(event(2, "HUNTED", target="Vega")), current)
    assert current
    correct_snapshots(observed(event(3, "HUNTED")), current)
    assert not current
    current[("session", "old")] = old
    battle = observed(race(4, "BATTLE_FOR_POSITION"))
    correct_snapshots(replace(battle, actors=(old.actors[0], *battle.actors[1:])), current)
    assert not current


@pytest.mark.parametrize(
    "kind,text,reason",
    [
        ("HUNTING", "Mori was behind him by a small margin throughout the pursuit.", "rival_side"),
        ("HUNTING", "Mori was chasing him with a very small margin between them.", "wrong_chaser"),
        ("HUNTED", "He had been chasing Mori for a very long time.", "relative_order"),
        ("HUNTING", "Mori was ahead by 1 second when the gap was measured.", "gap"),
        ("HUNTING", "Mori was just ahead as the two began lap 5.", "lap"),
        ("HUNTING", "Hamilton was chasing Mori in the middle of this contest.", "unknown_name"),
    ],
)
def test_opponent_and_units(kind, text, reason):
    p = observed(event(1, kind))
    assert check_59(text, p, brief_59(p, (), 0)) == [reason]


def test_finish_does_not_assign_the_players_rank_to_the_rival():
    f = observed(
        race(1, "FINISH", position=9),
        lap=13,
        first_rank=20,
        change=11,
        opening_rank=13,
        opening_change=7,
        rival_0="Whitaker",
        rank_0=10,
        lap_0=3,
        rival_1="Nash",
        rank_1=9,
        lap_1=8,
        behind_1=1,
    )
    bad = (
        "He finished the race in P9 at the flag. On the opening lap, he was P13, having already made up 7 places. "
        "Whitaker moved into P10 by lap 3, while he was still climbing through the field. "
        "Then Nash reached P9 on lap 8, but he later found himself behind Nash."
    )
    assert check_59(bad, f, brief_59(f, (), 0)) == ["wrong_scorer"]


@pytest.mark.asyncio
async def test_long_remote_finish_reaches_voice_verbatim(monkeypatch):
    response = (
        "P9 at the flag after a climb from P20. That is a gain of 11 places over the race. "
        "Seven of those places came on the opening lap alone, bringing him to P13. "
        "The chase after Mori brought the fight for P10 into focus on lap 3. "
        "He found another place between that chase and the finish."
    )
    client, sink, rt, requests = live(monkeypatch, response)
    b = race(1, "FINISH", position=9)
    extra = (
        ("net_places", 11),
        ("opening_rank", 13),
        ("opening_change", 7),
        ("rival_0", "Mori"),
        ("rank_0", 10),
        ("lap_0", 3),
    )
    send(rt, replace(b, events=(replace(b.events[0], director_fields=extra),)))
    await drain(rt)
    assert len(requests) == 1
    assert response not in json.dumps(requests)
    assert sink.spoken[0].text == response
    assert sink.spoken[0].narrative
    await client.close()
    await rt.wait_effects_idle()


def test_single_incident_point_does_not_replace_a_pending_gain(monkeypatch):
    _, _, rt, _ = live(monkeypatch)
    send(rt, race(1, "OVERTAKE", oldPosition=10, newPosition=9))
    rt.reduce_next()
    token = rt.current_realization_token()
    assert dict(token["microplan"]["input_fields"])["new_position"] == 9
    for b in (event(2, "INCIDENT"), race(3, "INCIDENT_AFTERMATH")):
        send(rt, b)
        rt.reduce_next()
        assert rt.current_realization_token() == token


def test_first_pcm_locks_only_the_current_narrative(monkeypatch):
    from contextlib import nullcontext
    from unittest.mock import Mock

    from irswitch.commentary import tts
    from irswitch.events.narrative_tts_bridge import _bridge_utterance
    from irswitch.overlay.settings import CommentarySettings

    p = plan(race(1, "FINISH", position=9))
    parts = []
    started = []
    line = "First sentence. Second one. Third one. Fourth one. Fifth one."
    u = _bridge_utterance(
        line,
        {
            "microplan": p.to_dict(),
            "director57": True,
            "director59": True,
            "obsolete": lambda: bool(parts),
        },
        locale="en",
    )
    voice = tts.ProcessTtsSink(settings=replace(CommentarySettings(), tts_backend="supertonic"))
    monkeypatch.setattr(tts, "duck_for_speech", lambda *_: nullcontext(Mock()))

    def synth(text, **kwargs):
        assert not kwargs["cancelled"]()
        kwargs["on_signal"](1111)
        parts.append(text)
        return tts.TtsResult("supertonic", True)

    monkeypatch.setattr(tts, "speak_text", synth)
    voice._speak(replace(u, on_output=lambda: started.append(1)))
    assert started == [1]
    assert parts == ["First sentence.", "Second one. Third one.", "Fourth one. Fifth one."]


def test_personal_best_is_not_the_fastest_lap_in_the_field():
    p = replace(observed(event(1, "LAP_COMPLETE")), beat_id="PERSONAL_BEST")
    assert check_59(
        "His personal best was the fastest lap of the race.", p, brief_59(p, (), 0)
    ) == ["unsupported_overall_best"]


def test_full_finish_backup_fits_the_voice_limit():
    from irswitch.events.semantic_verifier import free_wording_reasons

    extra = {}
    for i, name in enumerate(("Mori", "Vega", "Altmann")):
        extra.update({f"rival_{i}": name, f"rank_{i}": 11 - i, f"lap_{i}": 3 + i, f"behind_{i}": 1})
    p = observed(
        race(1, "FINISH", position=9),
        lap=13,
        first_rank=20,
        change=11,
        opening_rank=13,
        opening_change=7,
        **extra,
    )
    text = fallback_59(p)
    assert all(n in text for n in ("Mori", "Vega", "Altmann", "P9"))
    assert not free_wording_reasons(text, narrative=True)


@pytest.mark.parametrize(
    "line",
    [
        "He lost P6 and dropped back to P7 down the order.",
        "He is P6, a big loss of 14 places from P20.",
        "From P6 to P7, the change took him further up the order.",
    ],
)
def test_gain_and_net_gain_have_the_same_direction(line):
    p = observed(event(2, "POSITION_GAINED"), first_rank=20, change=14)
    assert check_59(line, p, brief_59(p, (), 0)) == ["direction"]


@pytest.mark.parametrize(
    "line",
    [
        "Mori was behind him, then moved ahead of him during the chase.",
        "He was behind Mori, who had been in front the whole time.",
    ],
)
def test_reversal_requires_the_actual_new_side(line):
    p = observed(event(2, "HUNTED"), behind_previous_side="ahead")
    packet = brief_59(p, (), 0)
    assert check_59(line, p, packet) == ["reversal"]
    assert (
        check_59("Mori was ahead earlier, but later he was chasing from behind.", p, packet) == []
    )


def test_corrected_opponent_also_supersedes_finish_milestone():
    from irswitch.events.director_arc import retains_observation

    arc = RaceArc()
    arc.observe(observed(event(1, "HUNTING"), at=1000))
    arc.observe(observed(event(2, "HUNTING", target="Vega"), at=2000))
    gain = observed(event(3, "POSITION_GAINED"), at=3000)
    old = arc.observe(with_opponent(gain, "9", "Mori"))
    fresh = arc.observe(with_opponent(gain, "10", "Vega"))
    assert not retains_observation(old, fresh, "UPDATE")
    end = arc.observe(observed(race(4, "FINISH", position=6), at=4000, net_places=1))
    assert "Vega" in fallback_59(end) and "Mori" not in fallback_59(end)


def test_joining_mid_race_establishes_the_order_once():
    arc = RaceArc()

    def sample(i, lap=12):
        return observed(
            race(i, "FIELD_FACT", position=5, lap=lap),
            lap=lap,
            at=i * 30000,
            front_gap_seconds=1.4,
            rear_gap_seconds=2.14,
            last_scored_lap="1:34.372",
        )

    first = arc.observe(sample(1))
    opening = brief_59(first, (), 30000)
    assert opening.get("chapter") == "joining the race"
    assert opening["evidence"]["position"] == 5
    assert "P5" in fallback_59(first)
    assert (
        check_59(
            "In P5 the gap ahead was 1.4 seconds, with 2.14 seconds to the next car behind.",
            first,
            opening,
        )
        == []
    )
    for bad in (
        "In P5 the gap ahead was 2.14 seconds, with 1.4 seconds to the next car behind.",
        "In P5 the gap behind was 1.4 seconds, with 2.14 seconds to the next car ahead.",
        "He was running in P5 during this part of the race.",
    ):
        assert check_59(bad, first, opening) == ["opening_order"]
    for i in [2, 3]:
        assert brief_59(arc.observe(sample(i)), (), 30000 * i)["silence"] == "no_new_angle"
    assert brief_59(RaceArc().observe(sample(1, 1)), (), 30000)["silence"] == "no_new_angle"
