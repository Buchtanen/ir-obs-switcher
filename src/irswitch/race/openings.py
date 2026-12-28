"""Separate OBS and session openings with confirmation at playback, not publication."""

from __future__ import annotations

from dataclasses import dataclass, replace

from irswitch.events.envelope import EventEnvelope, make_envelope
from irswitch.overlay.models import RaceState


@dataclass
class Openings:
    stream_serial: int = 0
    welcome_pending: bool = False
    session: tuple[object, ...] | None = None
    brief: EventEnvelope | None = None
    next_at: float = 0.0
    heard_until: float = 0.0
    attempts: int = 0
    in_flight: str = ""

    def start_stream(self, now: float) -> None:
        self.stream_serial += 1
        self.welcome_pending = True
        self.next_at = now
        self.attempts = 0
        self.in_flight = ""

    def note_played(self, correlation: str, now: float) -> None:
        if not self.in_flight or not correlation.endswith(self.in_flight):
            return
        if self.welcome_pending:
            self.welcome_pending = False
        else:
            self.brief = None
        self.attempts = 0
        self.next_at = now + 13
        self.heard_until = self.next_at
        self.in_flight = ""

    def offer(
        self, state: RaceState, now: float, brief: EventEnvelope | None, track: str | None
    ) -> EventEnvelope | None:
        identity = (state.subsession_id, state.session_num, state.run_epoch, state.session_type)
        if self.session != identity:
            self.session = identity
            self.brief = None
            if not self.welcome_pending:
                self.in_flight = ""
                self.attempts = 0
                self.next_at = max(self.heard_until, now)
        if brief is not None:
            self.brief = brief
        if not state.connected or now < self.next_at or state.session_finished:
            return None
        if self.attempts >= 3:
            if self.welcome_pending:
                self.welcome_pending = False
            else:
                self.brief = None
            self.in_flight = ""
            self.attempts = 0
        if self.welcome_pending:
            event = make_envelope(
                event_type="STREAM_START",
                phase="ENTER",
                mode=state.overlay_mode,
                priority=45,
                monotonic_ms=int(now * 1000),
                metrics={"track": track} if track else {},
                correlation_id=f"broadcast:welcome:{self.stream_serial}",
            )
        elif self.brief:
            event = replace(
                self.brief,
                monotonic_ms=int(now * 1000),
                correlation_id=f"broadcast:session:{state.session_num}:{state.run_epoch}:{self.brief.event_type}",
            )
        else:
            return None
        self.in_flight = event.correlation_id or ""
        self.attempts += 1
        self.next_at = now + 9
        return event
