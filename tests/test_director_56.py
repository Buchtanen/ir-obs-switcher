"""Cross the real adapter, mailbox, Director and speech boundaries."""

import asyncio
import time
from dataclasses import replace

import pytest
from test_remote_commentary_runtime import drain, hunting_batch, setup

from irswitch.contracts.command import NarrativeCommand
from irswitch.events.commentary_grounding import free_grounding_reasons
from irswitch.events.commentary_microplan import plan_from_accepted
from irswitch.events.envelope import EventSubject
from irswitch.events.narrative import partition_context_batches
from irswitch.events.narrative_shadow_adapter import adapt_batch_for_shadow
from irswitch.events.stream import freeze_accepted_event, thaw_envelope


def event(
    seq,
    kind="HUNTED",
    target="Mori",
    mode="RACE",
    phase="RESULT",
    age=0,
    correlation=None,
    gap=0.28,
):
    batch = hunting_batch(seq, 0.5)
    e = thaw_envelope(batch.events[0].envelope)
    e.event_type = kind
    e.mode = mode
    e.phase = phase
    e.monotonic_ms -= age
    e.correlation_id = correlation or f"key:{seq}"
    e.target = EventSubject(car_id="9" if target == "Mori" else "10", display_name=target)
    e.metrics = {"direction": "rear", "gap": 0.5}
    if kind in {"APPROACH", "HUNTING"}:
        e.metrics = {"direction": "front", "gap": gap}
    if kind.startswith("POSITION"):
        e.target = None
        e.metrics = {"oldPosition": 7, "newPosition": 6, "direction": "gain"}
        if kind == "POSITION_LOST":
            e.metrics = {"oldPosition": 6, "newPosition": 7, "direction": "loss"}
    if kind == "LAP_COMPLETE":
        e.target = None
        e.metrics = {"lapTime": 74.1}
    if kind == "INCIDENT":
        e.target = None
        e.metrics = {"value": 1, "total": 4}
    return replace(
        batch,
        events=(
            freeze_accepted_event(
                e, audiences=("commentary",), source="event_engine", source_ordinal=0
            ),
        ),
    )


def send(rt, batch, active=True):
    pub = adapt_batch_for_shadow(
        batch,
        narrative_run_active=active,
        director_56=rt._director_56_enabled(),
        director_59=bool(
            rt._realization_wording_policy
            and rt._realization_wording_policy() == "director_story_59"
        ),
        director_58=bool(
            rt._realization_wording_policy
            and rt._realization_wording_policy() in {"director_story_58", "director_story_59"}
        ),
        director_story=bool(
            rt._realization_wording_policy
            and rt._realization_wording_policy()
            in {"director_story", "director_story_57", "director_story_58", "director_story_59"}
        ),
    )
    assert pub
    for i, part in enumerate(
        partition_context_batches(
            timeline=pub.timeline,
            fact_view=pub.fact_view,
            events=pub.events,
            fanout_stream_sequence=batch.stream_sequence,
        )
    ):
        rt.admit(
            NarrativeCommand.context_batch(
                f"pub:{batch.stream_sequence}:{i}", int(time.monotonic() * 1000), part
            )
        )


def enabled(monkeypatch):
    cfg, client, sink, rt = setup(monkeypatch, wording_policy="experimental_free")
    cfg = replace(cfg, director_56=True)
    monkeypatch.setattr(client, "_settings", lambda: cfg)
    rt._director_56_enabled = lambda: True
    return cfg, client, sink, rt


