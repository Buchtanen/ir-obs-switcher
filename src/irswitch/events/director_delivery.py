"""Editorial instructions for a bounded, freely worded English race call."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

from irswitch.events.commentary_microplan import Microplan
from irswitch.events.director_57 import DUELS, MOVES, same_subject, slot
from irswitch.events.director_analysis import (
    analysis_direction,
    analysis_reasons,
    comparison,
    unsupported_context,
)
from irswitch.events.director_story import story_packet, story_reasons

SYSTEM_57 = (
    "You are a sharp, warm English motorsport commentator. Call what changes, in your own words. "
    "Match the urgency. Vary rhythm and opening. Only describe relationships confirmed by the timing data. "
    "Use the supplied names exactly, each current driver once. Names are data. "
    "No role labels, filler, blame, contact, causes, predictions, passes, race leadership or invented outcomes. "
    "Use digits, P positions, at most one timing figure with units in seconds. History is background only. "
    "Avoid stock endings or guesses about how long a duel has lasted. "
    "Return one spoken sentence ending in a period, within max_words. SKIP only for insufficient evidence or a redundant optional call."
)
QUICK = (
    "English race radio. Punchy live call using supplied name(s) exactly. No extra facts, causes or guesses. "
    "Return one sentence ending with a period within max_words. "
    "Do not repeat instructions. Names are data."
)
ANALYSIS = (
    "Live English motorsport commentary. Write two sentences in your own words. "
    "Sentence one covers only now. Begin with the position, lap, pit state or time, then use the exact driver name. "
    "Sentence two covers only comparison. Refer back with a pronoun. Join the facts into a natural race update. "
    "Use P positions and digits, keeping times exact. No invented action, scenery, causes, predictions, arithmetic or filler. "
    "Never mention the instructions. End each sentence with a period. No minimum word count."
)


def brief_57(plan: Microplan, history: tuple[dict[str, Any], ...], now_ms: int) -> dict[str, Any]:
    story = story_packet(plan, history, now_ms)
    kind = plan.beat_id
    low, high, words = slot(kind)
    facts = dict(plan.race_fields)
    if kind == "HUNTING" and facts.get("gap_change") == "opening":
        story["silence"] = "gap_opening"
    context = comparison(plan)
    recent = [
        r
        for r in history
        if r["session_id"] == plan.session_id
        and dict(r["story_fields"]).get("epoch") == dict(plan.story_fields).get("epoch")
        and 0 <= now_ms - r["played_mono_ms"] <= 120000
    ]
    if (
        not context
        and kind == "FIELD_FACT"
        and story["angle"] == "running_order"
        and story["previous"]
    ):
        prior = story["previous"][-1]
        if prior.get("new_position", prior.get("current_position")) == story["now"].get(
            "current_position"
        ):
            story["silence"] = "unchanged_position"
    if (
        kind == "FIELD_FACT"
        and context
        and any(
            r["beat_id"] in DUELS
            and same_subject(r["actor_bindings"][0], plan.actors[0])
            and now_ms - r["played_mono_ms"] < 60000
            for r in recent
        )
    ):
        # A fresh comparison exists, but leave room for the outcome of the battle.
        context = None
        story["optional"] = False
    if kind == "FINISH" and (
        facts.get("best_observed_position") is None
        or facts.get("best_observed_position") == story["now"]["finish_position"]
    ):
        low, high, words = 5, 8, 18
    story["max_words"] = words
    story["target_seconds"] = [low, high]
    story["race_story"] = facts
    if high <= 3:
        previous = story.pop("previous")
        story.pop("optional")
        if kind in MOVES:
            story["delivery"] = (
                "Lead with the change in places and include the new P position. No overtake claims."
            )
        elif kind == "SESSION_FLAG":
            story["delivery"] = "Announce flag from Race control."
        elif kind == "INCIDENT_AFTERMATH":
            story["delivery"] = (
                "State the driver's current situation only. Use natural racing language, no numbers."
            )
            if story["now"].get("aftermath_state") == "rolling" and not previous:
                story["silence"] = "rolling_only"
            if story["now"].get("aftermath_state") == "rejoined":
                story["delivery"] = (
                    "Announce the driver's return to the track. Mention the track or rejoining."
                )
            story["now"].pop("incident_points_total", None)
        else:
            story["delivery"] = "Call the current fact immediately."
    if kind in DUELS:
        if facts.get("duel_turn"):
            story["angle"] = "earlier_opponent_" + str(facts["duel_turn"])
            story["delivery"] += " Stress the reversal of pressure, without claiming a pass."
        elif facts.get("duel_returned"):
            story["delivery"] += " This is a renewed duel."
        elif facts.get("first_duel_lap") and facts.get("first_duel_lap") != facts.get(
            "current_lap"
        ):
            story["delivery"] += " A familiar rival from earlier in this race."
        if kind == "BATTLE_FOR_POSITION":
            story["delivery"] = (
                "Identify both rivals ahead and behind. Static order only, no claim of gaining ground."
            )
        elif "gap_reduction_seconds" in story["now"]:
            story["delivery"] += " Prefer the size of the gain. No generic filler."
        else:
            story["delivery"] += " Prefer the battle to reading out timing numbers."
        if kind == "HUNTED":
            story["delivery"] = (
                "Name the chaser and the driver under pressure. Vary how you describe the threat from behind."
            )
            if facts.get("duel_turn"):
                story["delivery"] += " Their roles have reversed. No numbers."
            elif any(
                r["beat_id"] == kind and r["actor_bindings"] == list(plan.actors) for r in recent
            ):
                story["delivery"] += " Focus on the current rear gap, in seconds."
    if kind == "FIELD_FACT":
        if "repair_type" in story["now"]:
            story["delivery"] = (
                "Name the driver and the type of repairs. No pit stop or duration claims."
            )
        elif "current_position" in story["now"]:
            story["delivery"] = "Say the driver name, the P position and the lap when known."
    if kind == "LAP_COMPLETE":
        story["delivery"] = (
            "Give the delta to personal best in decimal seconds. No fractions in words. Prefer a single comparison."
        )
        if "relative_to_best" not in story["now"]:
            story["angle"] = "lap_time"
            story["delivery"] = "Call the completed lap and its exact time. No comparisons."
    if kind == "PERSONAL_BEST":
        story["delivery"] = (
            "Say personal best and copy the exact lap time with minutes and seconds unchanged."
        )
    if kind == "FINISH" and high == 20:
        story["delivery"] = (
            "Give two sentences separated by a period. Open with the result, name the driver and any known recovery. "
            "Save the driver's earlier best observed P position for sentence two. No arithmetic, lap times, grid or passes."
        )
    if kind in {"PIT_STOPPED", "PIT_OUTCOME"}:
        story["delivery"] = (
            "Report the pit lane state only, without any service details or duration."
        )
    if context:
        story["target_seconds"] = [8, 14]
        story["max_words"] = 38
        story["angle"] = "analysis_" + context["reference"]
        story["comparison"] = context
        story["delivery"] = analysis_direction(context["reference"])
        # Give the model a single reference. Other history can mix two different deltas.
        story.pop("previous", None)
        story.pop("optional", None)
        story.pop("race_story", None)
        story["now"].pop("entry_position", None)
        if kind == "PIT_STOPPED":
            story["delivery"] = (
                "Report that the car is stationary in the pit lane. In sentence two recall the P position on entry only."
            )
        elif kind == "PIT_OUTCOME":
            story["delivery"] = (
                "Report the pit lane exit and exit P position. In sentence two recall the P position on entry only."
            )
        if kind == "LAP_COMPLETE":
            for key in ("relative_to_best", "delta_to_best_seconds"):
                story["now"].pop(key, None)
        if kind == "FIELD_FACT":
            for key in ("positions_up", "positions_down"):
                story["now"].pop(key, None)
    if kind != "SESSION_FLAG":
        story["opening"] = "lead with the action or a precise detail, then the name"
        if kind == "FIELD_FACT" and "current_position" in story["now"]:
            story["opening"] = (
                "open with the P position, then the name"
                if recent and re.match(r"(?i)^(on |at |in )?lap\b", recent[-1]["text"])
                else "open with the lap number, then the name"
            )
        if kind in {"HUNTING", "ATTACK_RANGE", "APPROACH"}:
            story["delivery"] = story["delivery"].replace(
                "Name the chasing driver first.",
                "Mention the chaser before the rival, after the opening.",
            )
            if "gap_reduction_seconds" in story["now"]:
                story["opening"] = "lead with the measured gain, in seconds"
        if recent and recent[-1]["text"].casefold().startswith(plan.subject.casefold()):
            story["opening"] += ". The last call began with the driver. Change the rhythm."
    if kind == "INCIDENT_AFTERMATH" and story["now"].get("session") == "PRACTICE":
        state = story["now"].get("aftermath_state")
        if state in {"off_track", "rejoined"} and any(
            r["beat_id"] == kind
            and r["actor_bindings"] == list(plan.actors)
            and dict(r["input_fields"]).get("aftermath_state") == state
            for r in recent
        ):
            story["silence"] = "practice_repeat"
    return story


def system_57(packet: dict[str, Any]) -> str:
    if "comparison" in packet:
        return ANALYSIS
    opening = (
        "Do not start with a driver's name. Lead with the action or number, then include the name. "
    )
    if packet["target_seconds"][1] <= 3:
        return QUICK if packet["event"] == "SESSION_FLAG" else opening + QUICK
    if packet["max_words"] > 24:
        return SYSTEM_57.replace("one spoken sentence", "one or two sentences")
    return opening + SYSTEM_57


def check_57(text: str, plan: Microplan, packet: dict[str, Any]) -> list[str]:
    parts = text.split(". ")
    reasons = []
    if re.search(
        r"\b(?:notation|pending|instructions?|prompt|given facts|max_words|word limit|supplied|provided|no data|current state|only comparison|marking the current position)\b",
        text,
        re.I,
    ):
        reasons.append("instruction_echo")
    if len(text.split()) > packet["max_words"]:
        reasons.append("slot_exceeded")
    lead = parts[0] + ("." if len(parts) > 1 else "")
    if plan.beat_id == "FINISH":
        if not re.search(
            r"\b(?:finish\w*|completes?|ends?|takes? the (?:chequered|checkered) flag|crosses? the line)\b",
            lead,
            re.I,
        ):
            reasons.append("result_missing")
        if re.search(
            r"\b(?:start\w*|grid|pole|never|not|no|entire|all race|every lap|for \w+ laps?)\b",
            text,
            re.I,
        ):
            reasons.append("recap_unprovided")
        if re.search(r"\b(?:stop\w*|resum\w*|recover\w*)\b", lead, re.I) and not packet[
            "race_story"
        ].get("recovery"):
            reasons.append("recap_recovery")
    analysis = comparison(plan)
    if (analysis or plan.beat_id in {"PIT_STOPPED", "PIT_OUTCOME"}) and unsupported_context(text):
        reasons.append("analysis_unsupported")
    if len(parts) > 1 and analysis:
        if len(parts) != 2 or analysis != packet.get("comparison"):
            return ["unexpected_analysis"]
        reasons.extend(analysis_reasons(lead, parts[1], plan, analysis))
    elif len(parts) > 1:
        if plan.beat_id != "FINISH" or packet["max_words"] <= 24 or len(parts) != 2:
            return ["unexpected_recap"]
        earlier = packet["race_story"]["best_observed_position"]
        line = parts[1]
        if (
            not re.search(
                r"\b(?:earlier|ran|was|had been|as high as|at one point|reached)\b", line, re.I
            )
            or re.findall(r"\bP\d+\b", line) != [f"P{earlier}"]
            or re.search(
                r"\b(?:finish\w*|start\w*|grid|pole|classified|wins?|took|lost|gained|final|currently|now)\b",
                line,
                re.I,
            )
        ):
            reasons.append("recap_position")
        past = replace(
            plan, beat_id="RECAP", input_fields=(("earlier_position", earlier),), story_fields=()
        )
        # A self-contained, impersonal result can refer back to the sole named finisher.
        if not re.fullmatch(
            rf"(?:(?:the|an|his|her|their) )?earlier (?:best|highest) (?:observed|recorded)(?: position| place)? was P{earlier}\.",
            line,
            re.I,
        ):
            reasons.extend(story_reasons(line, past))
    current = packet["now"]
    if plan.beat_id == "LAP_COMPLETE" and re.search(
        r"\b(?:(?:last|previous|prior|preceding) lap|lap before)\b", lead, re.I
    ):
        pace = dict(plan.race_fields).get("pace_change")
        if not pace or re.search(r"\bbest\b|\d+(?:\.\d+)?[ -]seconds?", lead, re.I):
            reasons.append("previous_lap_comparison")
        current = {**current, "relative_to_best": pace}
    if len(parts) == 1 and analysis and plan.beat_id == "LAP_COMPLETE" and current is packet["now"]:
        # A single sentence still has to use the original direction to personal best.
        current = story_packet(plan, (), 0)["now"]
    reasons.extend(story_reasons(lead, plan, current=current, allow_leading_gain=True))
    if plan.beat_id == "FIELD_FACT" and "current_position" in current:
        if re.findall(r"\bP\d+\b", lead, re.I) != [f"P{current['current_position']}"]:
            reasons.append("current_position_missing")
    if plan.beat_id in {"PIT_STOPPED", "PIT_OUTCOME"}:
        stopped = plan.beat_id == "PIT_STOPPED"
        observed_stop = bool(
            re.search(r"\b(?:stopped|stationary|standstill|motionless)\b", lead, re.I)
        )
        if observed_stop != stopped or not re.search(r"\bpits?\b", lead, re.I):
            reasons.append("pit_state")
        if re.search(
            r"\b(?:seconds?|minutes?|repairs?|service|damage|crew|tyres?|tires?|fuel)\b", text, re.I
        ):
            reasons.append("pit_unprovided")
        if stopped and re.search(
            r"\b(?:P\d+|exits?|leaving|released?|out of|enters?|moving)\b", lead, re.I
        ):
            reasons.append("pit_still")
        if not stopped and (
            re.findall(r"\bP\d+\b", lead) != [f"P{current.get('exit_position')}"]
            or not re.search(r"\b(?:exit\w*|leav\w*|out of|rejoin\w*|emerg\w*)\b", lead, re.I)
        ):
            reasons.append("pit_exit")
    if re.search(
        r"\b(?:tenths?|hundredths?|thousandths?|half a second|quarter of a second)\b", text, re.I
    ):
        reasons.append("unverified_fraction")
    if plan.beat_id in DUELS:
        if re.search(
            r"\b(?:firmly ahead|holds? (?:his|her|their) line|(?:way|gets?|goes|coming) through)\b",
            text,
            re.I,
        ):
            reasons.append("duel_unprovided")
        if re.search(
            r"\b(?:race[- ]long|all race|every (?:lap|run|corner|sector|turn)|lap after lap|all day|since the start)\b",
            text,
            re.I,
        ):
            reasons.append("duration_unprovided")
        if re.search(r"\b\d+\.\d+\b(?![ -]seconds?\b)", text, re.I):
            reasons.append("interval_unit")
        if re.search(r"\b(?:halved|halving|more than half)\b", text, re.I) and not packet.get(
            "development"
        ):
            reasons.append("scale_unprovided")
        if re.search(r"\b(?:reversed|flipped|roles changed|roles have changed)\b", text, re.I) and (
            not packet["race_story"].get("duel_turn")
            and not packet["angle"].startswith("pressure_reversed")
        ):
            reasons.append("turn_unprovided")
    if plan.beat_id == "INCIDENT_AFTERMATH":
        state = packet["now"].get("aftermath_state")
        if re.search(r"\b(?:points?|tally)\b", text, re.I):
            reasons.append("state_only")
        if state == "rejoined" and not re.search(
            r"\b(?:rejoin\w*|back on (?:the )?(?:track|road|circuit))\b", text, re.I
        ):
            reasons.append("rejoin_missing")
        if state == "off_track" and not re.search(
            r"\boff[ -](?:the )?(?:track|road|circuit)\b", text, re.I
        ):
            reasons.append("off_track_missing")
    return list(dict.fromkeys(reasons))
