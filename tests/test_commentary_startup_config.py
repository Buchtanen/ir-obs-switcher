"""Production config publication must precede an event, including on reload."""

from pathlib import Path

import pytest
from test_director_56 import enabled, event, send
from test_remote_commentary_runtime import drain, setup

from irswitch.config_reload import CommentaryConfigCoordinator
from irswitch.contracts.config import parse_commentary_mapping
from irswitch.events.async_fanout import AsyncEventFanout
from irswitch.events.narrative_ingress import NarrativeIngress, project_runtime_status
from irswitch.events.narrative_shadow_adapter import adapt_batch_for_shadow
from irswitch.events.narrative_shadow_consumer import NarrativeShadowConsumer
from irswitch.events.stream import ConfigUpdate, freeze_config
from irswitch.overlay.settings import OverlaySettings
from irswitch.race.runtime import RaceRuntime


def candidate(values):
    return parse_commentary_mapping(values, repository_root=Path.cwd())


def publisher(coordinator):
    owner = object.__new__(RaceRuntime)
    owner._config_generation = 0
    owner._config_signature = None
    owner._overlay_settings = lambda: OverlaySettings()
    owner._commentary_config_projection = coordinator.narrative_projection
    owner._event_fanout = AsyncEventFanout()
    return owner, owner._event_fanout.subscribe("test")


@pytest.mark.asyncio
@pytest.mark.parametrize("director_56", [False, True])
async def test_real_config_publication_controls_model_and_tts(monkeypatch, director_56):
    cfg = candidate({"commentary.enabled": True, "commentary.llm.director_56": director_56})
    assert cfg.valid
    coordinator = CommentaryConfigCoordinator.bootstrap(cfg)
    owner, subscription = publisher(coordinator)
    _, client, sink, runtime = (
        enabled(monkeypatch)
        if director_56
        else setup(monkeypatch, wording_policy="experimental_free")
    )
    consumer = NarrativeShadowConsumer(
        enabled=True,
        runtime=runtime,
        ingress=NarrativeIngress(runtime._mailbox),
        reduce_after_admit=False,
        publication_adapter=lambda source: adapt_batch_for_shadow(
            source, narrative_run_active=coordinator.automatic_enabled
        ),
    )
    requests = []

    async def post(*args):
        requests.append(1)
        return {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": "Buchtanen is under pressure from Mori."},
                }
            ]
        }

    monkeypatch.setattr(client, "_post", post)

    async def publish(seq):
        owner._publish_config_update_if_changed()
        await consumer.handle(await subscription.get())
        await consumer.handle(event(seq))
        return await drain(runtime, 20)

    effects = await publish(2)
    assert runtime.status().config_valid is True
    assert "playback_accepted" in effects
    assert len(requests) == 1
    assert runtime.status().config_ledger["effectiveHash"] == str(
        coordinator.ledger.effective_snapshot.config_hash
    )

    invalid = candidate({"commentary.llm.timeout_s": -9})
    assert not invalid.valid
    coordinator.install(invalid)
    effects = await publish(4)
    assert len(requests) == 1
    assert "commentary_blocked_invalid_config" in effects
    status = project_runtime_status(runtime.status())
    assert status["status"] == "degraded"
    assert status["reason"] == "disabled_invalid_config"

    coordinator.install(cfg)
    effects = await publish(6)
    assert len(requests) == 2
    assert "playback_accepted" in effects
    assert runtime.status().config_valid is True
    coordinator.install(candidate({"commentary.enabled": False}))
    effects = await publish(8)
    assert len(requests) == 2
    assert "playback_accepted" not in effects
    assert runtime.status().config_valid is True
    assert len(sink.spoken) == 2
    await client.close()
    await runtime.wait_effects_idle()


def test_disabled_config_valid_and_projection_detached():
    coordinator = CommentaryConfigCoordinator.bootstrap(candidate({"commentary.enabled": False}))
    projection = coordinator.narrative_projection()
    assert projection["valid"] is True
    assert projection["ledger"]["effectiveValues"]["commentary.enabled"] is False
    assert coordinator.automatic_enabled is False
    projection["ledger"]["effectiveValues"]["commentary.enabled"] = True
    assert (
        coordinator.narrative_projection()["ledger"]["effectiveValues"]["commentary.enabled"]
        is False
    )
    assert projection["ledger"]["effectiveValues"]["commentary.llm.base_url"] == {"redacted": True}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "frozen_config",
    [
        freeze_config({"commentary": {"enabled": True}}),
        freeze_config({"narrative_config": {"valid": True, "ledger": {}}}),
        b"corrupt",
    ],
)
async def test_unvalidated_config_blocks_inflight_automatic_speech(monkeypatch, frozen_config):
    _, client, sink, runtime = enabled(monkeypatch)

    async def post(*args):
        return {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": "Buchtanen is under pressure from Mori."},
                }
            ]
        }

    monkeypatch.setattr(client, "_post", post)
    send(runtime, event(1))
    step = runtime.reduce_next()
    assert runtime.current_realization_token()
    consumer = NarrativeShadowConsumer(
        enabled=True, runtime=runtime, ingress=NarrativeIngress(runtime._mailbox)
    )
    await consumer.handle(ConfigUpdate(1, frozen_config, 1))
    assert runtime.status().config_valid is False
    assert "disabled_invalid_config" in runtime.status().reason_codes
    assert runtime.status().lane == "building"
    await runtime.apply_effects(step.effects)
    assert "microplan_stale" in await drain(runtime, 20)
    assert runtime.current_realization_token() is None
    assert not sink.spoken
    await client.close()
    await runtime.wait_effects_idle()


def test_invalid_startup_and_pending_ledger_not_fabricated():
    invalid = candidate({"commentary.llm.timeout_s": -9})
    blocked = CommentaryConfigCoordinator.bootstrap(invalid).narrative_projection()
    assert blocked["valid"] is False
    assert blocked["ledger"] is None
    coordinator = CommentaryConfigCoordinator.bootstrap(candidate({"commentary.enabled": True}))
    coordinator.install(
        candidate({"commentary.enabled": True, "commentary.llm.model": "changed-model"})
    )
    projection = coordinator.narrative_projection()["ledger"]
    assert projection["pendingChanges"]
    assert projection["desiredHash"] != projection["effectiveHash"]
    assert projection["effectiveValues"]["commentary.llm.model"] != "changed-model"