def test_keep_request_then_replace_once(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    send(rt, event(1))
    rt.reduce_next()
    token = rt.current_realization_token()
    assert token and token["microplan"]
    for batch in (event(2), event(3, "LAP_COMPLETE"), event(4, phase="EXIT")):
        send(rt, batch)
        step = rt.reduce_next()
        assert "effect:cancel_realization" not in step.effects
        assert rt.current_realization_token() == token
    send(rt, event(5, target="Keller"))
    step = rt.reduce_next()
    assert step.effects.count("effect:cancel_realization") == 1
    assert "director_failure_noted" not in step.effects
    assert rt.current_realization_token()["requestId"] != token["requestId"]
    send(rt, event(6, phase="EXIT", correlation="key:5"))
    rt.reduce_next()
    assert rt.current_realization_token() is None


@pytest.mark.parametrize(
    "batch",
    [event(1, "POSITION_GAINED", mode="PRACTICE"), event(2, age=6000), event(3, phase="EXIT")],
)
def test_no_stale_or_unsupported_dispatch(monkeypatch, batch):
    _, _, _, rt = enabled(monkeypatch)
    send(rt, batch)
    assert "plan_dispatched" not in rt.reduce_next().effects


@pytest.mark.asyncio
@pytest.mark.parametrize("withdraw", [False, True])
async def test_return_after_automatic_speech(monkeypatch, withdraw):
    cfg, client, sink, rt = enabled(monkeypatch)
    monkeypatch.setattr(client, "_settings", lambda: replace(cfg, enabled=False))
    send(rt, event(1, "SIDE_BY_SIDE"))
    first = rt.reduce_next()
    await rt.apply_effects(first.effects)
    await asyncio.sleep(0.01)
    step = rt.reduce_next()
    assert "realization_committed" in step.effects
    send(rt, event(2, "POSITION_GAINED"))
    rt.reduce_next()
    if withdraw:
        send(rt, event(3, "POSITION_GAINED", phase="EXIT", correlation="key:2"))
        rt.reduce_next()
    await rt.apply_effects(step.effects)
    await drain(rt, 20)
    assert len(sink.spoken) == (1 if withdraw else 2)
    if not withdraw:
        assert "P6" in sink.spoken[-1].text
    await client.close()
    await rt.wait_effects_idle()


def test_single_point_is_not_an_incident_count():
    batch = event(1, "INCIDENT")
    p = plan_from_accepted(batch.events[0], batch)
    assert not free_grounding_reasons(
        "Buchtanen adds one incident point, bringing the total to four.", p
    )
    for count in ("one incident", "four separate incidents"):
        assert "incident_points_as_events" in free_grounding_reasons(f"Buchtanen has {count}.", p)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "line,accepted",
    [
        ("Mori is putting pressure on Buchtanen.", True),
        ("Mori is putting Buchtanen under pressure.", True),
        ("Buchtanen is putting Mori under pressure.", False),
        ("Buchtanen is putting pressure on Mori.", False),
        ("Buchtanen is under pressure from Mori under the lights.", False),
        ("Buchtanen has passed Mori for sixth.", False),
    ],
)
async def test_real_model_path_verifies_free_text_before_tts(monkeypatch, line, accepted):
    _, client, sink, rt = enabled(monkeypatch)

    async def post(body, *args):
        assert body["max_tokens"] == 512
        assert "Required facts" in body["messages"][1]["content"]
        return {"choices": [{"finish_reason": "stop", "message": {"content": line}}]}

    monkeypatch.setattr(client, "_post", post)
    send(rt, event(1))
    await drain(rt, 20)
    attempt = client.status()["lastAttempt"]
    assert attempt["creativeFreedom"] == "C"
    assert attempt["accepted"] is accepted
    assert [s.text for s in sink.spoken] == [
        line if accepted else "Buchtanen is under pressure from Mori."
    ]
    await client.close()
    await rt.wait_effects_idle()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind,line,accepted",
    [
        ("APPROACH", "Buchtanen is closing in on Mori.", True),
        ("APPROACH", "Mori is closing in on Buchtanen.", False),
        ("SIDE_BY_SIDE", "Buchtanen and Mori are side by side.", True),
        ("SIDE_BY_SIDE", "Buchtanen and Mori are side by side, right alongside each other.", False),
        ("HUNTING", "Buchtanen is closing on Mori, and the gap is just 0.28 seconds.", True),
        ("HUNTING", "Buchtanen is closing on Mori, with the gap at just 0.28 seconds.", True),
        ("HUNTING", "Buchtanen is closing on Mori, with the gap now at 0.28 seconds.", True),
        ("HUNTING", "Buchtanen is closing on Mori, with the gap now at 0.27 seconds.", False),
        ("HUNTING", "Buchtanen is closing on Mori, with the gap down by 0.28 seconds.", False),
        ("HUNTING", "Buchtanen is closing on Mori, and the gap is just 0.29 seconds.", False),
        ("HUNTING", "Buchtanen is closing on Mori, and the gap is just 0.28 laps.", False),
    ],
)
async def test_battle_line_must_preserve_roles_and_exact_gap(monkeypatch, kind, line, accepted):
    _, client, sink, rt = enabled(monkeypatch)

    async def post(*args):
        return {"choices": [{"finish_reason": "stop", "message": {"content": line}}]}

    monkeypatch.setattr(client, "_post", post)
    batch = event(1, kind)
    plan = plan_from_accepted(batch.events[0], batch)
    send(rt, batch)
    await drain(rt, 20)
    assert client.status()["lastAttempt"]["accepted"] is accepted
    assert [s.text for s in sink.spoken] == [line if accepted else plan.allowed[0]]
    await client.close()
    await rt.wait_effects_idle()


