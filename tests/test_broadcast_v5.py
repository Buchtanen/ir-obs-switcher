"""Live Broadcast V5 contract and WebSocket projection, including the V4 rollback."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from aiohttp.test_utils import make_mocked_request
from test_overlay_config import _minimal_ini

from irswitch.config import AppConfig
from irswitch.overlay.config_io import apply_overlay_values
from irswitch.overlay.http import handle_overlay_page, presentation_payload, web_root
from irswitch.overlay.hydrate import race_from_dict
from irswitch.overlay.models import BioState, RaceState
from irswitch.overlay.schema import overlay_values
from irswitch.race.pipeline import build_context_payload
from irswitch.server import api


@pytest.mark.asyncio
async def test_live_v5_is_opt_in_and_does_not_replace_the_gallery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _minimal_ini(tmp_path)
    cfg = AppConfig.from_file(config)
    monkeypatch.setattr(api, "get_app_config", lambda: cfg)

    async def page(query: str = "") -> str:
        response = await handle_overlay_page(make_mocked_request("GET", "/overlay" + query))
        return response._path.name

    assert await page() == "index.html"
    assert await page("?renderer=v5") == "broadcast-v5.html"
    assert presentation_payload()["v5"]["sysinfo"] == "off"
    apply_overlay_values(
        config,
        {
            "overlay.v5_renderer": True,
            "overlay.v5_sysinfo": "compact",
            "overlay.v4_renderer": True,
            "overlay.language": "cs",
        },
    )
    cfg = AppConfig.from_file(config)
    assert overlay_values(cfg.overlay)["overlay.v5_renderer"] is True
    assert await page() == "broadcast-v5.html"
    assert await page("?view=sysinfo") == "broadcast-v5.html"
    assert await page("?renderer=v4") == "index.html"
    assert await page("?demo=1") == "index.html"
    assert await page("?layout=golden") == "index.html"
    block = presentation_payload()["v5"]
    assert block["renderer"] is True and block["sysinfo"] == "compact"
    assert block["copyCatalog"]["broadcast.lap"] == "KOLO"
    with pytest.raises(ValueError):
        apply_overlay_values(config, {"overlay.v5_sysinfo": "invalid"})


def test_hud_projection_uses_only_player_labels_and_active_session() -> None:
    def hydrate(data: dict[str, object]) -> RaceState:
        ctx = build_context_payload(
            version=2,
            session_id="a",
            captured_monotonic_ms=1000,
            race=RaceState(connected=True, player_car_idx=4, session_num=1),
            bio=BioState(),
            story=None,
            telemetry_data=data,
            language="en",
            commentary_enabled=False,
            config_generation=1,
            driver_profiles=None,
        )
        return race_from_dict(ctx["race"])

    data = {
        "SessionInfo": {
            "Sessions": [
                {"SessionNum": 0, "SessionLaps": "888"},
                {"SessionNum": 1, "SessionLaps": "20"},
            ]
        },
        "WeekendInfo": {"TrackDisplayName": "Summit Point"},
        "DriverInfo": {
            "Drivers": [
                {"CarIdx": 1, "CarNumber": "32"},
                {
                    "CarIdx": 4,
                    "CarNumber": "064",
                    "CarClassShortName": "GT4",
                    "UserName": "Alex Morgan",
                    "UserID": 91888811,
                },
            ]
        },
    }
    race = hydrate(data)
    assert race.class_name == "GT4" and race.track_name == "Summit Point"
    assert race.car_number == "064" and race.player_name == "Morgan"
    assert race.total_laps == 20
    assert "91888811" not in str(race.to_dict())
    empty = hydrate(
        {
            "SessionInfo": {"Sessions": [{}, {"SessionLaps": "32767"}]},
            "DriverInfo": {"Drivers": [None, {"CarIdx": 64, "CarNumber": "75"}]},
        }
    )
    assert not any(
        (empty.class_name, empty.car_number, empty.track_name, empty.player_name, empty.total_laps)
    )


def test_broadcast_assets_and_live_decisions() -> None:
    root = web_root() / "overlay"
    html = (root / "broadcast-v5.html").read_text(encoding="utf-8")
    assert "display-v4" not in html and "sysinfo-widget" not in html
    assert (root / "fonts" / "BarlowCondensed-Bold.ttf").read_bytes()[:4] == b"\x00\x01\x00\x00"
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is optional for the browser logic test")
    version = subprocess.check_output([node, "--version"], text=True, timeout=5)
    major, minor = (int(part) for part in version.strip().lstrip("v").split(".")[:2])
    if (major, minor) < (20, 10):
        pytest.skip("ES module test requires Node 20.10 or later")
    flags = ["--experimental-default-type=module"] if (major, minor) < (22, 7) else []
    subprocess.run(
        [node, *flags, str(Path(__file__).with_name("broadcast-v5.mjs"))], check=True, timeout=15
    )
