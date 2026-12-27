"""Entry point for the core service."""

from __future__ import annotations

import argparse
import asyncio
import logging
import signal
import sys
import threading
import webbrowser
from pathlib import Path

import aiohttp
from aiohttp import web

from irswitch.commentary.duck import restore_shared_ducker
from irswitch.config import AppConfig
from irswitch.config_reload import CommentaryConfigCoordinator
from irswitch.i18n import set_language
from irswitch.iracing.extractors import (
    extract_session_fields,
    resolve_session_identity,
    session_identity_changed,
)
from irswitch.iracing.reader import IRacingReader
from irswitch.logic.policy import Policy
from irswitch.logic.state_machine import StateMachine
from irswitch.models import DrivingMode, SwitchState
from irswitch.oauth import OAuthManager, create_oauth_manager
from irswitch.obs.client import ObsClient
from irswitch.obs.stream_status_refresh import (
    classify_streaming_edge,
    refresh_stream_status,
    schedule_post_stop_status_refresh,
)
from irswitch.server.api import (
    APP_COMMENTARY_CONFIG,
    APP_CONFIG,
    APP_CONFIG_PATH,
    create_app,
    get_app_config,
    get_current_state,
    get_restart_mode,
    get_stream_chapter_tracker,
    set_app_config,
    set_current_state,
    set_oauth_manager,
    set_obs_client,
    set_reader,
    set_restart_mode,
    set_shutdown_event,
    set_state_machine,
)
from irswitch.server.event_log import EventLog, get_event_log, set_event_log
from irswitch.server.metrics import get_metrics
from irswitch.server.task_registry import TaskRegistry
from irswitch.util.clock import now_ms
from irswitch.util.hotkeys import (
    is_hotkey_pressed,
    start_listener,
    stop_listener,
    was_hotkey_pressed_recently,
)
from irswitch.util.loading_tracker import (
    IN_SIM_MODES,
    LoadingTimeTracker,
    decide_process_loading_clock,
    should_start_process_loading_clock,
)
from irswitch.util.logging import (
    log_connection_lost,
    log_connection_restored,
    log_scene_switch,
    setup_logging,
)
from irswitch.util.notifications import set_notifications_enabled
from irswitch.util.single_instance import (
    InstanceAlreadyRunningError,
    ensure_single_instance,
)

logger = logging.getLogger(__name__)

# Cache thresholds for stream selection data (module-level constants)
STREAM_CACHE_FRESH_MS = 5000  # 5 seconds - fresh cache, use directly
STREAM_CACHE_GRACE_MS = 10000  # 10 seconds - stale cache, use API fallback


async def run_browser_oauth_flow(
    config: AppConfig,
    oauth_manager: OAuthManager,
    *,
    max_wait_seconds: float = 300.0,
    poll_interval: float = 2.0,
) -> bool:
    """
    Open browser for OAuth consent via /oauth/initiate and wait for callback token.

    Returns:
        True if authentication completed, False on timeout/failure.
    """
    api_url = f"http://127.0.0.1:{config.http_port}/oauth/initiate"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(api_url) as response:
                if response.status != 200:
                    body = await response.text()
                    logger.error(f"Failed to initiate OAuth: {response.status} {body}")
                    return False

                data = await response.json()
                auth_url = data["authorization_url"]
    except Exception as e:
        logger.error(f"Failed to call /oauth/initiate: {e}")
        return False

    logger.info("Opening browser for OAuth authorization...")
    logger.info(f"Authorization URL: {auth_url[:80]}...")
    logger.info(f"Redirect URI (must match Google Console): {oauth_manager.redirect_uri}")

    def open_browser() -> None:
        try:
            webbrowser.open(auth_url)
        except Exception as e:
            logger.warning(f"Failed to open browser: {e}")

    threading.Thread(target=open_browser, daemon=True).start()

    logger.info("Waiting for OAuth authorization... (complete in browser)")
    waited = 0.0
    while waited < max_wait_seconds:
        await asyncio.sleep(poll_interval)
        waited += poll_interval

        loaded = await oauth_manager.load_token()
        if loaded and oauth_manager.is_authenticated():
            logger.info("OAuth authorization completed successfully!")
            return True

        remaining = max_wait_seconds - waited
        if int(waited) % 20 < poll_interval:
            logger.info(f"Waiting for OAuth... ({remaining:.0f}s remaining)")

    logger.warning("OAuth authorization timed out - continuing without YouTube API access")
    return False


async def handle_oauth_flow(config: AppConfig, oauth_manager: OAuthManager | None) -> None:
    """
    Automated OAuth at startup.

    - Missing token → open browser and wait for consent
    - Existing token → probe refresh; on invalid_grant clear + open browser
    """
    if oauth_manager is None:
        logger.debug("OAuth not configured - skipping OAuth flow")
        return

    # Probe existing token (refresh if expired)
    async with aiohttp.ClientSession() as session:
        usable = await oauth_manager.ensure_refreshable(session)

    if usable:
        logger.info("OAuth already authenticated (token usable)")
        return

    logger.info("OAuth not usable - initiating automated browser authorization")
    await run_browser_oauth_flow(config, oauth_manager)


async def oauth_reauth_watchdog(
    config: AppConfig,
    oauth_manager: OAuthManager,
    reauth_event: asyncio.Event,
) -> None:
    """Background task: on revoked token, open browser and wait for reauth."""
    while True:
        try:
            await reauth_event.wait()
            reauth_event.clear()
            logger.warning("OAuth reauth watchdog: starting browser authorization flow")
            await run_browser_oauth_flow(config, oauth_manager, max_wait_seconds=300.0)
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"OAuth reauth watchdog error: {e}", exc_info=True)
            await asyncio.sleep(5.0)


def build_parser() -> argparse.ArgumentParser:
    """Build command line argument parser."""
    parser = argparse.ArgumentParser(description="iRacing OBS scene switcher")
    parser.add_argument("--config", required=True, help="Path to config INI")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Feed overlay with synthetic race/bio/system data (no iRacing required)",
    )
    parser.add_argument(
        "--replay",
        default=None,
        help="Replay overlay JSONL recording into the overlay bus",
    )
    return parser


async def _stop_after_quit(
    config: AppConfig, obs_client: ObsClient, event_log: EventLog, expected_duration_ms: float
) -> None:
    """Check the current output once when its own QUIT deadline expires."""
    is_streaming, duration_ms = await obs_client.get_stream_status()
    # Do not stop a different broadcast started during the wait, even if an
    # intervening disconnect hid the OBS stop/start edge.
    if is_streaming and duration_ms is not None and duration_ms + 1000 < expected_duration_ms:
        logger.info("Skipping previous QUIT timer for a newer OBS stream")
        return
    if is_streaming:
        success = await obs_client.stop_stream()
        if success:
            logger.info(f"Auto-stopped stream {config.stop_stream_after_seconds}s after QUIT")
            await event_log.add_event(
                "stream_stopped",
                f"Stream stopped automatically {config.stop_stream_after_seconds}s after QUIT (was running)",
                {
                    "reason": "auto_stop_quit",
                    "was_streaming": True,
                    "delay_seconds": config.stop_stream_after_seconds,
                },
            )
        else:
            logger.warning("Failed to auto-stop stream after QUIT")
            await event_log.add_event(
                "stream_stop_failed",
                f"Failed to auto-stop stream {config.stop_stream_after_seconds}s after QUIT",
                {
                    "reason": "auto_stop_quit",
                    "was_streaming": True,
                    "error": "stop_failed",
                },
            )
    else:
        logger.debug("Stream not running, skipping auto-stop")
        await event_log.add_event(
            "stream_stop_skipped",
            f"Stream stop skipped: not running {config.stop_stream_after_seconds}s after QUIT",
            {
                "reason": "auto_stop_quit",
                "was_streaming": False,
                "delay_seconds": config.stop_stream_after_seconds,
            },
        )

    try:
        get_stream_chapter_tracker().prepare_vod_flush()
    except Exception:
        logger.exception("Failed arming YouTube VOD chapter flush after QUIT")


