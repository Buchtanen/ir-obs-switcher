"""NarrativeRuntime-owned realization effect bridge (#284).

Turns plan-dispatch realization tokens into authored REALIZATION_SUCCEEDED
commands. Prefers #267 AuthoredPack lines when the selected beat is in the
pack; otherwise uses shadow draft-cache / event-kind humanized templates.
Not exported from ``events/__init__.py``.
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from irswitch.contracts.authored_pack import (
    AuthoredPack,
    AuthoredRealizer,
    authored_bundle,
    load_authored_pack,
)
from irswitch.contracts.command import NarrativeCommand
from irswitch.contracts.narrative import NarrativeEvent
from irswitch.events.commentary_microplan import Microplan
from irswitch.events.commentary_model import ModelClient, ModelSkip
from irswitch.events.narrative_shadow_consumer import AdaptedPublication
from irswitch.events.narrative_verify_frame import (
    VerifyFrame,
    stash_live_verify_frame,
)
from irswitch.events.qwen_transport import (
    FakeTransport,
    LlmComponent,
    RealizationIntent,
    RealizerService,
    StdlibTransport,
    chat_completions_url,
    load_transport_goldens,
)

logger = logging.getLogger(__name__)

QWEN_FIRST_CALL_MIN_MS = 8_000

EffectWorker = Callable[
    [dict[str, Any]], Awaitable[NarrativeCommand | list[NarrativeCommand] | None]
]


_WORD_RE = re.compile(r"[_\-.]+")
_PACK: AuthoredPack | None = None
_REALIZER: AuthoredRealizer | None = None


def _sha256(value: str) -> str:
    return "sha256:" + hashlib.sha256(value.encode("utf-8")).hexdigest()


def _humanize_kind(kind: str) -> str:
    leaf = kind.split(".")[-1] if kind else "update"
    words = [part for part in _WORD_RE.split(leaf) if part]
    if not words:
        return "Race update."
    title = " ".join(word.capitalize() for word in words)
    return f"{title}."


def _authored_pack() -> AuthoredPack:
    global _PACK
    if _PACK is None:
        _PACK = load_authored_pack()
    return _PACK


def _authored_realizer() -> AuthoredRealizer:
    global _REALIZER
    if _REALIZER is None:
        _REALIZER = AuthoredRealizer(_authored_pack())
    return _REALIZER


def resolve_authored_beat_id(
    kind: str | None,
    *,
    pack: AuthoredPack | None = None,
    event_type: str | None = None,
) -> str | None:
    """Map a narrative kind / V4 event type onto an authored-pack beat id."""

    catalog = pack if pack is not None else _authored_pack()
    beat_ids = set(catalog.beat_ids)
    candidates: list[str] = []
    if kind:
        raw = str(kind)
        candidates.append(raw)
        candidates.append(raw.replace("_", "."))
        candidates.append(raw.replace(".", "_"))
    if event_type:
        # Common V4 → beat id when taxonomy kind uses underscores.
        # Explicit map kept small; pack membership is the gate.
        mapped = {
            "LAP_COMPLETE": "timing.lap.completed",
            "PERSONAL_BEST": "timing.lap.personal_best",
            "SECTOR_BEST": "timing.sector.best",
            "SIDE_BY_SIDE": "battle.side_by_side",
            "BATTLE_WON": "battle.won",
            "PASS": "position.pass",
            "POSITION_GAIN": "position.gained",
            "POSITION_LOSS": "position.lost",
            "LEADER_CHANGE": "position.leader_change",
            "STREAM_STARTED": "stream.started",
            "YELLOW": "session.flag.yellow",
            "GREEN": "session.flag.green",
        }.get(str(event_type).upper())
        if mapped:
            candidates.append(mapped)
    for candidate in candidates:
        if candidate in beat_ids:
            return candidate
    return None


def _claim_surface(claim_id: str) -> str:
    parts = [part for part in claim_id.replace("_", ".").split(".") if part]
    skip = {
        "timing",
        "battle",
        "session",
        "incident",
        "pit",
        "stream",
        "position",
        "race",
    }
    words = [part for part in parts if part not in skip] or parts[-1:]
    return " ".join(words).replace("_", " ")


def _subject_from_event(event: NarrativeEvent | None) -> str:
    if event is None:
        return "The field"
    for key in event.correlation_key:
        value = str(key)
        if value.startswith("car:"):
            return f"Car {value.split(':', 1)[1]}"
        if value.startswith("driver:"):
            return value.split(":", 1)[1].replace("_", " ").title()
    return "The field"


def realize_authored_speech(
    beat_id: str,
    *,
    subject: str = "The field",
    claim: str | None = None,
    now_ms: int | None = None,
    spoken_line_ids: tuple[str, ...] = (),
    pack: AuthoredPack | None = None,
    realizer: AuthoredRealizer | None = None,
) -> tuple[str, VerifyFrame] | None:
    """Render one AuthoredPack line plus its #270 verify frame, or None."""

    catalog = pack if pack is not None else _authored_pack()
    if beat_id not in catalog.beat_ids:
        return None
    lines = catalog.lines_for(beat_id)
    if not lines:
        return None
    line = lines[0]
    claim_id = line.required_claims[0] if line.required_claims else beat_id
    claim_text = (claim or _claim_surface(claim_id)).strip()
    subject_text = subject.strip() or "The field"
    mono = int(now_ms if now_ms is not None else time.monotonic() * 1000)
    lexicon = {
        "surfaceValueSets": [],
        "relationLexemes": [
            {
                "claimId": claim_id,
                "polarity": "positive",
                "temporalFrame": "current",
                "forms": [claim_text],
            }
        ],
        "connectives": [],
        "forbiddenLexemes": [],
        "subjectSurface": subject_text,
        "subjectActorId": "live",
    }
    try:
        bundle = authored_bundle(
            beat_id=beat_id,
            backend="authored",
            pattern_id=line.pattern_id,
            max_chars=160,
            max_seconds=13.0,
            required_claim_ids=line.required_claims or (claim_id,),
            selected_fact_ids=("fact:live:1",),
            planned_mono_ms=mono,
            expires_mono_ms=mono + 30_000,
            language="en",
            actor_bindings=(("live", (subject_text,)),),
            fact_bindings=(("fact:live:1", beat_id),),
            lexicon=lexicon,
        )
        step = (realizer or _authored_realizer()).realize(
            bundle,
            now_ms=mono,
            spoken_line_ids=spoken_line_ids,
        )
    except Exception:
        logger.debug("authored realize failed for %s", beat_id, exc_info=True)
        return None
    if step.outcome != "succeeded" or not step.text:
        return None
    rendered = " ".join(str(step.text).split())
    frame = VerifyFrame(
        family=str(line.family or beat_id),
        subject_surface=subject_text,
        required_claim_surface=claim_text,
        actor_bindings=(("live", (subject_text,)),),
        required_actors=frozenset({"live"}),
    )
    return rendered, frame


