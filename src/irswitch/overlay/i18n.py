"""Overlay copy catalogs.

Event payloads carry copy *tokens* (``"battle.hunting"``); the renderer resolves
them against the language chosen by ``overlay.language``. English is the base
catalog: every other locale may be partial and falls back to it.

Distinct from :mod:`irswitch.i18n`, which localises the operator dashboards.
Catalogs are plain dicts so they ship inside the wheel without package-data.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

DEFAULT_LANGUAGE = "en"

EN: Mapping[str, str] = MappingProxyType(
    {
        "battle.hunting": "HUNTING",
        "battle.hunted": "UNDER ATTACK",
        "battle.closing_in": "CLOSING IN",
        "battle.approach": "APPROACH",
        "battle.attack_range": "ATTACK RANGE",
        "battle.side_by_side": "SIDE BY SIDE",
        "battle.battle_for_position": "BATTLE FOR POSITION",
        "battle.won": "BATTLE WON",
        "lap.complete": "LAP COMPLETE",
        "lap.personal_best": "PERSONAL BEST",
        "position.gained": "POSITION GAINED",
        "position.lost": "POSITION LOST",
        "position.overtake": "OVERTAKE",
        "position.rival_threat": "RIVAL THREAT",
        "position.leader_change": "NEW LEADER",
        "session.final_lap": "FINAL LAP",
        "session.finish": "FINISH",
        "incident": "INCIDENT",
        "exception.incident": "INCIDENT",
        "exception.invalid_lap": "INVALID LAP",
        "exception.link_drop": "LINK DROP",
        "pit.entry": "PIT ENTRY",
        "pit.lane": "PIT LANE",
        "pit.stopped": "PIT STOP",
        "pit.released": "PIT RELEASE",
        "pit.exit": "PIT EXIT",
        "pit.outcome": "PIT OUTCOME",
        "bio.hr_high": "HEART RATE HIGH",
        "bio.hr_pressure": "HR PRESSURE",
        "ble.lost": "HR SENSOR LOST",
        "timing.gain_found": "GAIN FOUND",
        "timing.sector_best": "SECTOR BEST",
        "timing.sector_split": "SECTOR",
        "broadcast.lap": "LAP",
        "broadcast.race": "RACE",
        "broadcast.practice": "PRACTICE",
        "broadcast.qualifying": "QUALIFYING",
        "broadcast.warmup": "WARMUP",
        "broadcast.generic": "SESSION",
        "broadcast.replay": "REPLAY",
        "broadcast.battle": "BATTLE FOR",
        "broadcast.closest_rear": "CLOSER BEHIND",
        "broadcast.closest_front": "CLOSER AHEAD",
        "broadcast.closing": "GAP SHRINKING",
        "broadcast.opening": "GAP GROWING",
        "broadcast.reversed": "ROLES REVERSED",
        "broadcast.earlier_best": "BEST SEEN",
        "broadcast.limits": "OFF TRACK",
        "broadcast.impact": "POSSIBLE CONTACT",
        "broadcast.alongside": "ALONGSIDE",
        "broadcast.finish": "PROVISIONAL",
        "broadcast.results": "RESULTS",
        "broadcast.caution": "YELLOW FLAG",
        "broadcast.projected": "PROJECTED LAP",
        "broadcast.target": "SESSION TARGET",
        "broadcast.target_beat": "TARGET BEATEN",
        "broadcast.best": "BEST LAP",
        "broadcast.pit_time": "PIT TIME",
        "broadcast.standby": "ON TRACK",
        "broadcast.driver": "DRIVER",
    }
)

CS: Mapping[str, str] = MappingProxyType(
    {
        "battle.hunting": "STÍHÁM",
        "battle.hunted": "POD TLAKEM",
        "battle.closing_in": "DOTAHUJI",
        "battle.approach": "BLÍŽÍM SE",
        "battle.attack_range": "ÚTOČNÁ ZÓNA",
        "battle.side_by_side": "KOLA V KOLĚ",
        "battle.battle_for_position": "SOUBOJ O POZICI",
        "battle.won": "SOUBOJ VYHRÁN",
        "lap.complete": "KOLO DOKONČENO",
        "lap.personal_best": "OSOBNÍ REKORD",
        "position.gained": "ZISK POZICE",
        "position.lost": "ZTRÁTA POZICE",
        "position.overtake": "PŘEDJETÍ",
        "position.rival_threat": "HROZBA ZE ZADU",
        "position.leader_change": "NOVÝ LÍDR",
        "session.final_lap": "POSLEDNÍ KOLO",
        "session.finish": "CÍL",
        "incident": "INCIDENT",
        "exception.incident": "INCIDENT",
        "exception.invalid_lap": "NEPLATNÉ KOLO",
        "exception.link_drop": "VÝPADEK SPOJENÍ",
        "pit.entry": "VJEZD DO BOXŮ",
        "pit.lane": "PO BOXOVÉ DRÁZE",
        "pit.stopped": "ZASTÁVKA V BOXU",
        "pit.released": "UVOLNĚN Z BOXU",
        "pit.exit": "VÝJEZD Z BOXŮ",
        "pit.outcome": "VÝSLEDEK BOXU",
        "bio.hr_high": "VYSOKÝ TEP",
        "bio.hr_pressure": "ZÁTĚŽ TEPU",
        "ble.lost": "ZTRÁTA SENZORU TEPU",
        "timing.gain_found": "ZISK",
        "timing.sector_best": "NEJLEPŠÍ SEKTOR",
        "timing.sector_split": "SEKTOR",
        "broadcast.lap": "KOLO",
        "broadcast.race": "ZÁVOD",
        "broadcast.practice": "TRÉNINK",
        "broadcast.qualifying": "KVALIFIKACE",
        "broadcast.warmup": "ZAHŘÍVACÍ TRÉNINK",
        "broadcast.generic": "JÍZDA",
        "broadcast.replay": "ZÁZNAM",
        "broadcast.battle": "SOUBOJ O",
        "broadcast.closest_rear": "BLÍŽ JE SOUPEŘ VZADU",
        "broadcast.closest_front": "BLÍŽ JE SOUPEŘ VPŘEDU",
        "broadcast.closing": "ODSTUP SE ZMENŠUJE",
        "broadcast.opening": "ODSTUP ROSTE",
        "broadcast.reversed": "VÝMĚNA ROLÍ",
        "broadcast.earlier_best": "NEJLÉPE",
        "broadcast.limits": "MIMO TRAŤ",
        "broadcast.impact": "MOŽNÝ KONTAKT",
        "broadcast.alongside": "VEDLE SEBE",
        "broadcast.finish": "PŘEDBĚŽNĚ",
        "broadcast.results": "VÝSLEDKY",
        "broadcast.caution": "ŽLUTÁ VLAJKA",
        "broadcast.projected": "ODHAD KOLA",
        "broadcast.target": "CÍLOVÝ ČAS",
        "broadcast.target_beat": "CÍL PŘEKONÁN",
        "broadcast.best": "NEJLEPŠÍ KOLO",
        "broadcast.pit_time": "ČAS V BOXECH",
        "broadcast.standby": "NA TRATI",
        "broadcast.driver": "JEZDEC",
    }
)

CATALOGS: Mapping[str, Mapping[str, str]] = MappingProxyType({"en": EN, "cs": CS})

SUPPORTED_LANGUAGES: tuple[str, ...] = tuple(CATALOGS)


def normalize_language(language: str | None) -> str:
    """Return a supported language code, falling back to English."""
    code = (language or "").strip().lower()
    return code if code in CATALOGS else DEFAULT_LANGUAGE


def catalog_for(language: str | None) -> Mapping[str, str]:
    """Return the catalog for ``language`` (English for unknown codes)."""
    return CATALOGS[normalize_language(language)]


def resolve_copy(token: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Resolve a copy token: requested locale, then English.

    Unknown tokens return ``""`` so HUD sample titles can apply. Returning the
    raw key leaked ``exception.*`` / ``position.rival_threat`` on the overlay.
    """
    return catalog_for(language).get(token) or EN.get(token) or ""


def copy_catalog_for_renderer(language: str | None = None) -> dict[str, str]:
    """Return EN base merged with locale overrides for client-side lookup."""
    code = normalize_language(language)
    merged = dict(EN)
    if code != DEFAULT_LANGUAGE:
        merged.update(catalog_for(code))
    return merged
