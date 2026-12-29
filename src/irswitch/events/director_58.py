"""Director 5.8. The on-board camera supplies the subject. Only rivals need names."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

from irswitch.events.commentary_microplan import PLAN_TTL_MS, Microplan, _name, _place, _positive
from irswitch.events.director_57 import DUELS, MOVES
from irswitch.events.director_analysis import allows_two, comparison
from irswitch.events.director_delivery import brief_57, check_57
from irswitch.events.envelope import EventEnvelope
from irswitch.events.stream import FrozenAcceptedEvent, FrozenAcceptedEventBatch, thaw_context

OPENINGS = {
    "STREAM_START": "broadcast",
    "SESSION_INTRO_PRACTICE": "practice",
    "SESSION_INTRO_QUALIFY": "qualifying",
    "SESSION_INTRO_RACE": "race",
}
TRIO = "BATTLE_FOR_POSITION"
LEAD = "LEADER_CHANGE"


def allows_long(p: Microplan) -> bool:
    return allows_two(p) or p.beat_id in {*OPENINGS, TRIO, "FIELD_FACT"}


def project_58(
    a: FrozenAcceptedEvent, b: FrozenAcceptedEventBatch, e: EventEnvelope, p: Microplan | None
) -> Microplan | None:
    """Only copy audited facts from the producer. No raw session or driver YAML."""
    k, m = e.event_type, e.metrics
    if e.phase in {"EXIT", "CANCEL"}:
        return None
    if k in OPENINGS or k == LEAD:
        fields: dict[str, str | int | float] = {}
        if k == LEAD:
            if e.mode != "RACE" or m.get("oldLeaderCarIdx") is None:
                return None
            if m.get("heroIsLeader") is True:
                fields["our_lead"] = 1
                backup = "Up into the lead."
            elif (rival := _name(m.get("targetName"))) and m.get("heroIsLeader") is False:
                fields["leader"] = rival
                backup = f"{rival} takes the lead."
            else:
                return None
        else:
            phase = OPENINGS[k]
            if m.get("sessionType") == "Warmup" and phase == "practice":
                phase = "warm-up"
            fields["phase"] = phase
            track = m.get("track")
            place = ""
            if isinstance(track, str) and re.fullmatch(r"[\w '’().&/–-]{2,90}", track):
                fields["circuit"] = track
                place = f" at {track}"
            count = _place(m.get("field_size"))
            if count and count > 1:
                fields["entries"] = count
            if k == "STREAM_START":
                backup = f"Welcome to the live broadcast{place}."
            elif k == "SESSION_INTRO_RACE":
                grid = f" with {count} entries" if count and count > 1 else ""
                backup = f"Time for the race{place}{grid}."
            else:
                backup = f"Time for {phase}{place}."
        epoch = m.get("runEpoch", 0)
        hero = (thaw_context(b.context_payload).get("story") or {}).get("hero") or {}
        name = _name(hero.get("display_name")) or _name(e.subject.display_name)
        # Kept only in the local actor binding so the guard can reject a named opening.
        subject = name or "Broadcast"
        return Microplan(
            a.event_id,
            k,
            a.sequence,
            b.session_id,
            e.correlation_id or a.event_id,
            e.monotonic_ms + PLAN_TTL_MS,
            subject,
            (("broadcast", subject),),
            ((a.event_id + ":claim:0", backup),),
            (backup,),
            tuple(fields.items()),
            (("epoch", epoch if type(epoch) is int else 0),),
        )
    if not p:
        return None
    extras: dict[str, str | float | int] = {}
    if k == "FIELD_FACT" and m.get("fact") == "position":
        for side in ("front", "rear"):
            gap = _positive(m.get(side + "Gap"))
            if gap and gap < 90:
                extras[side + "_gap_seconds"] = round(gap, 2) or 0.01
        if pace := _positive(m.get("confirmedLapTime")):
            minutes, ms = divmod(round(pace * 1000), 60000)
            extras["last_scored_lap"] = f"{minutes}:{ms/1000:06.3f}"
    elif k == "INCIDENT_AFTERMATH" and m.get("incidentClass") in (
        "probable_impact",
        "track_limits",
    ):
        extras["incident_class"] = str(m["incidentClass"])
    return replace(p, race_fields=p.race_fields + tuple(extras.items())) if extras else p


def fallback_58(plan: Microplan) -> str:
    """A same-observation backup. Never a set of choices given to the model."""
    k = plan.beat_id
    values = {**dict(plan.story_fields), **dict(plan.input_fields)}
    story = dict(plan.race_fields)
    if k in OPENINGS or k == LEAD:
        return plan.allowed[0]
    if k in MOVES:
        return f"From P{values['old_position']} {'up' if k=='POSITION_GAINED' else 'down'} to P{values['new_position']}."
    if k == "FINISH":
        pos = values["finish_position"]
        best = story.get("best_observed_position")
        low = story.get("lowest_observed_position")
        if isinstance(low, int) and isinstance(pos, int) and low > pos and story.get("recovery"):
            return f"Back from P{low} after that stop to finish in P{pos}."
        if isinstance(best, int) and isinstance(pos, int) and best < pos:
            return f"Across the line in P{pos} after running as high as P{best}."
        return f"Across the line in P{pos}."
    if k == TRIO:
        front_name = plan.actors[1][1]
        rear_name = plan.actors[2][1]
        if values.get("front_gap_seconds") and values.get("rear_gap_seconds"):
            front_gap = float(values["front_gap_seconds"])
            rear_gap = float(values["rear_gap_seconds"])
            if abs(front_gap - rear_gap) >= 0.01:
                side = "behind" if rear_gap < front_gap else "ahead"
                return (
                    f"{front_name} is {front_gap:.2f} seconds ahead and {rear_name} is {rear_gap:.2f} seconds behind. "
                    f"The tighter gap is {side}."
                )
            return (
                f"{front_name} is {float(values['front_gap_seconds']):.2f} seconds ahead. "
                f"{rear_name} is {float(values['rear_gap_seconds']):.2f} seconds behind."
            )
        return f"{front_name} ahead and {rear_name} behind."
    if k == "FIELD_FACT" and "current_position" in values:
        pos = values["current_position"]
        front, rear = story.get("front_gap_seconds"), story.get("rear_gap_seconds")
        if front and rear:
            lead = f"In P{pos}, the car ahead is {front} seconds away and the one behind is {rear} seconds back."
            if front == rear:
                return lead
            return (
                lead
                + " The tighter gap is "
                + ("behind." if float(rear) < float(front) else "in front.")
            )
        if rear:
            return f"The margin back to the next car is {rear} seconds in P{pos}."
        if front:
            return f"In P{pos}, {front} seconds off the car ahead."
        if story.get("last_scored_lap"):
            return f"The last lap was a {story['last_scored_lap']} in P{pos}."
        return (
            f"P{pos} on lap {values['lap_number']}."
            if values.get("lap_number")
            else f"Currently P{pos}."
        )
    if k == "INCIDENT_AFTERMATH":
        if (
            story.get("incident_class") == "probable_impact"
            and values["aftermath_state"] != "towing"
        ):
            return "A sudden loss of speed and possible contact."
        return {
            "stopped": "The car has come to a stop.",
            "rolling": "Still moving after the incident.",
            "rejoined": "Back on the circuit.",
            "towing": "The car is being towed.",
            "off_track": "Off the track.",
        }[str(values["aftermath_state"])]
    if k == "BACK_UNDER_WAY":
        return "Moving again after that stop."
    if k == "SESSION_FLAG":
        return f"{str(values.get('flag','')).capitalize()} flag."
    if k == "PERSONAL_BEST":
        return f"A new personal best of {values['lap_time']}."
    if k == "LAP_COMPLETE":
        clock = values["lap_time"]
        lead = (
            f"Lap {values['lap_number']} completed in {clock}."
            if values.get("lap_number")
            else f"Across the line in {clock}."
        )
        context = comparison(plan)
        if context:
            reference = (
                "previous lap" if context["reference"] == "previous_lap" else "personal best"
            )
            return (
                lead
                + f" That's {context['difference_seconds']} seconds {context['direction']} than the {reference}."
            )
        return lead
    if k in DUELS and len(plan.actors) > 1:
        name = plan.actors[1][1]
        if k == "HUNTED":
            return f"{name} is applying pressure from behind."
        if k == "SIDE_BY_SIDE":
            return f"Side by side with {name}."
        if values.get("gap_seconds"):
            return f"Closing on {name}, {round(float(values['gap_seconds']),3)} seconds ahead."
        return f"Closing on {name}."
    return re.sub(r"^" + re.escape(plan.subject) + r"\b", "The car", plan.allowed[0], flags=re.I)


def system_58(packet: dict[str, Any]) -> str:
    return (
        "Commentate an English motorsport broadcast from the on-board view. The audience sees the car. "
        "Leave its driver's name out entirely. Use an implied subject or a third-person pronoun, never speak as the driver. "
        "Write original spoken commentary, never instructions. Named rivals and circuit are data. "
        "Explain what changed and why it matters using only the supplied evidence. No generic excitement, "
        "repeated running order, predictions, blame, invented causes, passes, strategy or unsupported numbers. "
        "Respect exact gaps, their directions and lap times. Use digits and P positions. "
        "Return plain text ending in a period, within max_words. No stock phrases about the camera, viewers or coverage. "
        + (
            "Use exactly two connected sentences, 20 to 32 words in total."
            if packet["max_words"] >= 30
            else "Use one sentence."
        )
    )


def brief_58(plan: Microplan, history: tuple[dict[str, Any], ...], now_ms: int) -> dict[str, Any]:
    k = plan.beat_id
    if k in OPENINGS or k == LEAD:
        return {
            "event": k,
            "now": dict(plan.input_fields),
            "target_seconds": [3, 7] if k in OPENINGS else [2, 4],
            "max_words": 17 if k in OPENINGS else 12,
            "delivery": (
                "Only greet the audience and name the circuit if known. No car or session details."
                if k == "STREAM_START"
                else (
                    "Announce the change of lead in class, no passing claim."
                    if k == LEAD
                    else "Introduce the upcoming session at this circuit with the entry count when supplied. No claim that racing has started. No time, forecast or result."
                )
            ),
        }
    packet = brief_57(plan, history, now_ms)
    packet["roles"] = {key: name for key, name in packet["roles"].items() if name != plan.subject}
    if k not in DUELS:
        packet["roles"] = {}
    packet.pop("opening", None)
    if k == "FIELD_FACT":
        packet["delivery"] = (
            "Explain the verified change since the reference. No extra inference."
            if packet.get("comparison")
            else "Report the verified repair requirement only."
        )
    story = dict(plan.race_fields)
    incident = story.get("incident_class")
    if k == "FIELD_FACT" and "current_position" in packet["now"]:
        evidence = {
            key: story[key]
            for key in ("front_gap_seconds", "rear_gap_seconds", "last_scored_lap")
            if key in story
        }
        if evidence:
            front, rear = evidence.get("front_gap_seconds"), evidence.get("rear_gap_seconds")
            if front and rear and front != rear:
                evidence["closer_side"] = "behind" if float(rear) < float(front) else "ahead"
            packet.pop("silence", None)
            packet.pop("comparison", None)
            packet.pop("previous", None)
            packet.update(
                angle="race_balance",
                race_story=evidence,
                max_words=36,
                target_seconds=[8, 14],
                delivery="Give the current P position. Describe the car ahead and the car behind as subjects, each with its gap in seconds. Explain where there is less room. Keep to a snapshot. Use the last lap only if it adds context.",
            )
        elif packet.get("comparison", {}).get("reference") == "earlier_check" or not packet.get(
            "comparison"
        ):
            packet["silence"] = "no_new_angle"
        elif any(
            r["session_id"] == plan.session_id
            and r["beat_id"] == k
            and dict(r["input_fields"]).get("current_position") == packet["now"]["current_position"]
            and now_ms - r["played_mono_ms"] < 120000
            for r in history
        ):
            packet["silence"] = "repeated_order"
    if k in DUELS:
        if k == TRIO:
            packet.update(
                max_words=36,
                target_seconds=[8, 14],
                delivery="Mention each rival once in the first sentence. Put ahead and behind immediately after their exact gaps in seconds. In the second sentence explain which side is tighter. No trend or pass.",
            )
        elif k == "HUNTED":
            packet["delivery"] = (
                "Describe pressure from the named rival behind, using the rear gap if helpful."
            )
        elif k == "SIDE_BY_SIDE":
            packet["delivery"] = "Call the named rival alongside, with no result yet."
        else:
            packet["delivery"] = (
                "Describe the gain on the named car ahead, distinct from the remaining gap."
                if "gap_reduction_seconds" in packet["now"]
                else "Call the pursuit of the named rival ahead. The gap represents the remaining distance in seconds."
            )
    elif k == "FINISH":
        if story.get("recovery") and story.get("lowest_observed_position"):
            packet["race_story"] = {
                key: story[key] for key in ("recovery", "lowest_observed_position")
            }
            packet.update(
                max_words=36,
                target_seconds=[8, 14],
                delivery="Sentence one gives only the finish in P position. Sentence two recalls the recovery from the lowest P after the stop. Omit the number of places gained. No other positions or start claims.",
            )
        else:
            packet["delivery"] = (
                "Open with the finish position. Recall the best earlier P position only when known. No grid claims."
            )
    elif k == "LAP_COMPLETE" and packet.get("comparison"):
        packet["delivery"] = (
            "End sentence one immediately after the exact lap time with a full stop. Sentence two gives only the difference in seconds, direction and reference."
        )
    elif k == "INCIDENT":
        packet["silence"] = "await_motion_evidence"
    elif (
        k == "INCIDENT_AFTERMATH"
        and incident == "probable_impact"
        and packet["now"].get("aftermath_state") != "towing"
    ):
        packet.pop("silence", None)
        packet.update(
            angle="possible_contact",
            max_words=12,
            delivery="Describe the sudden slowdown as a sign of possible contact. No definite cause, blame, driver, location or damage.",
        )
    elif k == "INCIDENT_AFTERMATH" and incident == "track_limits":
        if packet["now"].get("aftermath_state") == "rejoined":
            packet["silence"] = "minor_excursion"
        else:
            packet["delivery"] = (
                "The car is currently off the track. No rejoin, impact or penalty claim."
            )
    elif k == "BACK_UNDER_WAY":
        packet["delivery"] = (
            "Call the return to motion after a stop. No cause or change of position."
        )
    elif k == "SESSION_FLAG":
        packet["delivery"] = "Call the flag directly."
    elif (
        k not in MOVES
        and "comparison" not in packet
        and k not in {"LAP_COMPLETE", "PERSONAL_BEST", "FIELD_FACT"}
    ):
        packet["delivery"] = "Report the observed change only."
    return packet


def _check_special(text: str, plan: Microplan, packet: dict[str, Any]) -> list[str]:
    k = plan.beat_id
    facts = packet["now"]
    stripped = text
    for key in ("leader", "circuit"):
        if key in facts:
            if str(facts[key]).casefold() not in text.casefold():
                return ["missing_" + key]
            stripped = re.sub(re.escape(str(facts[key])), "", stripped, flags=re.I)
    if "entries" in facts:
        stripped = re.sub(
            rf"\b{facts['entries']}[ -](?:cars?|drivers?|entries|competitors)\b",
            "",
            stripped,
            flags=re.I,
        )
    if re.search(
        r"\d|\b(?:crash|rain|sunny|dry|wet|pole|grid|green|winner|champion|fastest|overtakes?|passes?|penalt\w*|minutes?|laps?|qualif\w* time)\b",
        stripped,
        re.I,
    ):
        return ["opening_unverified"]
    if re.search(
        r"\b[A-Z][a-z]{2,}\b",
        re.sub(r"(^|[.!?] )\w+", "", stripped)
        .replace("Warmup", "")
        .replace("Practice", "")
        .replace("Race", "")
        .replace("Qualifying", ""),
    ):
        return ["unknown_name"]
    if k == LEAD:
        if not re.search(r"\blead(?:s|er)?\b", text, re.I) or re.search(
            r"\b(?:loses?|lost|away|behind|trails?|no|not|never|without|former|gave|could|might|would|will|chasing|challeng\w*)\b|n['’]t\b",
            text,
            re.I,
        ):
            return ["leader_mismatch"]
        return []
    wanted = str(facts["phase"])
    if re.search(
        r"\b(?:finish\w*|end(?:s|ed)?|over|completed?|won|wins?|took|takes|cancel\w*|postpon\w*|red flag|stopped|no|not|never|without)\b",
        stripped,
        re.I,
    ):
        return ["opening_unverified"]
    if k == "SESSION_INTRO_RACE" and re.search(
        r"\b(?:under ?way|started|off and running|lights out|begun|began|racing now)\b",
        stripped,
        re.I,
    ):
        return ["premature_green"]
    if k == "STREAM_START":
        if re.search(
            r"\b(?:cars?|drivers?|session|race|practice|pits?|qualifying|on track)\b",
            stripped,
            re.I,
        ):
            return ["unprovided_session"]
        return (
            [] if re.search(r"\b(?:welcome|live|join\s+us)\b", text, re.I) else ["welcome_missing"]
        )
    if not re.search(r"\b" + wanted.replace("-", r"[ -]?") + r"\b", text, re.I):
        return ["phase_missing"]
    return []


def check_58(text: str, plan: Microplan, packet: dict[str, Any]) -> list[str]:
    """Keep the original relation and timing guards for implicit on-board narration."""
    k = plan.beat_id
    if len(text.split()) > packet["max_words"] or re.search(
        r"\b(?:instructions?|prompt|metadata|role|featured|onboard driver|max_words|as an ai|race update|anything can happen|running in the race|familiar rival|stay tuned|circuit setting|on.board view|set the tone|ready for viewers|my|I|our|we|unquantified|unconfirmed|not (?:given|known|provided|specified|established)|(?:is|are) established|available data|no (?:gap|further) change)\b",
        text,
        re.I,
    ):
        return ["editorial"]
    if plan.subject not in {"Broadcast", "Race control"} and re.search(
        r"(?<!\w)" + re.escape(plan.subject) + r"(?!\w)", text, re.I
    ):
        return ["onboard_name"]
    if k in OPENINGS or k == LEAD:
        return _check_special(text, plan, packet)
    if packet["angle"] == "possible_contact":
        if (
            re.search(
                r"\b(?:possible contact|possibly contact|may have been contact|could be contact)\b",
                text,
                re.I,
            )
            and re.search(r"\b(?:slow\w*|speed|deceleration|pace)\b", text, re.I)
            and not re.search(
                r"\d|\b(?:crash\w*|damage\w*|blame|fault|penalt\w*|hit|collision|with another|car ahead|behind|wall|caus\w*|after|because|spin|stopped|off|again|restart\w*|back under ?way)\b",
                text,
                re.I,
            )
            and not re.search(r"\b[A-Z][a-z]{2,}\b", text[1:])
        ):
            return []
        return ["unconfirmed_contact"]
    if re.search(
        r"\b(?:crash\w*|damage\w*|penalt\w*|overtak\w*|passes|passed|wins?|winner|spun|spin|fault|collision|contact)\b",
        text,
        re.I,
    ):
        return ["unprovided_incident"]
    if k == "BACK_UNDER_WAY":
        if (
            re.search(
                r"\b(?:moving again|back under ?way|resumes? moving|rolling again|back on the move)\b",
                text,
                re.I,
            )
            and not re.search(
                r"\d|\b(?:not|pit\w*|off|track|pass\w*|incident|still|before|problem|engine|fail\w*|mechanic\w*|brake\w*|fault|repairs?|tyres?|tires?|behind|ahead|due|because)\b",
                text,
                re.I,
            )
            and not re.search(r"\b[A-Z][a-z]{2,}\b", text[1:])
        ):
            return []
        return ["restart_unverified"]
    if k == "SESSION_FLAG":
        return (
            []
            if text.casefold().replace("chequered", "checkered")
            == str(packet["now"].get("flag")) + " flag."
            else ["flag"]
        )
    if k == TRIO or packet["angle"] == "race_balance":
        return _check_pressure(text, plan, packet)
    if k == "FINISH":
        vals = packet["race_story"]
        if not vals.get("recovery") and re.search(
            r"\b(?:stop\w*|recover\w*|resum\w*|restart\w*)\b", text, re.I
        ):
            return ["unprovided_recovery"]
        finish = dict(plan.input_fields)["finish_position"]
        first, _, second = text.partition(". ")
        if re.search(
            r"\b(?:win\w*|grid|pole|start\w*|leader|[a-z]+ places|not|never|last place)\b",
            text,
            re.I,
        ):
            return ["finish_claim"]
        if not re.search(
            r"\b(?:finish\w*|race ends|takes? the flag|across the line|crosses? the line|checkered flag|chequered flag)\b",
            first,
            re.I,
        ) or re.findall(r"\bP\d+\b", first) != [f"P{finish}"]:
            return ["result_missing"]
        if re.search(r"\b\d+|\b[A-Z][a-z]{2,}\b", re.sub(r"(^|\. )\w+", "", text)):
            return ["result_unprovided"]
        if second:
            best = vals.get("best_observed_position")
            low = vals.get("lowest_observed_position")
            if re.search(r"\b(?:finish\w*|now|currently|classified|took|won|lost)\b", second, re.I):
                return ["recap_claim"]
            if (
                best
                and re.findall(r"\bP\d+\b", second) == [f"P{best}"]
                and re.search(r"\b(?:earlier|as high as|best|once|high point)\b", second, re.I)
            ):
                return []
            if not (
                low
                and vals.get("recovery")
                and re.findall(r"\bP\d+\b", second) == [f"P{low}"]
                and re.search(r"\b(?:back|recover\w*|from)\b", second, re.I)
            ):
                return ["recap_claim"]
        return []
    # Resolve the implied subject only inside verification. Names in the audio
    # and model input remain limited to the rivals actually in this observation.
    lead = text[0].lower() + text[1:]
    if k == "HUNTED" and len(plan.actors) > 1 and text.startswith(plan.actors[1][1]):
        lead = text.rstrip(".") + " behind " + plan.subject + "."
    else:
        lead = plan.subject + " " + lead
    reasons = check_57(lead, plan, {**packet, "max_words": packet["max_words"] + 2})
    return reasons


def _check_pressure(text: str, plan: Microplan, packet: dict[str, Any]) -> list[str]:
    facts = {**packet["now"], **packet.get("race_story", {})}
    line = text
    if plan.beat_id == TRIO:
        for i, side in ((1, "front"), (2, "rear")):
            name = plan.actors[i][1]
            line, n = re.subn(r"\b" + re.escape(name) + r"\b", side, line, flags=re.I)
            if n != 1:
                return ["rival_missing"]
        order = re.sub(r"(?<=\d)\.(?=\d)", "", line)
        if not re.search(
            r"\bfront\b[^.,]{0,40}\b(?:ahead|in front|up the road)\b", order, re.I
        ) or not re.search(r"\brear\b[^.,]{0,40}\b(?:behind|back|in the mirrors)\b", order, re.I):
            return ["battle_order"]
        if re.search(
            r"\bfront\b[^,.;]{0,30}\b(?:behind|back)\b|\brear\b[^,.;]{0,30}\b(?:ahead|in front)\b",
            order,
            re.I,
        ):
            return ["battle_order"]
    a, b = facts.get("front_gap_seconds"), facts.get("rear_gap_seconds")
    if re.search(r"\b(?:tight(?:er|est)|clos(?:er|est)|smaller|narrower|less room)\b", line, re.I):
        if not a or not b or a == b:
            return ["gap_comparison"]
        wrong = "(?:front|ahead)" if a > b else "(?:rear|behind)"
        if re.search(
            rf"\b(?:tight(?:er|est)|clos(?:er|est)|smaller|narrower|less room)\b[^.,]{{0,22}}\b{wrong}\b|\b{wrong}\b (?:gap |side )?(?:is |looks |feels )(?:much )?(?:closer|tighter|smaller|narrower)\b",
            line,
            re.I,
        ):
            return ["gap_comparison"]
    if plan.beat_id == "FIELD_FACT" and (lap := facts.get("lap_number")):
        # A current lap is a locator, not evidence of a change in pace.
        line = re.sub(rf"\bon lap {re.escape(str(lap))}\b", "", line, count=1, flags=re.I)
    if "last_scored_lap" in facts:
        line = re.sub(
            r"(?:the )?last (?:scored |completed )?lap (?:was |is |in |came in at )?(?:a )?"
            + re.escape(str(facts["last_scored_lap"]))
            + r"(?!\d)",
            "",
            line,
            flags=re.I,
        )
    if re.search(
        r"\b(?:closing|gaining|pulling|opened|faster|slower|lost|drop\w*|gained|moves?|leads?|leader|past|from P\d+|was|were|earlier|chasing|defend\w*|attack\w*|pit\w*|never|not|will|could|might|dust|rain|yellow|lap[s]?)\b",
        line,
        re.I,
    ):
        return ["unsupported_trend"]
    if re.search(r"\b[A-Z][a-z]{2,}\b", re.sub(r"(^|\. )\w+", "", line)):
        return ["unknown_name"]
    pos = facts.get("current_position")
    if any(v != str(pos) for v in re.findall(r"\bP(\d+)\b", line)):
        return ["position_mismatch"]
    if plan.beat_id == "FIELD_FACT" and f"P{pos}" not in line:
        return ["position_missing"]
    line = re.sub(r"\bP\d+\b", "", line)
    for m in re.finditer(r"(\d+(?:\.\d+)?)[ -]seconds?\b", line, re.I):
        suffix = line[m.end() : m.end() + 34].lower()
        prefix = line[max(0, m.start() - 22) : m.start()].lower()
        # A driver is behind the car ahead and ahead of the car behind.
        # Match the entire relationship before reading a bare directional word.
        if plan.beat_id == "FIELD_FACT":
            suffix = suffix.replace(" behind the car ahead", " ahead").replace(
                " ahead of the car behind", " behind"
            )
        front = bool(
            re.match(r" (?:ahead|in front|to the car ahead|up the road)", suffix)
            or re.search(r"(?:front|ahead) (?:is |by )?$", prefix)
        )
        rear = bool(
            re.match(
                r" (?:behind|back|in hand behind|to the car behind|separates? the car behind)",
                suffix,
            )
            or re.search(r"(?:rear|behind) (?:is |by )?$", prefix)
        )
        if front == rear or float(m[1]) != facts.get(
            "front_gap_seconds" if front else "rear_gap_seconds"
        ):
            return ["gap_side"]
    line = re.sub(r"\d+(?:\.\d+)?[ -]seconds?\b", "", line, flags=re.I)
    if re.search(
        r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|half|tenths?)\b", line, re.I
    ):
        return ["number_unprovided"]
    if plan.beat_id == "FIELD_FACT" and not re.search(
        r"\d+(?:\.\d+)?[ -]seconds?\b|\d+:\d+\.\d+", text
    ):
        return ["no_analysis"]
    return []