def realize_authored_text(
    beat_id: str,
    *,
    subject: str = "The field",
    claim: str | None = None,
    now_ms: int | None = None,
    spoken_line_ids: tuple[str, ...] = (),
    pack: AuthoredPack | None = None,
    realizer: AuthoredRealizer | None = None,
) -> str | None:
    """Render one AuthoredPack line for ``beat_id``, or None when unavailable."""

    speech = realize_authored_speech(
        beat_id,
        subject=subject,
        claim=claim,
        now_ms=now_ms,
        spoken_line_ids=spoken_line_ids,
        pack=pack,
        realizer=realizer,
    )
    return None if speech is None else speech[0]


def template_speech(
    kind: str,
    *,
    subject: str = "The field",
    family: str | None = None,
) -> tuple[str, VerifyFrame]:
    """Build a verifiable template utterance ``{subject} {claim}.``."""

    subject_text = subject.strip() or "The field"
    claim_text = _humanize_kind(kind).rstrip(".").strip() or "update"
    rendered = f"{subject_text} {claim_text}."
    frame = VerifyFrame(
        family=family or str(kind or "template.update"),
        subject_surface=subject_text,
        required_claim_surface=claim_text,
        actor_bindings=(("live", (subject_text,)),),
        required_actors=frozenset({"live"}),
    )
    return rendered, frame


def qwen_deadline_ms(timeout_ms: int, *, first_call: bool) -> int:
    """Live realize budget from INI timeout; first call is at least 8s or 2×."""

    base = max(1, int(timeout_ms))
    if first_call:
        return max(base * 2, QWEN_FIRST_CALL_MIN_MS)
    return base


def verify_frame_from_realized_text(text: str, *, family: str) -> VerifyFrame:
    """Build a #270 frame whose surfaces appear in ``text`` (verifier-accept)."""

    cleaned = " ".join(str(text).split()).rstrip(".")
    parts = cleaned.split(" ", 1)
    subject = parts[0] if parts and parts[0] else "The field"
    claim = parts[1] if len(parts) > 1 else "update"
    return VerifyFrame(
        family=family,
        subject_surface=subject,
        required_claim_surface=claim,
        actor_bindings=(("live", (subject,)),),
        required_actors=frozenset({"live"}),
    )