async def main_loop(
    config: AppConfig,
    reader: IRacingReader,
    obs_client: ObsClient,
    state_machine: StateMachine,
    initial_state: SwitchState,
) -> None:
    """
    Main event loop coordinating all components.

    Args:
        config: Application configuration
        reader: iRacing reader
        obs_client: OBS client
        state_machine: State machine
        initial_state: Initial switch state
    """
    current_state = initial_state
    set_current_state(current_state)

    # Calculate polling interval
    poll_interval = 1.0 / config.poll_hz

    # Track previous mode to detect loading�active transitions
    prev_iracing_mode: DrivingMode | None = None
    prev_was_loading_process = False
    process_was_running = False

    # Loading tracker
    loading_tracker = LoadingTimeTracker(
        default_loading_time_seconds=config.default_loading_time_seconds
    )

    # Auto-start broadcast tracking
    loading_start_ts = None  # type: float | None
    auto_start_scheduled_ts = None  # type: float | None
    auto_start_triggered = False

    # Auto-stop stream tracking
    quit_detected_ts: float | None = None
    pending_stop_since: float | None = None
    duration_at_quit_ms = 0
    quit_reset_active = False  # Flag to prevent QUIT mode after reset
    quit_reset_disconnect_ts: float | None = (
        None  # Timestamp when iRacing disconnected after QUIT reset
    )
    last_valid_mode: DrivingMode | None = (
        None  # Track last valid mode (not None) for QUIT detection
    )

    # Stream title tracking
    last_stream_title: str | None = None
    last_broadcast_id: str | None = None
    last_stream_selected: bool = False  # Track if stream was selected
    last_stream_ready_selected: bool = False  # Track if stream is ready (selected and configured)
    last_stream_selection_check_ts: float = 0.0  # Timestamp of last stream selection check
    stream_selection_consecutive_readings: int = 0  # Consecutive readings for stability
    stream_selection_min_confirm_count: int = (
        3  # Need 3 consecutive same readings to confirm change
    )
    # OBS streaming edge → refresh YouTube liveBroadcast status (title/status/privacy)
    last_obs_streaming: bool | None = None
    last_obs_duration_ms: int | None = None
    loop_background_tasks = TaskRegistry()

    event_log = get_event_log()
    # Seed shared runtime holder so tests/hot-reload cannot pick up a stale config
    # from a previous test or leave the loop on a closed-over outdated object.
    set_app_config(config)
    logger.info("Starting main loop")

    while True:
        try:
            # Pick up config hot-reloaded via POST /config/reload
            runtime_config = get_app_config()
            if runtime_config is not None:
                config = runtime_config
            poll_interval = 1.0 / config.poll_hz
            loading_tracker.default_loading_time_seconds = config.default_loading_time_seconds

            # Poll iRacing
            iracing_mode = await reader.read_mode()
            # Store actual iRacing mode before it might be modified by quit_reset_active
            actual_iracing_mode = iracing_mode

            # Loading screen detection and tracking
            # NEW: Use process detection for more accurate loading screen detection
            # Loading screen = iRacing process is running but SDK is not connected
            # Process check uses subprocess (tasklist); keep it off the event loop
            iracing_process_running = await asyncio.to_thread(reader.is_process_running)
            sdk_connected = reader.is_connected()

            # Loading screen: process running but SDK not connected
            is_loading = iracing_process_running and not sdk_connected
            was_loading = prev_iracing_mode is None and not sdk_connected

            # Track first connection for auto-start stream logic
            # When we go from loading (process running, SDK not connected) to connected,
            # this is the end of loading screen
            prev_loading_process = prev_was_loading_process

            # First connection: was loading (process running, SDK not connected) and now connected
            is_first_connection = (
                prev_loading_process and sdk_connected and iracing_mode is not None
            )

            # Update tracking
            prev_was_loading_process = is_loading

            # An SDK drop or a lingering sim process after QUIT is not a new load.
            process_started = iracing_process_running and not process_was_running
            process_was_running = iracing_process_running
            if process_started and iracing_mode not in {DrivingMode.QUIT, DrivingMode.RESTART}:
                pending_stop_since = None
                if quit_detected_ts is not None or quit_reset_active:
                    quit_detected_ts = None
                    quit_reset_active = False
                    quit_reset_disconnect_ts = None
                    last_valid_mode = None
            if (
                process_started
                and last_valid_mode is None
                and should_start_process_loading_clock(
                    process_running=iracing_process_running,
                    sdk_connected=sdk_connected,
                    already_tracking=loading_tracker.is_loading() or loading_start_ts is not None,
                    quitting=quit_reset_active
                    or quit_detected_ts is not None
                    or iracing_mode in {DrivingMode.QUIT, DrivingMode.RESTART},
                )
            ):
                loading_start_ts = now_ms()
                auto_start_scheduled_ts = None
                auto_start_triggered = False
                loading_tracker.start_loading()
                logger.info("Loading screen detected (iRacing process running, SDK not connected)")
                await event_log.add_event(
                    "loading_started",
                    "iRacing loading screen started (process detected)",
                    {"process_running": True, "sdk_connected": False},
                )

            # Handle first connection (end of loading) - for auto-start purposes
            if is_first_connection:
                logger.info("First connection detected - loading screen ended")

            # Update last_valid_mode when we have a valid mode (not None, not QUIT, not RESTART)
            if iracing_mode is not None and iracing_mode not in (
                DrivingMode.QUIT,
                DrivingMode.RESTART,
                DrivingMode.CONNECTING,
                DrivingMode.LOADING,
            ):
                last_valid_mode = iracing_mode

            # Detect "implicit QUIT" - when iRacing was in game (had a valid mode) and process stops
            # Use last_valid_mode instead of prev_iracing_mode because prev might be None during loading
            # IMPORTANT: Don't detect QUIT during loading screen (process running, SDK not connected)
            was_in_game = last_valid_mode is not None
            is_now_truly_disconnected = (
                iracing_mode is None and not sdk_connected and not iracing_process_running
            )
            implicit_quit = was_in_game and is_now_truly_disconnected and not quit_reset_active

            # If we're already in QUIT mode (quit_detected_ts is set), continue QUIT mode
            # until it resets (after 15 seconds)
            if quit_detected_ts is not None and iracing_mode is None and not quit_reset_active:
                iracing_mode = DrivingMode.QUIT

            if implicit_quit:
                # Treat this as QUIT mode
                iracing_mode = DrivingMode.QUIT
                logger.info(
                    f"Implicit QUIT detected - iRacing process stopped after being in {last_valid_mode.value if last_valid_mode else 'game'}"
                )
                # DON'T clear last_valid_mode here - it will be cleared after QUIT reset
                # This allows QUIT mode to persist until the 15-second reset
                if loading_tracker.is_loading():
                    loading_tracker.cancel_loading()
                    loading_start_ts = None
                    auto_start_scheduled_ts = None
                    auto_start_triggered = False

            # Only track loading if we're transitioning from a known mode (not None) to None
            # This prevents tracking loading on first iteration when prev_iracing_mode is None
            # IMPORTANT: Don't reset loading_start_ts if it's already set and auto_start hasn't triggered yet
            # This preserves the first_connection loading_start_ts for auto-start
            if is_loading and not was_loading and prev_iracing_mode is not None:
                # In-session loading UI (SDK drop while process stays up). Do not
                # restart the process→in-sim clock used for auto-start average.
                logger.debug("In-session loading UI; process→in-sim clock not restarted")

                # Try to read session info during loading
                session_info = await reader.read_session_info()
                session_type = None
                session_num = None
                session_name = None
                if session_info:
                    session_type, session_name, session_num, _total = extract_session_fields(
                        session_info
                    )
                    logger.info(
                        f"Session info during loading: type={session_type}, num={session_num}, name={session_name}"
                    )

                await event_log.add_event(
                    "loading_started",
                    "iRacing loading screen started"
                    + (f" - {session_type}" if session_type else ""),
                    {
                        "previous_mode": (prev_iracing_mode.value if prev_iracing_mode else None),
                        "session_type": session_type,
                        "session_num": session_num,
                        "session_name": str(session_name) if session_name else None,
                    },
                )

            elif not is_loading and was_loading and not is_first_connection:
                # SDK/mode flicker is not the end of a cold-start load. Record
                # only when OBS is on an in-sim scene (see process loading clock).
                logger.debug("Loading flag cleared; process→in-sim clock kept if still tracking")

            # QUIT mode handling: reset to CONNECTING after 15 seconds
            # If quit_reset_active is True, ignore QUIT mode and treat as disconnected
            if quit_reset_active:
                # After reset, ignore QUIT mode until iRacing actually disconnects and stays disconnected
                # Check if iRacing is actually disconnected (not just QUIT mode)
                if not sdk_connected and not iracing_process_running and iracing_mode is None:
                    # iRacing disconnected - start tracking disconnect time
                    if quit_reset_disconnect_ts is None:
                        quit_reset_disconnect_ts = now_ms()
                    # Only clear reset flag after iRacing has been disconnected for at least 2 seconds
                    elif now_ms() - quit_reset_disconnect_ts >= 2000:
                        # iRacing has been disconnected for 2+ seconds - clear reset flag
                        quit_reset_active = False
                        quit_detected_ts = None
                        quit_reset_disconnect_ts = None
                elif iracing_mode is not None and iracing_mode != DrivingMode.QUIT:
                    # Mode changed away from QUIT to something else (e.g., IDLE, RACE) - clear reset flag
                    quit_reset_active = False
                    quit_detected_ts = None
                    quit_reset_disconnect_ts = None
                else:
                    # Still in QUIT mode (or None after reset), but we've reset - treat as disconnected
                    # Reset disconnect timestamp if iRacing reconnected
                    quit_reset_disconnect_ts = None
                    if iracing_mode == DrivingMode.QUIT:
                        # Ignore QUIT mode - set to None to force CONNECTING state
                        iracing_mode = None

            if iracing_mode == DrivingMode.QUIT and not quit_reset_active:
                if quit_detected_ts is None:
                    quit_detected_ts = now_ms()
                    if config.auto_stop_stream and last_obs_streaming is True:
                        pending_stop_since = quit_detected_ts
                        duration_at_quit_ms = last_obs_duration_ms or 0
                    logger.debug("QUIT detected, starting reset timer")

                elapsed_ms = now_ms() - quit_detected_ts
                quit_reset_seconds = 15  # Always reset QUIT after 15 seconds

                # Reset QUIT to CONNECTING after 15 seconds (regardless of stream status)
                if elapsed_ms >= quit_reset_seconds * 1000:
                    logger.info(f"QUIT mode reset to CONNECTING after {quit_reset_seconds}s")
                    # Switch to safe scene
                    if obs_client.is_connected():
                        await obs_client.set_scene(config.safe_scene)
                        logger.info(f"Switched to safe scene after QUIT reset: {config.safe_scene}")
                    # Set flag to ignore QUIT mode and treat as disconnected
                    quit_reset_active = True
                    quit_reset_disconnect_ts = None  # Will be set when iRacing actually disconnects
                    iracing_mode = None
                    # Reset QUIT tracking
                    quit_detected_ts = None
                    last_valid_mode = None  # Clear last_valid_mode after QUIT reset
            elif iracing_mode is not None and iracing_mode != DrivingMode.QUIT:
                # Reset QUIT tracking when not in QUIT mode (but not when None after reset)
                # Only clear if iRacing is actually connected and in a non-QUIT mode
                quit_detected_ts = None
                quit_reset_active = False

            # The safe scene resets after 15s. Its lifetime must not truncate
            # the configured stop delay, which can be longer than that.
            if not config.auto_stop_stream or actual_iracing_mode not in (None, DrivingMode.QUIT):
                pending_stop_since = None
            if pending_stop_since is not None:
                stop_elapsed_ms = now_ms() - pending_stop_since
                if stop_elapsed_ms >= config.stop_stream_after_seconds * 1000:
                    pending_stop_since = None
                    await _stop_after_quit(
                        config, obs_client, event_log, duration_at_quit_ms + stop_elapsed_ms
                    )

            # Reset RESTART mode when entering LOBBY (active game lobby)
            # But NOT when transitioning from loading screen (None → LOBBY)
            # Loading screen returns None, so prev_iracing_mode == None means "was loading"

            # Map IDLE to LOBBY for RESTART reset check
            current_mode_for_restart = (
                DrivingMode.LOBBY if iracing_mode == DrivingMode.IDLE else iracing_mode
            )

            if current_mode_for_restart == DrivingMode.LOBBY and get_restart_mode():
                # Only reset if coming from actual game state, not loading screen
                if prev_iracing_mode is not None:
                    set_restart_mode(False)
                    logger.info(
                        f"RESTART mode deactivated (entered LOBBY from {prev_iracing_mode.value})"
                    )

            # Update previous mode for future use
            prev_iracing_mode = iracing_mode

            # Check for RESTART: QUIT + hotkey pressed (or sticky mode)
            if iracing_mode == DrivingMode.QUIT:
                hotkey_now = is_hotkey_pressed()
                hotkey_recent = was_hotkey_pressed_recently()
                restart_mode_active = get_restart_mode()

                # Activate RESTART mode on hotkey, or use sticky mode
                if hotkey_now or hotkey_recent:
                    if not restart_mode_active:
                        set_restart_mode(True)
                        logger.info("RESTART mode activated (hotkey pressed)")
                    iracing_mode = DrivingMode.RESTART
                elif restart_mode_active:
                    # Sticky mode - keep using RESTART until IDLE
                    iracing_mode = DrivingMode.RESTART

            # Get current OBS scene first (needed for state machine)
            obs_current_scene = await obs_client.get_current_scene()

            # Detect loading screen (iracing_mode is None when SessionTime is empty)
            is_loading = iracing_mode is None
            # Note: is_first_connection is already calculated earlier in the loop (line ~161)
            # We use the existing value here instead of recalculating

            # Sync local current_state with global state (in case it was changed via API, e.g. toggle autoswitch)
            global_state = get_current_state()
            if global_state is not None:
                current_state = global_state

            # Tick state machine to get new state
            new_state = state_machine.tick(
                current_state, iracing_mode, obs_current_scene, is_loading=is_loading
            )

            # Auto-start broadcast logic (during loading)
            is_loading_state = new_state.mode == DrivingMode.LOADING
            # Do not start/end the process→in-sim clock from SM LOADING or
            # auto-start. Clock starts on process detect and records on in-sim scene.

            # Reset auto-start tracking when iRacing truly disconnects (CONNECTING state AND process not running)
            # This prevents auto-start from triggering after iRacing quits
            # BUT: Don't reset during loading screen (process running, SDK not connected)
            is_truly_disconnected = (
                new_state.mode == DrivingMode.CONNECTING and not iracing_process_running
            )
            if is_truly_disconnected and loading_start_ts is not None and not is_first_connection:
                # iRacing truly disconnected (process not running) - cancel any pending auto-start
                if loading_tracker.is_loading():
                    loading_tracker.cancel_loading()
                loading_start_ts = None
                auto_start_scheduled_ts = None
                auto_start_triggered = False
            # Check if we're in LOADING state (either from state machine or directly from is_loading)
            is_loading_state = new_state.mode == DrivingMode.LOADING
            is_loading_direct = (
                is_loading and new_state.connected_iracing
            )  # Loading when iRacing is connected but mode is None
            # First connection is treated as "end of loading" - we should try auto-start immediately
            # Also try auto-start if loading_start_ts is set and auto_start hasn't triggered yet
            has_pending_auto_start = loading_start_ts is not None and not auto_start_triggered
            # Auto-start should only happen when:
            # 1. In LOADING state (iRacing connected, loading screen)
            # 2. Loading screen via process detection (process running, SDK not connected)
            # 3. First connection (just connected to iRacing)
            # 4. Pending auto-start AND (iRacing is connected OR loading screen)
            iracing_is_connected_or_loading = (
                new_state.connected_iracing or is_first_connection or is_loading
            )
            should_try_auto_start = (
                is_loading_state
                or is_loading_direct
                or is_first_connection
                or is_loading
                or (has_pending_auto_start and iracing_is_connected_or_loading)
            )

            if (
                should_try_auto_start
                and config.auto_start_broadcast
                and loading_start_ts is not None
                and iracing_process_running
                and iracing_mode not in {DrivingMode.QUIT, DrivingMode.RESTART}
                and not quit_reset_active
            ):
                if auto_start_scheduled_ts is None:
                    # Calculate when to start broadcast
                    avg_loading = loading_tracker.get_average_loading_time()
                    use_default = len(loading_tracker.history) == 0
                    if use_default:
                        logger.info(
                            f"No loading history available, using default: "
                            f"{config.default_loading_time_seconds}s"
                        )

                    start_delay_ms = int(avg_loading * config.auto_start_at_percent / 100.0 * 1000)
                    auto_start_scheduled_ts = loading_start_ts + start_delay_ms
                    logger.debug(
                        f"Auto-start broadcast scheduled at {start_delay_ms}ms "
                        f"({config.auto_start_at_percent}% of {avg_loading:.2f}s average)"
                    )

                current_ts = now_ms()
                # A faster cold load can reach the in-sim scene just before the
                # estimate. Use the existing readiness gate before recording
                # the load and clearing its timer at the end of this tick.
                reached_sim = sdk_connected and actual_iracing_mode in IN_SIM_MODES
                if (
                    not auto_start_triggered
                    and auto_start_scheduled_ts is not None
                    and (current_ts >= auto_start_scheduled_ts or reached_sim)
                ):
                    # Calculate cache age for decision making
                    cache_age_ms = current_ts - last_stream_selection_check_ts

                    # Determine data source: fresh cache, stale cache with API fallback, or forced API
                    if last_stream_selected and cache_age_ms <= STREAM_CACHE_FRESH_MS:
                        # Fresh cache - use cached values directly
                        is_ready = last_stream_ready_selected
                        is_streaming = False  # ready_selected implies not streaming
                        data_source = "cache_fresh"
                        logger.debug(f"Using fresh cache for auto-start (age={cache_age_ms}ms)")
                    elif last_stream_selected and cache_age_ms <= STREAM_CACHE_GRACE_MS:
                        # Stale cache - use API fallback for reliability
                        is_ready = await obs_client.is_broadcast_ready()
                        is_streaming, _ = await obs_client.get_stream_status()
                        data_source = "cache_stale_api"
                        logger.debug(f"Stale cache, using API fallback (age={cache_age_ms}ms)")
                    else:
                        # Cache too old or no cache - forced API call
                        is_ready = await obs_client.is_broadcast_ready()
                        is_streaming, _ = await obs_client.get_stream_status()
                        data_source = "api_fallback"
                        logger.debug(f"Cache expired, using API (age={cache_age_ms}ms)")

                    # Attempt to start stream
                    if is_ready and not is_streaming:
                        success = await obs_client.start_stream()
                        if success:
                            logger.info(f"Auto-started broadcast during loading ({data_source})")
                            await event_log.add_event(
                                "stream_started",
                                f"Stream started automatically during loading ({data_source})",
                                {
                                    "reason": "auto_start_loading",
                                    "data_source": data_source,
                                    "cache_age_ms": cache_age_ms,
                                },
                            )
                        else:
                            logger.warning("Failed to auto-start broadcast during loading")
                            await event_log.add_event(
                                "stream_start_failed",
                                "Failed to auto-start stream during loading",
                                {
                                    "reason": "auto_start_loading",
                                    "data_source": data_source,
                                    "error": "start_failed",
                                },
                            )
                    else:
                        if not is_ready:
                            logger.debug("Broadcast not ready for auto-start")
                            await event_log.add_event(
                                "stream_start_skipped",
                                "Stream start skipped: broadcast not ready",
                                {
                                    "reason": "auto_start_loading",
                                    "data_source": data_source,
                                    "cache_age_ms": cache_age_ms,
                                },
                            )
                        if is_streaming:
                            logger.debug("Stream already running, skipping auto-start")
                            await event_log.add_event(
                                "stream_start_skipped",
                                "Stream start skipped: already running",
                                {
                                    "reason": "auto_start_loading",
                                    "data_source": data_source,
                                },
                            )

                    auto_start_triggered = True  # Only try once per loading

            # Use connection states from state machine (already handles QUIT/RESTART correctly)
            connected_iracing = new_state.connected_iracing
            connected_obs = new_state.connected_obs

            # Update session info when entering RACE, GARAGE, or LOBBY mode
            session_type = new_state.session_type
            session_name = new_state.session_name
            session_num = new_state.session_num
            total_sessions = (
                new_state.total_sessions if hasattr(new_state, "total_sessions") else None
            )

            # Check if iRacing is actually connected (not just state machine's view)
            # Use reader.is_connected() to check actual connection status
            iracing_actually_connected = reader.is_connected()
            # Read session info when mode changes to RACE, GARAGE, or LOBBY
            # Also read when transitioning from LOADING to LOBBY (session info should be available)
            # Use actual_iracing_mode (before quit_reset_active modification) to check if we're in LOBBY/RACE/GARAGE
            # This ensures session info is read even when quit_reset_active forces CONNECTING state
            actual_mode_for_session = actual_iracing_mode
            if (
                actual_mode_for_session == DrivingMode.LOBBY
                or actual_mode_for_session == DrivingMode.IDLE
            ):
                actual_mode_for_session = DrivingMode.LOBBY
            is_actual_race_garage_lobby = actual_mode_for_session in (
                DrivingMode.RACE,
                DrivingMode.GARAGE,
                DrivingMode.LOBBY,
            )

            if is_actual_race_garage_lobby and iracing_actually_connected:
                # Overlay telemetry already has SessionInfo YAML. Re-extract every
                # tick so Practice→Qualify→Race updates while driving mode stays RACE.
                session_info = reader.session_sdk_payload()
                if not session_info:
                    session_info = await reader.read_session_info() or {}
                session_type, session_name, session_num, total_sessions = resolve_session_identity(
                    session_info,
                    prev_type=current_state.session_type,
                    prev_name=current_state.session_name,
                    prev_num=current_state.session_num,
                    prev_total=current_state.total_sessions,
                )

            # Log only when identity actually changed vs committed state.
            # Always copy extracted fields onto new_state if the SM dropped them
            # (historically total_sessions) so we do not spam the same line.
            if session_identity_changed(
                current_state.session_type,
                current_state.session_name,
                current_state.session_num,
                current_state.total_sessions,
                session_type,
                session_name,
                session_num,
                total_sessions,
            ):
                session_num_display = None
                if session_num is not None:
                    if total_sessions is not None and total_sessions > 0:
                        session_num_display = f"{session_num + 1} of {total_sessions}"
                    else:
                        session_num_display = str(session_num + 1)
                logger.info(
                    f"Session info updated: type={session_type}, num={session_num_display}, name={session_name}"
                )
            if session_identity_changed(
                new_state.session_type,
                new_state.session_name,
                new_state.session_num,
                new_state.total_sessions,
                session_type,
                session_name,
                session_num,
                total_sessions,
            ):
                new_state = SwitchState(
                    connected_iracing=new_state.connected_iracing,
                    connected_obs=new_state.connected_obs,
                    autoswitch=new_state.autoswitch,
                    override_scene=new_state.override_scene,
                    override_until=new_state.override_until,
                    mode=new_state.mode,
                    target_scene=new_state.target_scene,
                    current_scene=new_state.current_scene,
                    last_switch_ts=new_state.last_switch_ts,
                    reason=new_state.reason,
                    session_type=session_type,
                    session_name=session_name,
                    session_num=session_num,
                    total_sessions=total_sessions,
                    stream_extended_info=new_state.stream_extended_info,
                )

            # Update connection states
            event_log = get_event_log()

            # Log mode change only (not every cycle) - compare with new_state.mode, not current_state.mode
            if new_state.mode != current_state.mode:
                logger.info(
                    f"iRacing mode changed: {current_state.mode.value} -> {new_state.mode.value}"
                )
                # Add event for mode change to game modes
                if new_state.mode in (
                    DrivingMode.RACE,
                    DrivingMode.GARAGE,
                    DrivingMode.LOBBY,
                ):
                    await event_log.add_event(
                        "game_started",
                        f"Game started: {new_state.mode.value}",
                        {"mode": new_state.mode.value},
                    )
            metrics = get_metrics()

            # Only log connection changes if not in QUIT/RESTART mode (to avoid spam)
            # QUIT/RESTART are considered disconnected, so connection state changes during these modes are expected
            is_quit_or_restart = new_state.mode in (
                DrivingMode.QUIT,
                DrivingMode.RESTART,
            )

            if connected_iracing != current_state.connected_iracing:
                metrics.set_iracing_connected(connected_iracing)
                # Only log if not in QUIT/RESTART mode, or if transitioning TO connected (not FROM)
                if not is_quit_or_restart or connected_iracing:
                    if connected_iracing:
                        log_connection_restored(logger, "iRacing")
                        await event_log.add_event(
                            "connection_restored", "iRacing connection restored"
                        )
                    else:
                        log_connection_lost(logger, "iRacing")
                        await event_log.add_event("connection_lost", "iRacing connection lost")

            if connected_obs != current_state.connected_obs:
                metrics.set_obs_connected(connected_obs)
                if connected_obs:
                    log_connection_restored(logger, "OBS")
                    await event_log.add_event("connection_restored", "OBS connection restored")
                    # If we're in CONNECTING state and OBS just connected, switch to safe_scene
                    if new_state.mode == DrivingMode.CONNECTING and obs_client.is_connected():
                        obs_current = await obs_client.get_current_scene()
                        if new_state.target_scene != obs_current:
                            # Switch to safe_scene if not already on it
                            switch_start = now_ms()
                            success = await obs_client.set_scene(new_state.target_scene)
                            if success:
                                latency = now_ms() - switch_start
                                log_scene_switch(
                                    logger,
                                    new_state.target_scene,
                                    "obs_connected_safe_scene",
                                    latency_ms=latency,
                                )
                                metrics = get_metrics()
                                metrics.record_scene_switch(latency)
                                await event_log.add_event(
                                    "scene_switch",
                                    f"Scene switched to safe scene after OBS connection: {new_state.target_scene}",
                                    {
                                        "scene": new_state.target_scene,
                                        "reason": "obs_connected_safe_scene",
                                        "latency_ms": latency,
                                    },
                                )
                                # Update state with new current scene
                                new_state = SwitchState(
                                    connected_iracing=new_state.connected_iracing,
                                    connected_obs=new_state.connected_obs,
                                    autoswitch=new_state.autoswitch,
                                    override_scene=new_state.override_scene,
                                    override_until=new_state.override_until,
                                    mode=new_state.mode,
                                    target_scene=new_state.target_scene,
                                    current_scene=new_state.target_scene,  # Updated after switch
                                    last_switch_ts=now_ms(),
                                    reason=new_state.reason,
                                    session_type=new_state.session_type,
                                    session_name=new_state.session_name,
                                    session_num=new_state.session_num,
                                )
                                set_current_state(new_state)
                else:
                    log_connection_lost(logger, "OBS")
                    await event_log.add_event("connection_lost", "OBS connection lost")
                    # Reset stream title tracking when OBS disconnects
                    last_stream_title = None
                    last_broadcast_id = None
                    last_stream_selected = False
                    last_obs_streaming = None
                    loop_background_tasks.cancel("youtube_post_stop_status_refresh")
                    # Reconnect is owned solely by background_obs_connect task
            # When OBS is down, background_obs_connect owns reconnect (avoid dual connect races)

            # State machine already ticked above (with session info updated if needed)
            set_current_state(new_state)

            # Check stream selection status (without periodic title fetching)
            if connected_obs and obs_client.is_connected():
                try:
                    is_streaming, last_obs_duration_ms = await obs_client.get_stream_status()

                    # Auto-refresh YouTube video/broadcast status on OBS start/stop
                    stream_edge = classify_streaming_edge(last_obs_streaming, is_streaming)
                    if stream_edge is not None:
                        pending_stop_since = None
                    if stream_edge == "obs_stream_started":
                        loop_background_tasks.cancel("youtube_post_stop_status_refresh")
                        title, _ = await refresh_stream_status(
                            obs_client, event_log, "obs_stream_started"
                        )
                        if title:
                            last_stream_title = title
                        try:
                            from irswitch.commentary.stream_context import (
                                notify_overlay_stream_started,
                            )

                            notify_overlay_stream_started()
                        except Exception:
                            logger.debug("stream-start commentary hook failed", exc_info=True)
                        state_now = get_current_state()
                        if state_now is not None:
                            set_current_state(state_now)
                    elif stream_edge == "obs_stream_stopped":

                        async def _rebroadcast() -> None:
                            state_now = get_current_state()
                            if state_now is not None:
                                set_current_state(state_now)

                        title, _ = await refresh_stream_status(
                            obs_client, event_log, "obs_stream_stopped"
                        )
                        if title:
                            last_stream_title = title
                        state_now = get_current_state()
                        if state_now is not None:
                            set_current_state(state_now)
                        schedule_post_stop_status_refresh(
                            obs_client=obs_client,
                            event_log=event_log,
                            spawn=lambda name, coro: loop_background_tasks.spawn(
                                name, coro, replace=True
                            ),
                            on_done=_rebroadcast,
                        )
                    last_obs_streaming = is_streaming

                    is_selected, is_ready_selected = await obs_client.is_stream_selected()

                    # Update cache timestamp for auto-start logic
                    current_check_ts = now_ms()
                    last_stream_selection_check_ts = current_check_ts

                    # Apply hysteresis/debouncing to stream selection detection
                    # Require multiple consecutive readings to confirm change
                    if is_selected != last_stream_selected:
                        stream_selection_consecutive_readings += 1
                        if (
                            stream_selection_consecutive_readings
                            >= stream_selection_min_confirm_count
                        ):
                            # Confirmed change - process it
                            stream_selection_consecutive_readings = 0

                            if is_selected:
                                # Stream was selected - NOW fetch title (only when needed)
                                logger.info(
                                    f"Stream selected in OBS (streaming: {is_streaming}, ready: {is_ready_selected})"
                                )
                                try:
                                    # Force refresh so we get fresh data from YouTube API
                                    # (important if OAuth was already authenticated at startup)
                                    (
                                        stream_title,
                                        stream_description,
                                    ) = await obs_client.refresh_stream_info(
                                        "stream_selected", force=True
                                    )
                                    last_broadcast_id = obs_client.get_cached_broadcast_id()
                                    await event_log.add_event(
                                        "stream_selected",
                                        "Stream selected in OBS",
                                        {
                                            "is_streaming": is_streaming,
                                            "is_ready": is_ready_selected,
                                            "stream_title": stream_title,
                                        },
                                    )
                                    if stream_title:
                                        logger.info(f"Stream title detected: {stream_title}")
                                        last_stream_title = stream_title
                                except Exception as e:
                                    logger.warning(
                                        f"Failed to get stream info when stream selected: {e}"
                                    )
                                    await event_log.add_event(
                                        "stream_selected",
                                        "Stream selected in OBS",
                                        {
                                            "is_streaming": is_streaming,
                                            "is_ready": is_ready_selected,
                                            "stream_title": None,
                                        },
                                    )
                            else:
                                logger.info("Stream deselected in OBS")
                                await event_log.add_event(
                                    "stream_deselected", "Stream deselected in OBS", {}
                                )
                                last_stream_title = None
                                last_broadcast_id = None
                            last_stream_selected = is_selected
                            last_stream_ready_selected = is_ready_selected
                        else:
                            # Still accumulating confirming readings
                            logger.debug(
                                f"Stream selection unstable: {is_selected} (reading {stream_selection_consecutive_readings}/{stream_selection_min_confirm_count})"
                            )
                    else:
                        # Same as last reading, reset counter
                        stream_selection_consecutive_readings = 0
                        last_stream_selected = is_selected
                        last_stream_ready_selected = is_ready_selected

                        # While selected, detect OBS broadcast_id A→B without a deselect edge
                        if is_selected:
                            try:
                                current_broadcast_id = await obs_client.get_current_broadcast_id()
                                if (
                                    last_broadcast_id
                                    and current_broadcast_id
                                    and current_broadcast_id != last_broadcast_id
                                ):
                                    previous_broadcast_id = last_broadcast_id
                                    logger.info(
                                        f"OBS broadcast_id changed: {previous_broadcast_id} → {current_broadcast_id}"
                                    )
                                    (
                                        stream_title,
                                        stream_description,
                                    ) = await obs_client.refresh_stream_info(
                                        "broadcast_id_changed", force=True
                                    )
                                    last_broadcast_id = (
                                        obs_client.get_cached_broadcast_id() or current_broadcast_id
                                    )
                                    if stream_title:
                                        last_stream_title = stream_title
                                    await event_log.add_event(
                                        "stream_broadcast_changed",
                                        "Stream broadcast_id changed in OBS",
                                        {
                                            "previous_broadcast_id": previous_broadcast_id,
                                            "broadcast_id": current_broadcast_id,
                                            "stream_title": stream_title,
                                        },
                                    )
                            except Exception as e:
                                logger.debug(f"Failed to check broadcast_id change: {e}")

                        # Check if stream is selected and OAuth is ready, but stream info is not loaded
                        # This handles the case where OAuth becomes ready after stream is already selected
                        # Only check once per stream selection to avoid infinite loop
                        if is_selected and is_ready_selected and not last_stream_title:
                            # Check if OAuth manager is set and authenticated
                            if (
                                obs_client._oauth_manager
                                and obs_client._oauth_manager.is_authenticated()
                            ):
                                # Check cached stream info first - if it exists, use it
                                cached_title, cached_desc, _, _ = (
                                    obs_client.get_cached_stream_info()
                                )
                                if cached_title:
                                    logger.info(f"Using cached stream title: {cached_title}")
                                    last_stream_title = cached_title
                                    if last_broadcast_id is None:
                                        last_broadcast_id = obs_client.get_cached_broadcast_id()
                                else:
                                    # OAuth is ready and stream is selected - fetch stream info
                                    logger.info(
                                        "Stream selected and OAuth ready - fetching stream info from YouTube API"
                                    )
                                    try:
                                        (
                                            stream_title,
                                            stream_description,
                                        ) = await obs_client.refresh_stream_info(
                                            "oauth_ready", force=True
                                        )
                                        last_broadcast_id = obs_client.get_cached_broadcast_id()
                                        if stream_title:
                                            logger.info(f"Stream title detected: {stream_title}")
                                            last_stream_title = stream_title
                                            await event_log.add_event(
                                                "stream_info_loaded",
                                                "Stream info loaded from YouTube API",
                                                {"stream_title": stream_title},
                                            )
                                        else:
                                            logger.debug(
                                                "Stream selected and OAuth ready, but stream title is None after API call"
                                            )
                                    except Exception as e:
                                        logger.warning(
                                            f"Failed to get stream info when OAuth ready: {e}",
                                            exc_info=True,
                                        )
                            else:
                                logger.debug(
                                    f"Stream selected but OAuth not ready (manager: {obs_client._oauth_manager is not None}, "
                                    f"authenticated: {obs_client._oauth_manager.is_authenticated() if obs_client._oauth_manager else False})"
                                )
                except Exception as e:
                    logger.debug(f"Failed to check stream selection: {e}")

            # Check if scene switch is needed
            if new_state.target_scene != new_state.current_scene:
                # Check if we should actually switch
                should_switch = True
                if not new_state.autoswitch and new_state.override_scene is None:
                    should_switch = False

                # Check if required OBS profile is active (if configured)
                if should_switch and config.required_profile:
                    current_profile = await obs_client.get_current_profile(use_cache=True)
                    if current_profile != config.required_profile:
                        should_switch = False
                        logger.debug(
                            f"Skipping scene switch: OBS profile mismatch "
                            f"(current: {current_profile}, required: {config.required_profile})"
                        )

                if should_switch and obs_client.is_connected():
                    switch_start = now_ms()
                    success = await obs_client.set_scene(new_state.target_scene)
                    if success:
                        latency = now_ms() - switch_start
                        log_scene_switch(
                            logger,
                            new_state.target_scene,
                            new_state.reason,
                            latency_ms=latency,
                        )
                        # Track metrics
                        metrics = get_metrics()
                        metrics.record_scene_switch(latency)

                        await event_log.add_event(
                            "scene_switch",
                            f"Scene switched to: {new_state.target_scene}",
                            {
                                "scene": new_state.target_scene,
                                "reason": new_state.reason,
                                "latency_ms": latency,
                            },
                        )
                        # Update state with new current scene
                        new_state = SwitchState(
                            connected_iracing=new_state.connected_iracing,
                            connected_obs=new_state.connected_obs,
                            autoswitch=new_state.autoswitch,
                            override_scene=new_state.override_scene,
                            override_until=new_state.override_until,
                            mode=new_state.mode,
                            target_scene=new_state.target_scene,
                            current_scene=new_state.target_scene,  # Updated after switch
                            last_switch_ts=new_state.last_switch_ts,
                            reason=new_state.reason,
                            session_type=new_state.session_type,
                            session_name=new_state.session_name,
                            session_num=new_state.session_num,
                        )
                        set_current_state(new_state)
                    else:
                        # Track failed scene switch
                        metrics = get_metrics()
                        metrics.record_error("scene_switch_failed")

            loading_clock_action = decide_process_loading_clock(
                tracking=loading_tracker.is_loading(),
                process_running=iracing_process_running,
                mode=new_state.mode,
                current_scene=new_state.current_scene,
                target_scene=new_state.target_scene,
            )
            if loading_clock_action == "record":
                duration = loading_tracker.end_loading()
                loading_start_ts = None
                auto_start_scheduled_ts = None
                auto_start_triggered = False
                if duration is not None:
                    logger.info(f"Loading screen ended (in-sim scene), duration: {duration:.2f}s")
                    await event_log.add_event(
                        "loading_ended",
                        f"iRacing loading screen ended, duration: {duration:.2f}s",
                        {
                            "duration_seconds": duration,
                            "new_mode": new_state.mode.value,
                            "scene": new_state.current_scene,
                        },
                    )
            elif loading_clock_action == "cancel":
                loading_tracker.cancel_loading()
                loading_start_ts = None
                auto_start_scheduled_ts = None
                auto_start_triggered = False

            current_state = new_state

            # Sleep until next poll
            await asyncio.sleep(poll_interval)

        except asyncio.CancelledError:
            logger.info("Main loop cancelled")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}", exc_info=True)
            # Continue loop even on error
            await asyncio.sleep(poll_interval)