@pytest.mark.asyncio
@pytest.mark.parametrize("reply_has_old_gap", [False, True])
async def test_moving_gap_keeps_only_the_confirmed_pursuit(monkeypatch, reply_has_old_gap):
    _, client, sink, rt = enabled(monkeypatch)
    line = "Buchtanen is closing on Mori."
    old_line = "Buchtanen is closing on Mori, with a gap of 2.01 seconds."

    async def post(body, *args):
        prompt = body["messages"][1]["content"]
        assert line in prompt and "seconds" not in prompt
        text = old_line if reply_has_old_gap else line
        return {"choices": [{"finish_reason": "stop", "message": {"content": text}}]}

    monkeypatch.setattr(client, "_post", post)

    def update(seq, gap):
        send(rt, event(seq, "HUNTING", phase="UPDATE", correlation="battle:front", gap=gap))
        return rt.reduce_next()

    update(1, 2.01)
    first = rt.current_realization_token()
    assert old_line in first["microplan"]["allowed"]
    assert "effect:cancel_realization" not in update(2, 2.01).effects
    change = update(3, 1.91)
    assert "effect:cancel_realization" in change.effects
    token = rt.current_realization_token()
    assert token["requestId"] != first["requestId"]
    assert token["microplan"]["input_fields"] == []
    for seq, gap in enumerate((1.82, 1.72, 1.63, 1.53, 1.44), 4):
        assert "effect:cancel_realization" not in update(seq, gap).effects
        assert rt.current_realization_token() == token
    await rt.apply_effects(change.effects)
    await drain(rt, 20)
    assert client.status()["lastAttempt"]["accepted"] is not reply_has_old_gap
    assert [s.text for s in sink.spoken] == [line]
    assert "plan_dispatched" not in update(9, 1.4).effects
    if reply_has_old_gap:
        rt._memory.spoken_trend = replace(rt._memory.spoken_trend, expires_ms=0)
        assert "plan_dispatched" in update(10, 1.3).effects
    else:
        send(rt, event(10, "HUNTING", "Silva", phase="UPDATE", correlation="battle:front", gap=1.3))
        assert "plan_dispatched" in rt.reduce_next().effects
    await client.close()
    await rt.wait_effects_idle()