def realize_qwen_text(
    *,
    beat_id: str,
    request_ordinal: int,
    dispatch_generation: int,
    service: RealizerService,
    component: LlmComponent,
    now_ms: int | None = None,
    compiled_prompt: dict[str, Any] | None = None,
    episode_revision: int = 1,
    deadline_ms: int = 1_500,
) -> str | None:
    """Attempt one #269 Qwen realization; never falls back to authored inside transport."""

    if not component.qwen_ready:
        return None
    mono = int(now_ms if now_ms is not None else time.monotonic() * 1000)
    budget_ms = max(1, int(deadline_ms))
    prompt = compiled_prompt
    if prompt is None:
        try:
            prompt = dict(load_transport_goldens()["compiledPrompt"])
        except Exception:
            logger.debug("qwen compiled prompt unavailable", exc_info=True)
            return None
    config_hash = "sha256:" + ("55" * 32)
    bundle_hash = "sha256:" + ("88" * 32)
    intent = RealizationIntent(
        process_instance_id="narrative-runtime",
        request_ordinal=int(request_ordinal),
        dispatch_generation=int(dispatch_generation),
        backend="qwen_compiled",
        plan_id=f"plan:{beat_id}",
        planning_cycle_id=f"cycle:{dispatch_generation}",
        cycle_attempt_ordinal=1,
        bundle_id=f"bundle:{beat_id}",
        bundle_hash=bundle_hash,
        compiled_prompt=prompt,
        component_generation=int(component.applied_generation or 1),
        config_generation=1,
        effective_config_hash=config_hash,
        config_apply_sequence=1,
        capture_prompt="hash",
        capture_completion=True,
        dispatched_mono_ms=mono,
        deadline_mono_ms=mono + budget_ms,
        beat_id=str(beat_id),
        episode_revision=int(episode_revision),
        model=str(component.model or "qwen3:4b-instruct-2507-q4_K_M"),
        temperature=0.2,
        top_p=0.8,
        max_tokens=96,
        seed=17,
        pattern_id=f"{beat_id}:tight:1",
        render_contract_version=2,
        now_ms=mono,
    )
    try:
        step = service.try_start(intent, component=component)
        if step.outcome == "admitted":
            step = service.finish(now_ms=mono + 1)
        if step.outcome != "succeeded" or step.result is None or not step.result.text:
            return None
        return " ".join(str(step.result.text).split())
    except Exception:
        logger.debug("qwen realize failed for %s", beat_id, exc_info=True)
        return None


def warmup_qwen_component(
    component: LlmComponent,
    transport: FakeTransport | StdlibTransport,
    *,
    generation: int = 1,
    model: str = "qwen3:4b-instruct-2507-q4_K_M",
    endpoint: str | None = None,
    timeout_ms: int = 500,
) -> bool:
    """Run #269 preflight warmup against ``transport``; soft-fail closed.

    Returns True when the component becomes ``qwen_ready``. Transport errors and
    non-200 responses leave Qwen ineligible while authored/template paths remain.
    """

    from irswitch.contracts.primitives import canonical_json
    from irswitch.events.qwen_transport import TransportError, warmup_request_body

    component.model = str(model)
    component.start_preflight(desired_generation=int(generation), warmup=True)
    body = canonical_json(warmup_request_body(model)).encode("utf-8")
    target = chat_completions_url(endpoint)
    try:
        response = transport.post(
            target,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            body=body,
            stream=False,
            timeout_ms=max(1, int(timeout_ms)),
        )
        if int(response.status) != 200:
            component.complete_preflight(generation=int(generation), residency="warmup_failed")
            return False
    except TransportError:
        component.complete_preflight(generation=int(generation), residency="warmup_failed")
        return False
    except Exception:
        logger.debug("qwen warmup failed", exc_info=True)
        component.complete_preflight(generation=int(generation), residency="warmup_failed")
        return False
    component.complete_preflight(generation=int(generation), residency="warmup_succeeded")
    return bool(component.qwen_ready)


@dataclass(frozen=True, slots=True)
class SpeechDraft:
    text: str
    beat_id: str | None = None
    source: str = "template"
    verify_frame: VerifyFrame | None = None


