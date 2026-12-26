"""Optional shadow consumer beside CommentaryConsumer (#284).

Peer that can drain an ``EventSubscription``, admit already adapted
publications through ``NarrativeIngress`` into ``NarrativeMailbox``, and
optionally ``reduce_next`` on a shared ``NarrativeRuntime``. When the live
actor owns drain (``NarrativeRuntime.run()``), race wiring sets
``reduce_after_admit=False``. Under EventSubscription full replace, race sets
``legacy_stream_handler=None`` so SessionReset/ConfigUpdate/batches enter
only via ``NarrativeMailbox`` (Slice 2 admits ConfigUpdate commands and
SessionReset empty publications instead of ``shadow_non_batch`` drops); ``CommentaryConsumer`` keeps TTS sink/status
with idle speech off and no fanout subscription.

Not exported from ``events/__init__.py``. No INI / product config key in this
slice — the race enable flag stays hard-coded until product config lands.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from irswitch.contracts.command import NarrativeCommand
from irswitch.contracts.primitives import ContractViolation
from irswitch.events.async_fanout import EventSubscription
from irswitch.events.narrative import NarrativeEvent
from irswitch.events.narrative_ingress import IngressAdmission, NarrativeIngress
from irswitch.events.narrative_runtime import NarrativeRuntime
from irswitch.events.stream import (
    ConfigUpdate,
    FrozenAcceptedEventBatch,
    SessionReset,
    StreamContractError,
    StreamItem,
    thaw_config,
)

logger = logging.getLogger(__name__)

PublicationAdapter = Callable[[FrozenAcceptedEventBatch], "AdaptedPublication | None"]
LegacyStreamHandler = Callable[[StreamItem], Awaitable[None] | None]


def _config_command(item: ConfigUpdate) -> NarrativeCommand:
    command_id = f"shadow-config:{item.stream_sequence}:{item.generation}"
    now_ms = round(time.monotonic() * 1000)
    try:
        projection = thaw_config(item.frozen_config).get("narrative_config")
        if isinstance(projection, dict) and projection.get("valid") is True:
            ledger = projection.get("ledger")
            if isinstance(ledger, dict):
                return NarrativeCommand.config_update(
                    command_id,
                    now_ms,
                    valid=True,
                    ledger={**ledger, "acceptedMonoMs": now_ms},
                    diagnostics=(),
                )
    except (ContractViolation, StreamContractError):
        logger.warning("Ignoring malformed commentary configuration snapshot")
    return NarrativeCommand.config_update(
        command_id,
        now_ms,
        valid=False,
        ledger=None,
        diagnostics=({"code": "disabled_invalid_config"},),
    )


@dataclass(frozen=True, slots=True)
class AdaptedPublication:
    """Already-adapted narrative publication ready for NarrativeIngress."""

    timeline: dict[str, Any]
    fact_view: dict[str, Any]
    events: tuple[NarrativeEvent, ...]
    fanout_stream_sequence: int
    command_id_prefix: str
    enqueued_mono_ms: int


@dataclass(frozen=True, slots=True)
class ShadowAdmission:
    accepted: bool
    reason: str
    command_ids: tuple[str, ...]
    mailbox_sequences: tuple[int, ...]
    effects: tuple[str, ...]


class NarrativeShadowConsumer:
    """Shadow peer for CommentaryConsumer; optional fanout→reduce cutover."""

    def __init__(
        self,
        subscription: EventSubscription | None = None,
        *,
        enabled: bool = False,
        ingress: NarrativeIngress | None = None,
        publication_adapter: PublicationAdapter | None = None,
        runtime: NarrativeRuntime | None = None,
        reduce_after_admit: bool = True,
        legacy_stream_handler: LegacyStreamHandler | None = None,
    ) -> None:
        self.subscription = subscription
        self.enabled = bool(enabled)
        self.ingress = NarrativeIngress() if ingress is None else ingress
        self.publication_adapter = publication_adapter
        self.runtime = runtime
        self.reduce_after_admit = bool(reduce_after_admit)
        self.legacy_stream_handler = legacy_stream_handler
        self.running = False
        self.processed = 0
        self.skipped = 0
        self.reduced = 0
        self.mirrored = 0
        self.failures = 0
        self.last_error: str | None = None
        self.last_stream_sequence = 0
        self.last_admission: ShadowAdmission | None = None

    async def _mirror_legacy(self, item: StreamItem) -> None:
        handler = self.legacy_stream_handler
        if handler is None:
            return
        result = handler(item)
        if inspect.isawaitable(result):
            await result
        self.mirrored += 1

    def handle_adapted_publication(self, publication: AdaptedPublication) -> ShadowAdmission:
        if not self.enabled:
            result = ShadowAdmission(
                accepted=False,
                reason="shadow_disabled",
                command_ids=(),
                mailbox_sequences=(),
                effects=("shadow_disabled",),
            )
            self.last_admission = result
            return result
        admitted = self.ingress.admit_context_publication(
            timeline=publication.timeline,
            fact_view=publication.fact_view,
            events=publication.events,
            fanout_stream_sequence=publication.fanout_stream_sequence,
            command_id_prefix=publication.command_id_prefix,
            enqueued_mono_ms=publication.enqueued_mono_ms,
        )
        result = _from_ingress(admitted)
        if result.accepted:
            self.processed += 1
            if self.runtime is not None and self.reduce_after_admit:
                drained = self._reduce_admitted()
                if drained:
                    self.reduced += drained
                    result = ShadowAdmission(
                        accepted=result.accepted,
                        reason=result.reason,
                        command_ids=result.command_ids,
                        mailbox_sequences=result.mailbox_sequences,
                        effects=result.effects + ("shadow_reduced",),
                    )
        else:
            self.skipped += 1
        self.last_admission = result
        return result

    def _reduce_admitted(self) -> int:
        """Drain mailbox through NarrativeRuntime.reduce_next (no run() loop)."""
        runtime = self.runtime
        if runtime is None:
            return 0
        drained = 0
        while True:
            reduced = runtime.reduce_next()
            if reduced is None:
                break
            drained += 1
        return drained

    def _admit_config_update(self, item: ConfigUpdate) -> ShadowAdmission:
        """Admit ConfigUpdate into NarrativeMailbox (#349 Slice 2)."""

        if not self.enabled:
            result = ShadowAdmission(
                accepted=False,
                reason="shadow_disabled",
                command_ids=(),
                mailbox_sequences=(),
                effects=("shadow_disabled",),
            )
            self.last_admission = result
            return result
        admitted = self.ingress.mailbox.admit(_config_command(item))
        if not admitted.accepted:
            self.skipped += 1
            result = ShadowAdmission(
                accepted=False,
                reason=str(admitted.reason),
                command_ids=(),
                mailbox_sequences=(),
                effects=("shadow_config_rejected", f"mailbox:{admitted.reason}"),
            )
            self.last_admission = result
            return result
        self.processed += 1
        result = ShadowAdmission(
            accepted=True,
            reason="accepted",
            command_ids=(str(admitted.command.command_id),),
            mailbox_sequences=(int(admitted.command.mailbox_sequence),),
            effects=("shadow_config_admitted",),
        )
        if self.runtime is not None and self.reduce_after_admit:
            drained = self._reduce_admitted()
            if drained:
                self.reduced += drained
                result = ShadowAdmission(
                    accepted=result.accepted,
                    reason=result.reason,
                    command_ids=result.command_ids,
                    mailbox_sequences=result.mailbox_sequences,
                    effects=result.effects + ("shadow_reduced",),
                )
        self.last_admission = result
        return result

    def _admit_session_reset(self, item: SessionReset) -> ShadowAdmission:
        """Admit SessionReset as empty context publication (#349 Slice 2)."""

        from irswitch.events.narrative_shadow_adapter import adapt_session_reset_for_shadow

        publication = adapt_session_reset_for_shadow(item)
        result = self.handle_adapted_publication(publication)
        if result.accepted:
            result = ShadowAdmission(
                accepted=result.accepted,
                reason=result.reason,
                command_ids=result.command_ids,
                mailbox_sequences=result.mailbox_sequences,
                effects=result.effects + ("shadow_session_reset_admitted",),
            )
            self.last_admission = result
        return result

    async def handle(self, item: StreamItem) -> ShadowAdmission | None:
        if not self.enabled:
            return None
        self.last_stream_sequence = int(getattr(item, "stream_sequence", 0) or 0)
        await self._mirror_legacy(item)
        if isinstance(item, ConfigUpdate):
            result = self._admit_config_update(item)
            if self.legacy_stream_handler is not None:
                result = ShadowAdmission(
                    accepted=result.accepted,
                    reason=result.reason,
                    command_ids=result.command_ids,
                    mailbox_sequences=result.mailbox_sequences,
                    effects=result.effects + ("shadow_legacy_mirrored",),
                )
                self.last_admission = result
            return result
        if isinstance(item, SessionReset):
            result = self._admit_session_reset(item)
            if self.legacy_stream_handler is not None:
                result = ShadowAdmission(
                    accepted=result.accepted,
                    reason=result.reason,
                    command_ids=result.command_ids,
                    mailbox_sequences=result.mailbox_sequences,
                    effects=result.effects + ("shadow_legacy_mirrored",),
                )
                self.last_admission = result
            return result
        if not isinstance(item, FrozenAcceptedEventBatch):
            self.skipped += 1
            result = ShadowAdmission(
                accepted=False,
                reason="shadow_unknown_item",
                command_ids=(),
                mailbox_sequences=(),
                effects=("shadow_unknown_item",),
            )
            self.last_admission = result
            return result
        adapter = self.publication_adapter
        if adapter is None:
            self.skipped += 1
            result = ShadowAdmission(
                accepted=False,
                reason="shadow_adapter_missing",
                command_ids=(),
                mailbox_sequences=(),
                effects=("shadow_adapter_missing",),
            )
            self.last_admission = result
            return result
        publication = adapter(item)
        if publication is None:
            self.skipped += 1
            result = ShadowAdmission(
                accepted=False,
                reason="shadow_adapter_skipped",
                command_ids=(),
                mailbox_sequences=(),
                effects=("shadow_adapter_skipped",)
                + (("shadow_legacy_mirrored",) if self.legacy_stream_handler is not None else ()),
            )
            self.last_admission = result
            return result
        result = self.handle_adapted_publication(publication)
        if self.legacy_stream_handler is not None:
            result = ShadowAdmission(
                accepted=result.accepted,
                reason=result.reason,
                command_ids=result.command_ids,
                mailbox_sequences=result.mailbox_sequences,
                effects=result.effects + ("shadow_legacy_mirrored",),
            )
            self.last_admission = result
        return result

    async def run(self) -> None:
        if not self.enabled:
            self.running = False
            return
        if self.subscription is None:
            raise RuntimeError("NarrativeShadowConsumer.run requires a subscription when enabled")
        self.running = True
        try:
            while True:
                try:
                    item = await asyncio.wait_for(self.subscription.get(), timeout=0.2)
                except TimeoutError:
                    continue
                try:
                    await self.handle(item)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    self.failures += 1
                    self.last_error = f"{type(exc).__name__}: {exc}"
                    logger.warning(
                        "narrative shadow consumer failed for one item",
                        exc_info=True,
                    )
        finally:
            self.running = False


def _from_ingress(admitted: IngressAdmission) -> ShadowAdmission:
    effects = ("shadow_ingress",) + tuple(admitted.effects)
    return ShadowAdmission(
        accepted=bool(admitted.accepted),
        reason=str(admitted.reason),
        command_ids=tuple(admitted.command_ids),
        mailbox_sequences=tuple(admitted.mailbox_sequences),
        effects=effects,
    )