def test_pursuit_update_still_yields_to_new_opponent_and_withdrawal(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    for seq, target, gap in [(1, "Mori", 2.0), (2, "Mori", 1.9), (3, "Silva", 1.8)]:
        send(rt, event(seq, "HUNTING", target, phase="UPDATE", correlation="battle:front", gap=gap))
        rt.reduce_next()
    plan = rt.current_realization_token()["microplan"]
    assert plan["actors"][1][1] == "Silva"
    assert dict(plan["input_fields"])["gap_seconds"] == 1.8
    send(rt, event(4, "HUNTING", "Silva", phase="EXIT", correlation="battle:front"))
    rt.reduce_next()
    assert rt.current_realization_token() is None


def test_repeat_same_key_and_unrelated_exit(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    for i, kind in enumerate(("HUNTED", "POSITION_GAINED"), 1):
        send(rt, event(i, kind))
        rt.reduce_next()
        token = rt.current_realization_token()
        assert token
        send(rt, event(i + 10, kind, correlation=f"key:{i}"))
        rt.reduce_next()
        assert token == rt.current_realization_token()
        send(rt, event(i + 20, kind, phase="EXIT"))
        rt.reduce_next()
        assert token == rt.current_realization_token()


def publication(*batches):
    return replace(
        batches[0],
        events=tuple(replace(b.events[0], source_ordinal=i) for i, b in enumerate(batches)),
    )


def test_select_only_once_across_sixty_five_events(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    send(rt, publication(event(1), *(event(i, "LAP_COMPLETE") for i in range(2, 66))))
    assert "plan_dispatched" not in rt.reduce_next().effects
    assert "plan_dispatched" in rt.reduce_next().effects
    assert rt.current_realization_token()["microplan"]["beat_id"] == "HUNTED"


def test_invalidated_result_is_not_revived_by_practice(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    send(rt, event(1, "POSITION_GAINED"))
    rt.reduce_next()
    assert rt.current_realization_token()
    send(rt, event(2, "POSITION_GAINED", mode="PRACTICE"))
    rt.reduce_next()
    assert rt.current_realization_token() is None


def test_profiles_config_and_rollback(monkeypatch):
    cfg, client, _, _ = enabled(monkeypatch)
    from irswitch.events.director_brief import build_brief

    for kind, expected in [
        ("POSITION_GAINED", "A"),
        ("INCIDENT", "A"),
        ("LAP_COMPLETE", "B"),
        ("HUNTED", "C"),
    ]:
        b = event(1, kind)
        p = plan_from_accepted(b.events[0], b)
        assert build_brief(p).profile == expected
        assert client._body(replace(cfg, director_56=False), p)["max_tokens"] == 192
        assert client._body(replace(cfg, wording_policy="strict"), p)["max_tokens"] == 192
        assert not replace(cfg, provider="local").uses_brief


def test_same_publication_correction_wins(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    send(rt, publication(event(1, "POSITION_GAINED"), event(2, "POSITION_LOST")))
    rt.reduce_next()
    assert rt.current_realization_token()["microplan"]["beat_id"] == "POSITION_LOST"


def test_identical_failed_bundle_has_two_attempt_limit(monkeypatch):
    _, _, _, rt = enabled(monkeypatch)
    b = event(1)
    for i in range(3):
        send(rt, replace(b, stream_sequence=i + 1))
        step = rt.reduce_next()
        assert ("plan_dispatched" in step.effects) == (i < 2)
        rt.fail_current_realization_for_test()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind", ["correction", "disabled", "interrupt", "off", "duplicate", "expired", "stale_timer"]
)
async def test_real_callback_order_and_queued_corrections(monkeypatch, kind):
    from irswitch.events.narrative_tts_bridge import _tts_callback

    cfg, client, _, rt = enabled(monkeypatch)
    monkeypatch.setattr(client, "_settings", lambda: replace(cfg, enabled=False))
    send(rt, event(1, "SIDE_BY_SIDE"))
    await rt.apply_effects(rt.reduce_next().effects)
    await asyncio.sleep(0.01)
    assert "realization_committed" in rt.reduce_next().effects
    token = rt.current_utterance_token()
    now = int(time.monotonic() * 1000)

    def callback(name, seq):
        return _tts_callback(name, token, mono_ms=now, backend="null", worker_sequence=seq)

    rt.admit(callback("PLAYBACK_ACCEPTED", 1))
    rt.reduce_next()
    send(rt, event(2, "POSITION_GAINED"))
    rt.reduce_next()
    if kind == "stale_timer":
        rt.admit(
            NarrativeCommand.speech_deadline(
                "old",
                now,
                utterance_id="old",
                utterance_ordinal=1,
                backend_generation=1,
                dispatch_generation=1,
                stage="start",
                deadline_mono_ms=now,
            )
        )
        rt.reduce_next()
    if kind == "off":
        rt._director_56_enabled = lambda: False
    if kind == "expired":
        from types import SimpleNamespace

        import irswitch.events.narrative_runtime as runtime

        monkeypatch.setattr(runtime, "time", SimpleNamespace(monotonic=lambda: now / 1000 + 6))
    done = callback("SPEECH_INTERRUPTED" if kind == "interrupt" else "SPEECH_COMPLETED", 2)
    rt.admit(done)
    if kind == "correction":
        send(rt, event(3, "POSITION_GAINED", correlation="key:2", phase="EXIT"))
    if kind == "disabled":
        send(rt, event(3), active=False)
    if kind == "duplicate":
        rt.admit(done)
    effects = [effect for step in rt.drain() for effect in step.effects]
    assert effects.count("plan_dispatched") == int(kind in {"duplicate", "stale_timer"})
    await client.close()


def test_comparison_calculated_only_for_same_played_pair(monkeypatch):
    from irswitch.events.director_brief import build_brief

    _, client, _, _ = enabled(monkeypatch)
    clock = time.monotonic()
    monkeypatch.setattr(client, "_clock", lambda: clock)

    def plan(batch):
        return plan_from_accepted(batch.events[0], batch)

    previous = plan(hunting_batch(1, 0.84))
    current = plan(hunting_batch(2, 0.28))
    client.note_selection(previous, previous.allowed[0], generated=False)
    assert client._request_plan(current) == current
    client.note_spoken(previous)
    clock += 1.2
    brief = build_brief(client._request_plan(current))
    assert "0.56 seconds" in brief.prompt()
    assert "0.28 seconds" in brief.prompt()
    assert not brief.accepts("Buchtanen is closing on Rossi, and the gap is just 0.28 seconds.")
    assert not brief.accepts(
        "Buchtanen has cut the gap to Rossi by 0.28 seconds and is now 0.56 seconds behind."
    )
    other = replace(current, actors=(current.actors[0], ("10", "Keller")))
    assert client._request_plan(other) == other