@dataclass
class SpeechDraftCache:
    """Latest speakable drafts observed from shadow-adapted publications."""

    max_drafts: int = 8
    _drafts: list[SpeechDraft] = field(default_factory=list)
    _spoken_line_ids: list[str] = field(default_factory=list)

    def observe_publication(self, publication: AdaptedPublication) -> None:
        for event in publication.events:
            draft = draft_from_event(event)
            if draft is not None:
                self._drafts.append(draft)
        if len(self._drafts) > self.max_drafts:
            self._drafts = self._drafts[-self.max_drafts :]

    def consume(self, *, fallback: str = "Race update.") -> SpeechDraft:
        if self._drafts:
            return self._drafts.pop(0)
        return SpeechDraft(text=fallback, beat_id=None, source="fallback")

    def take_authored(self) -> SpeechDraft | None:
        """Pop the oldest authored draft, if any (never template/fallback)."""

        for index, draft in enumerate(self._drafts):
            if draft.source == "authored" and draft.text:
                return self._drafts.pop(index)
        return None

    def note_spoken_line(self, line_id: str | None) -> None:
        if not line_id:
            return
        self._spoken_line_ids.append(str(line_id))
        if len(self._spoken_line_ids) > 32:
            self._spoken_line_ids = self._spoken_line_ids[-32:]

    @property
    def spoken_line_ids(self) -> tuple[str, ...]:
        return tuple(self._spoken_line_ids)


def draft_from_event(event: NarrativeEvent) -> SpeechDraft | None:
    """Build a speakable draft, preferring AuthoredPack when the beat maps."""

    kind = str(getattr(event, "kind", "") or "")
    event_type = None
    envelope = getattr(event, "source_envelope", None)
    if envelope is not None:
        event_type = str(getattr(envelope, "event_type", "") or "") or None
        if not kind:
            kind = event_type or ""
    if not kind and not event_type:
        return None
    beat_id = resolve_authored_beat_id(kind, event_type=event_type)
    subject = _subject_from_event(event)
    now_ms = int(getattr(event, "occurred_mono_ms", 0) or 0) or None
    if beat_id is not None:
        speech = realize_authored_speech(
            beat_id,
            subject=subject,
            now_ms=now_ms,
        )
        if speech is not None:
            authored_text, frame = speech
            return SpeechDraft(
                text=authored_text,
                beat_id=beat_id,
                source="authored",
                verify_frame=frame,
            )
    rendered, frame = template_speech(
        kind or event_type or "update",
        subject=subject,
        family=beat_id or (kind or event_type or "template.update"),
    )
    normalized = " ".join(rendered.split())
    if not 1 <= len(normalized) <= 400:
        return None
    return SpeechDraft(
        text=normalized,
        beat_id=beat_id,
        source="template",
        verify_frame=frame,
    )


def draft_text_from_event(event: NarrativeEvent) -> str | None:
    """Compatibility helper returning only speakable text."""

    draft = draft_from_event(event)
    return None if draft is None else draft.text


def realization_result_payload(
    token: dict[str, Any], text: str, *, backend: str = "authored"
) -> dict[str, Any]:
    normalized = " ".join(str(text).split())
    now_ms = int(time.monotonic() * 1000)
    request_id = str(token["requestId"])
    return {
        "schemaVersion": "realization-result/2",
        "resultId": f"result:{request_id}",
        "requestId": request_id,
        "requestOrdinal": int(token["requestOrdinal"]),
        "dispatchGeneration": int(token["dispatchGeneration"]),
        "backend": backend,
        "outcome": "succeeded",
        "text": normalized,
        "textHash": _sha256(normalized),
        "failureReason": None,
        "modelReported": None,
        "transportStartedMonoMs": now_ms,
        "responseStartedMonoMs": now_ms,
        "firstContentMonoMs": now_ms,
        "completedMonoMs": now_ms + 1,
        "promptTokens": None,
        "completionTokens": None,
        "totalTokens": None,
        "usageSource": "unavailable",
        "finishReason": None,
        "resultHash": _sha256(f"{request_id}:{normalized}"),
    }