async def run_service(
    config: AppConfig,
    config_path: str,
    *,
    overlay_input: str = "live",
    replay_path: str | None = None,
) -> None:
    """Run the service with all components.

    ``overlay_input`` is the pipeline source (live/mock/replay), not HUD
    ``overlay_mode`` (PRACTICE/QUALIFYING/RACE).
    """
    # Setup logging (always to console, optionally to file)
    setup_logging(
        level=config.log_level,
        log_file=config.log_file,
        max_bytes=config.log_max_bytes,
        backup_count=config.log_backup_count,
        use_colors=config.log_colors,
    )

    # Fail fast if another instance already owns the HTTP listen address
    # (before OBS / iRacing / AppRunner heavy init).
    try:
        ensure_single_instance(config.http_host, config.http_port)
    except InstanceAlreadyRunningError as e:
        logger.error("%s", e)
        print(str(e), file=sys.stderr)
        raise

    # Select validated definitions once, before constructing any narrative consumers.
    from irswitch.contracts.runtime_catalog import initialize_runtime_catalog

    definition_status = await asyncio.to_thread(
        initialize_runtime_catalog, Path(config_path).resolve().with_name("studio-definitions.json")
    )
    if definition_status["startupError"]:
        logger.warning("Studio definitions: %s", definition_status["startupError"])

    # Set global notifications flag
    set_notifications_enabled(config.notifications_enabled)
    logger.info(f"Notifications enabled: {config.notifications_enabled}")

    # Initialize i18n with configured language
    set_language(config.language)
    logger.info(f"Language set to: {config.language}")

    logger.info("Starting iRacing OBS switcher service")

    # Start hotkey listener if configured
    hotkey_started = False
    if config.restart_hotkey:
        hotkey_started = start_listener(config.restart_hotkey)
        if hotkey_started:
            logger.info(f"Hotkey listener started for RESTART: {config.restart_hotkey}")
        else:
            logger.warning(f"Failed to start hotkey listener for: {config.restart_hotkey}")

    # Initialize components
    reader = IRacingReader(
        poll_hz=config.poll_hz,
        quit_stall_seconds=config.quit_stall_seconds,
    )
    reader.startup()

    obs_client = ObsClient(ws_url=config.obs_ws_url, password=config.obs_password)

    policy = Policy(scenes=config.scenes, safe_scene=config.safe_scene)
    state_machine = StateMachine(
        policy=policy,
        debounce_ms=config.debounce_ms,
        cooldown_ms=config.cooldown_ms,
        override_seconds=config.override_seconds,
        autoswitch_default=config.autoswitch_default,
    )
    set_state_machine(state_machine)
    set_obs_client(obs_client)
    set_reader(reader)

    # Initialize OAuth manager
    # Try config file first, then fall back to environment variables
    oauth_manager = create_oauth_manager(
        client_id=config.oauth_client_id,
        client_secret=config.oauth_client_secret,
        redirect_uri=f"http://localhost:{config.http_port}/oauth/callback",
    )
    oauth_reauth_event = asyncio.Event()
    if oauth_manager:
        oauth_manager.bind_reauth_event(oauth_reauth_event)

    set_oauth_manager(oauth_manager)

    # Pass OAuth manager to OBS client for YouTube API access
    if oauth_manager:
        obs_client.set_oauth_manager(oauth_manager)

    # Initialize event log
    event_log = EventLog(max_size=config.dashboard_event_log_size)
    set_event_log(event_log)

    # Add application started event
    await event_log.add_event(
        "application_started", "Application started", {"config_path": config_path}
    )

    # Initialize metrics (will be used in main loop)
    metrics = get_metrics()
    # Set initial connection states
    metrics.set_iracing_connected(reader.is_connected())
    metrics.set_obs_connected(False)  # Will be updated after OBS connection attempt

    # Initial state
    logger.info(
        f"Initializing with safe_scene: {config.safe_scene}, scenes mapping: {dict(config.scenes)}"
    )
    initial_state = SwitchState(
        connected_iracing=reader.is_connected(),
        connected_obs=False,
        autoswitch=config.autoswitch_default,
        override_scene=None,
        override_until=None,
        mode=DrivingMode.CONNECTING,
        target_scene=config.safe_scene,
        current_scene=config.safe_scene,
        last_switch_ts=None,
        reason="initial",
        session_type=None,
        session_name=None,
        session_num=None,
        stream_extended_info=None,
    )

    # Try to connect to OBS (non-blocking - don't wait too long on startup)
    # Use fewer retries and shorter timeout on startup so API server can start quickly
    try:
        await obs_client.connect(max_retries=1, initial_backoff=0.5)
        if obs_client.is_connected():
            # Log and event for successful OBS connection at startup
            log_connection_restored(logger, "OBS")
            await event_log.add_event("connection_restored", "OBS connection detected at startup")

            # If OAuth is already authenticated, check if stream is selected and refresh stream info
            if oauth_manager and oauth_manager.is_authenticated():
                logger.info(
                    "OAuth authenticated - checking stream selection and refreshing stream info"
                )
                try:
                    # Check if stream is selected
                    is_selected, is_ready_selected = await obs_client.is_stream_selected()
                    if is_selected and is_ready_selected:
                        logger.info(
                            "Stream selected and OAuth ready - refreshing stream info from YouTube API"
                        )
                        stream_title, stream_description = await obs_client.get_stream_info(
                            force_refresh=True
                        )
                        if stream_title:
                            logger.info(
                                f"Stream info refreshed from YouTube API after OBS connection: {stream_title}"
                            )
                        else:
                            logger.warning(
                                "Stream selected and OAuth ready, but stream title is None after refresh"
                            )
                    else:
                        logger.debug(
                            "Stream not selected yet - will refresh when stream is selected"
                        )
                except Exception as e:
                    logger.warning(
                        f"Failed to check stream selection or refresh stream info: {e}",
                        exc_info=True,
                    )

            # Validate scene mappings after connection
            available_scenes = await obs_client.get_scene_list()
            if available_scenes:
                # Check all configured scenes exist
                missing_scenes = []
                all_configured_scenes = set(config.scenes.values()) | {config.safe_scene}

                for scene_name in all_configured_scenes:
                    if scene_name not in available_scenes:
                        missing_scenes.append(scene_name)

                if missing_scenes:
                    available_list = ", ".join(sorted(available_scenes))
                    missing_list = ", ".join(sorted(missing_scenes))
                    error_msg = (
                        f"Configuration error: The following scenes are not available in OBS: {missing_list}\n"
                        f"Available scenes in OBS: {available_list}\n"
                        f"Please update your config.ini file to use only available scene names."
                    )
                    logger.error(error_msg)
                else:
                    logger.info(
                        f"Scene validation passed. All {len(all_configured_scenes)} configured scenes exist in OBS."
                    )
                    logger.debug(f"Available OBS scenes: {', '.join(sorted(available_scenes))}")

            # Get current scene from OBS and switch to safe_scene if needed
            obs_current_scene = await obs_client.get_current_scene()
            if obs_current_scene is None:
                obs_current_scene = config.safe_scene
            if obs_current_scene != config.safe_scene:
                # Switch to safe_scene on startup
                logger.info(
                    f"Switching to safe scene on startup: {config.safe_scene} (current: {obs_current_scene})"
                )
                success = await obs_client.set_scene(config.safe_scene)
                if success:
                    obs_current_scene = config.safe_scene
                    logger.info(f"Switched to safe scene on startup: {config.safe_scene}")
                else:
                    logger.warning(
                        f"Failed to switch to safe scene on startup: {config.safe_scene}"
                    )

            initial_state = SwitchState(
                connected_iracing=initial_state.connected_iracing,
                connected_obs=True,
                autoswitch=initial_state.autoswitch,
                override_scene=initial_state.override_scene,
                override_until=initial_state.override_until,
                mode=initial_state.mode,
                target_scene=initial_state.target_scene,
                current_scene=obs_current_scene,  # Use actual OBS scene (should be safe_scene now)
                last_switch_ts=(
                    now_ms()
                    if obs_current_scene == config.safe_scene
                    else initial_state.last_switch_ts
                ),
                reason=initial_state.reason,
                session_type=initial_state.session_type,
                session_name=initial_state.session_name,
                session_num=initial_state.session_num,
                stream_extended_info=initial_state.stream_extended_info,
            )
            # Update metrics for OBS connection
            metrics.set_obs_connected(True)
        else:
            # Connection failed after retries (OBS never connected)
            # This shouldn't happen if connect() raises exception, but handle it anyway
            logger.warning(
                "Failed to connect to OBS on startup after retries. Will retry in main loop."
            )
    except Exception as e:
        logger.warning(f"Failed to connect to OBS on startup: {e}. Will retry in main loop.")

    # Set initial state BEFORE starting API server (so dashboards have state available)
    set_current_state(initial_state)
    logger.info(
        f"Initial state set: mode={initial_state.mode.value}, scene={initial_state.current_scene}, connected_obs={initial_state.connected_obs}, connected_iracing={initial_state.connected_iracing}"
    )

    # Create and start API server
    logger.info("Creating API server...")
    try:
        app = create_app()
        app[APP_CONFIG] = config  # Store config in app for dashboard access
        app[APP_CONFIG_PATH] = config_path  # type: ignore[misc]  # Store config path for hot reload
        if config.commentary_v2 is not None:
            app[APP_COMMENTARY_CONFIG] = CommentaryConfigCoordinator.bootstrap(config.commentary_v2)

        # Also set config in API module's container for backward compatibility
        set_app_config(config)

        logger.info("API application created successfully")
    except Exception as e:
        logger.error(f"Failed to create API application: {e}", exc_info=True)
        raise

    logger.info("Setting up AppRunner...")
    try:
        runner = web.AppRunner(app)
        await runner.setup()
        logger.info("AppRunner setup complete")
    except Exception as e:
        logger.error(f"Failed to setup AppRunner: {e}", exc_info=True)
        raise

    logger.info(f"Starting TCP site on {config.http_host}:{config.http_port}...")
    try:
        site = web.TCPSite(runner, config.http_host, config.http_port)
        await site.start()
        logger.info(
            f"API server started successfully on http://{config.http_host}:{config.http_port}"
        )
    except OSError as e:
        error_str = str(e).lower()
        if (
            "address already in use" in error_str
            or "10048" in error_str
            or "address in use" in error_str
        ):
            logger.error(
                f"Port {config.http_port} is already in use. Please stop the other application or change the port in config.ini"
            )
        else:
            logger.error(f"Failed to start API server (OSError): {e}", exc_info=True)
        raise
    except Exception as e:
        logger.error(f"Failed to start API server: {e}", exc_info=True)
        raise

    # --- Automatic OAuth Flow (uses same manager as OBS/YouTube) ---
    await handle_oauth_flow(config, oauth_manager)
    # --------------------------

    oauth_reauth_task: asyncio.Task[None] | None = None
    if oauth_manager is not None:
        oauth_reauth_task = asyncio.create_task(
            oauth_reauth_watchdog(config, oauth_manager, oauth_reauth_event)
        )
        logger.info("OAuth reauth watchdog started")

    overlay_task: asyncio.Task[None] | None = None
    try:
        from irswitch.overlay.http import get_overlay_bus, set_overlay_bus, set_overlay_runtime
        from irswitch.race.runtime import OverlayMode, RaceRuntime

        bus = get_overlay_bus()
        set_overlay_bus(bus)
        resolved_mode: OverlayMode = "live"
        if overlay_input == "mock":
            resolved_mode = "mock"
        elif overlay_input == "replay":
            resolved_mode = "replay"
        overlay_runtime = RaceRuntime(
            get_app_config,
            reader,
            bus,
            mode=resolved_mode,
            replay_path=replay_path,
            commentary_config_projection=lambda: (
                app[APP_COMMENTARY_CONFIG].narrative_projection()
                if APP_COMMENTARY_CONFIG in app
                else {"valid": False, "ledger": None}
            ),
        )
        set_overlay_runtime(overlay_runtime)
        overlay_task = asyncio.create_task(overlay_runtime.run(), name="overlay_runtime")
        logger.info("Overlay pipeline started (input=%s)", overlay_input)
    except Exception:
        logger.warning("Overlay pipeline failed to start", exc_info=True)

    # Start background task to continue trying to connect to OBS if not connected yet
    async def background_obs_connect():
        """Background task to keep trying to connect to OBS."""
        # Wait a bit before first attempt (to let API server start)
        await asyncio.sleep(2.0)

        while True:
            try:
                if not obs_client.is_connected():
                    try:
                        await obs_client.connect(max_retries=1, initial_backoff=5.0)
                        if obs_client.is_connected():
                            log_connection_restored(logger, "OBS")
                            event_log_instance = get_event_log()
                            await event_log_instance.add_event(
                                "connection_restored",
                                "OBS connection restored via background task",
                            )
                            metrics.set_obs_connected(True)
                            # Update state to reflect OBS connection
                            current = get_current_state()
                            if current:
                                new_state = SwitchState(
                                    connected_iracing=current.connected_iracing,
                                    connected_obs=True,
                                    autoswitch=current.autoswitch,
                                    override_scene=current.override_scene,
                                    override_until=current.override_until,
                                    mode=current.mode,
                                    target_scene=current.target_scene,
                                    current_scene=current.current_scene,
                                    last_switch_ts=current.last_switch_ts,
                                    reason=current.reason,
                                    session_type=current.session_type,
                                    session_name=current.session_name,
                                    session_num=current.session_num,
                                    stream_extended_info=current.stream_extended_info,
                                )
                                set_current_state(new_state)
                    except Exception as e:
                        logger.debug(f"Background OBS connection attempt failed: {e}")
                    await asyncio.sleep(5.0)  # Backoff between reconnect attempts
                else:
                    # Connected: short poll so disconnect is noticed without dual main-loop reconnect
                    await asyncio.sleep(5.0)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in background OBS connection task: {e}", exc_info=True)
                await asyncio.sleep(10.0)

    obs_connect_task = asyncio.create_task(background_obs_connect())
    logger.info("Background OBS connection task started")

    # Setup signal handlers for graceful shutdown
    shutdown_event = asyncio.Event()

    # Make shutdown event available to API

    set_shutdown_event(shutdown_event)

    def signal_handler() -> None:
        logger.info("Shutdown signal received")
        shutdown_event.set()

    # Signal handlers only work on Unix, on Windows use try/except
    try:
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, signal_handler)
    except NotImplementedError:
        # Windows doesn't support add_signal_handler
        # Will handle KeyboardInterrupt in main() instead
        pass

    # Run main loop
    main_task = asyncio.create_task(
        main_loop(config, reader, obs_client, state_machine, initial_state)
    )

    try:
        # Wait for shutdown signal
        await shutdown_event.wait()
    finally:
        # Cancel background tasks
        obs_connect_task.cancel()
        try:
            await obs_connect_task
        except asyncio.CancelledError:
            pass

        if oauth_reauth_task is not None:
            oauth_reauth_task.cancel()
            try:
                await oauth_reauth_task
            except asyncio.CancelledError:
                pass

        if overlay_task is not None:
            overlay_task.cancel()
            try:
                await overlay_task
            except asyncio.CancelledError:
                pass

        # Cancel main loop
        main_task.cancel()
        try:
            await main_task
        except asyncio.CancelledError:
            pass

        # Restore ducked OBS volume before dropping the websocket.
        restore_shared_ducker()
        stop_listener()  # Stop hotkey listener
        await obs_client.disconnect()
        await runner.cleanup()
        logger.info("Service stopped")


def main() -> int:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args()

    try:
        config = AppConfig.from_file(args.config)
    except Exception as e:
        print(f"Error loading config: {e}", file=sys.stderr)
        return 1

    overlay_input = "live"
    if args.mock:
        overlay_input = "mock"
    elif args.replay:
        overlay_input = "replay"

    try:
        asyncio.run(
            run_service(
                config,
                args.config,
                overlay_input=overlay_input,
                replay_path=args.replay,
            )
        )
        return 0
    except InstanceAlreadyRunningError:
        # Already logged + printed in run_service.
        return 2
    except KeyboardInterrupt:
        return 0
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