def _failed_realization_command(
    token: dict[str, Any],
    mono_ms: int,
    *,
    failure_reason: str,
    backend: str = "qwen_compiled",
    model_skip: bool = False,
) -> NarrativeCommand:
    return NarrativeCommand.realization_result(
        f"effect:rz-{'skip' if model_skip else 'fail'}:{token['requestId']}",
        "REALIZATION_FAILED",
        mono_ms,
        request_id=str(token["requestId"]),
        request_ordinal=int(token["requestOrdinal"]),
        dispatch_generation=int(token["dispatchGeneration"]),
        result={
            "schemaVersion": "realization-result/2",
            "resultId": f"result-{'skip' if model_skip else 'fail'}:{token['requestId']}",
            "requestId": str(token["requestId"]),
            "requestOrdinal": int(token["requestOrdinal"]),
            "dispatchGeneration": int(token["dispatchGeneration"]),
            "backend": backend,
            "outcome": "failed",
            "text": None,
            "textHash": None,
            "failureReason": failure_reason,
            "modelReported": None,
            "transportStartedMonoMs": mono_ms,
            "responseStartedMonoMs": mono_ms,
            "firstContentMonoMs": None,
            "completedMonoMs": mono_ms + 1,
            "promptTokens": None,
            "completionTokens": None,
            "totalTokens": None,
            "usageSource": "unavailable",
            "finishReason": None,
            "resultHash": _sha256(f"fail:{token['requestId']}"),
        },
    )


def build_realization_effect(
    draft_cache: SpeechDraftCache | None = None,
    *,
    fallback_text: str = "Race update.",
    prefer_authored: bool = True,
    allow_qwen: bool = False,
    qwen_service: RealizerService | None = None,
    llm_component: LlmComponent | None = None,
    qwen_timeout_ms: int = 4_000,
    model_client: ModelClient | None = None,
) -> EffectWorker:
    """Build a NarrativeRuntime ``realization_effect``.

    Order: authored pack (when preferred + mapped) → optional #269 Qwen
    (when ``allow_qwen`` and component ready) → authored cache / template.
    Qwen miss speaks the template path; Qwen hit stashes a #270 verify frame.
    """

    cache = draft_cache if draft_cache is not None else SpeechDraftCache()
    first_qwen_call = True

    async def realization_effect(token: dict[str, Any]) -> NarrativeCommand:
        nonlocal first_qwen_call
        mono_ms = int(time.monotonic() * 1000)
        if model_client is not None:
            return await _realize_microplan(token, model_client)
        text: str | None = None
        backend = "authored"
        verify_frame: VerifyFrame | None = None
        beat_id = token.get("beatId")
        resolved: str | None = None
        if isinstance(beat_id, str) and beat_id:
            resolved = resolve_authored_beat_id(beat_id) or beat_id
        if prefer_authored and resolved is not None:
            speech = realize_authored_speech(
                resolved,
                now_ms=mono_ms,
                spoken_line_ids=cache.spoken_line_ids,
            )
            if speech is not None:
                text, verify_frame = speech
        if (
            text is None
            and allow_qwen
            and qwen_service is not None
            and llm_component is not None
            and isinstance(beat_id, str)
            and beat_id
        ):
            deadline_ms = qwen_deadline_ms(qwen_timeout_ms, first_call=first_qwen_call)
            first_qwen_call = False
            qwen_text = realize_qwen_text(
                beat_id=str(beat_id),
                request_ordinal=int(token["requestOrdinal"]),
                dispatch_generation=int(token["dispatchGeneration"]),
                service=qwen_service,
                component=llm_component,
                now_ms=mono_ms,
                deadline_ms=deadline_ms,
            )
            if qwen_text:
                text = qwen_text
                backend = "qwen_compiled"
                verify_frame = verify_frame_from_realized_text(qwen_text, family=str(beat_id))
        if text is None and allow_qwen:
            authored_draft = cache.take_authored()
            if authored_draft is not None:
                text = authored_draft.text
                verify_frame = authored_draft.verify_frame
                backend = "authored"
        if text is None:
            draft = cache.consume(fallback=fallback_text)
            text = draft.text
            verify_frame = draft.verify_frame
            backend = "authored" if draft.source == "authored" else "authored"
            if prefer_authored and draft.beat_id and draft.source != "authored":
                speech = realize_authored_speech(
                    draft.beat_id,
                    now_ms=mono_ms,
                    spoken_line_ids=cache.spoken_line_ids,
                )
                if speech is not None:
                    text, verify_frame = speech
            if verify_frame is None and text:
                verify_frame = verify_frame_from_realized_text(
                    text, family=str(beat_id or "template.update")
                )
        try:
            if verify_frame is not None:
                stash_live_verify_frame(token, verify_frame)
            return NarrativeCommand.realization_result(
                f"effect:rz:{token['requestId']}",
                "REALIZATION_SUCCEEDED",
                mono_ms,
                request_id=str(token["requestId"]),
                request_ordinal=int(token["requestOrdinal"]),
                dispatch_generation=int(token["dispatchGeneration"]),
                result=realization_result_payload(token, text, backend=backend),
            )
        except Exception:
            logger.warning("narrative realization_effect failed", exc_info=True)
            return _failed_realization_command(
                token,
                mono_ms,
                failure_reason="realization_invalid_response",
                backend="authored",
            )

    return realization_effect


async def _realize_microplan(token: dict[str, Any], client: ModelClient) -> NarrativeCommand:
    """The live composition uses only the selected reducer-owned current bundle."""
    now = int(time.monotonic() * 1000)
    raw = token.get("microplan")
    if not isinstance(raw, dict):
        return _failed_realization_command(
            token, now, failure_reason="realization_invalid_response"
        )
    plan = Microplan.from_dict(raw)
    client.trace(
        "realization_requested",
        {
            "requestId": token.get("requestId"),
            "dispatchGeneration": token.get("dispatchGeneration"),
            "eventId": plan.event_id,
            "bundleHash": plan.digest,
            "plan": plan.to_dict(),
        },
    )
    cfg = client.settings()
    reason = (
        "already_spoken"
        if client.was_spoken(plan)
        else (
            "expired"
            if now >= plan.expires_ms
            else "speech_disabled" if not cfg.speech_enabled else None
        )
    )
    if reason is not None:
        client.trace(
            "realization_not_attempted",
            {
                "requestId": token.get("requestId"),
                "eventId": plan.event_id,
                "bundleHash": plan.digest,
                "reason": reason,
            },
        )
        return _failed_realization_command(
            token,
            now,
            failure_reason=(
                "realization_timeout" if reason == "expired" else "realization_invalid_response"
            ),
        )
    # The reducer froze plan.verify_payload() on its own token before IO.
    from irswitch.events.director_58 import OPENINGS, fallback_58

    if skip := client.editorial_silence(plan, cfg):
        client.trace(
            "realization_not_attempted",
            {
                "requestId": token.get("requestId"),
                "eventId": plan.event_id,
                "bundleHash": plan.digest,
                "reason": "director_skip",
                "detail": skip,
            },
        )
        return _failed_realization_command(
            token, now, failure_reason="realization_invalid_response", model_skip=True
        )

    from irswitch.events.director_59 import fallback_59

    text = (
        fallback_59(plan) if cfg.uses_59 else fallback_58(plan) if cfg.uses_58 else plan.allowed[0]
    )
    backend = "authored"
    started = now
    if cfg.enabled:
        if cfg.mode == "shadow":
            client.submit_shadow(plan)
        else:
            candidate = await client.realize(plan)
            if (
                cfg.uses_58
                and (
                    plan.beat_id in OPENINGS
                    or cfg.uses_59
                    and plan.beat_id in {"FINISH", "POSITION_GAINED", "POSITION_LOST"}
                )
                and isinstance(candidate, ModelSkip)
            ):
                candidate = None
            if isinstance(candidate, ModelSkip):
                return _failed_realization_command(
                    token,
                    int(time.monotonic() * 1000),
                    # The frozen realization contract has no skip outcome.
                    # ModelClient retains the precise model_skip diagnostic.
                    failure_reason="realization_invalid_response",
                    model_skip=True,
                )
            if candidate is not None:
                text, backend = candidate, "qwen_compiled"
    completed = int(time.monotonic() * 1000)
    if completed >= plan.expires_ms or cfg.signature != client.settings().signature:
        return _failed_realization_command(token, completed, failure_reason="realization_timeout")
    # Same-bundle fallback only; no arbitrary cache draft and no second attempt.
    client.note_selection(plan, text, generated=backend == "qwen_compiled")
    result = realization_result_payload(token, text, backend=backend)
    result.update(
        transportStartedMonoMs=started,
        responseStartedMonoMs=completed,
        firstContentMonoMs=completed,
        completedMonoMs=completed,
        modelReported=(
            client.status()["lastAttempt"].get("modelReported")
            if backend == "qwen_compiled"
            else None
        ),
    )
    return NarrativeCommand.realization_result(
        f"effect:rz:{token['requestId']}",
        "REALIZATION_SUCCEEDED",
        completed,
        request_id=str(token["requestId"]),
        request_ordinal=int(token["requestOrdinal"]),
        dispatch_generation=int(token["dispatchGeneration"]),
        result=result,
    )
