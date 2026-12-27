"""Evidence for a second, separately checked sentence in Director 5.7."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

from irswitch.events.commentary_microplan import Microplan, _place, _positive
from irswitch.events.director_story import story_reasons


def comparison(plan: Microplan) -> dict[str, Any] | None:
    """Choose one comparison. Do not mix the reference lap with a personal best."""
    data = dict(plan.race_fields)
    current = dict(plan.input_fields)
    if plan.beat_id == "LAP_COMPLETE":
        delta = _positive(data.get("previous_lap_delta"))
        direction = data.get("pace_change")
        if delta and direction in ("quicker", "slower"):
            return {
                "reference": "previous_lap",
                "difference_seconds": delta,
                "direction": direction,
            }
        delta = _positive(current.get("delta_to_best_seconds"))
        direction = dict(plan.story_fields).get("relative_to_best")
        if delta and direction in ("quicker", "slower"):
            return {
                "reference": "personal_best",
                "difference_seconds": round(delta, 3) or delta,
                "direction": direction,
            }
    if plan.beat_id == "FIELD_FACT":
        pos = _place(current.get("current_position"))
        if not pos:
            return None
        elapsed = data.get("prior_check_seconds")
        if type(elapsed) is int and 27 <= elapsed <= 150:
            lap_time = data.get("prior_lap_time")
            if isinstance(lap_time, str) and re.fullmatch(r"\d{1,2}:[0-5]\d\.\d{3}", lap_time):
                return {"reference": "last_completed_lap", "lap_time": lap_time}
            return {"reference": "earlier_check", "seconds_ago": elapsed, "position": pos}
        best = _place(data.get("best_observed_position"))
        if best and best < pos:
            return {"reference": "earlier_best", "position": best}
        initial = _place(data.get("baseline_position"))
        if initial and initial != pos:
            return {"reference": "first_observation", "position": initial}
    if plan.beat_id in {"PIT_STOPPED", "PIT_OUTCOME"}:
        entry = _place(current.get("entry_position"))
        if entry:
            return {"reference": "pit_entry", "position": entry}
    return None


def allows_two(plan: Microplan) -> bool:
    return plan.beat_id == "FINISH" or comparison(plan) is not None


def analysis_direction(reference: str) -> str:
    if reference in {"personal_best", "previous_lap"}:
        return (
            "Call the lap time exactly as printed. In sentence two say how many seconds quicker or slower this lap is than the "
            + reference.replace("_", " ")
            + "."
        )
    if reference == "last_completed_lap":
        return "Call the current P position and lap. In sentence two recall the exact time on the previous lap."
    if reference == "pit_entry":
        return "Call the current pit lane state and exit P if exiting. Save the pit entry P for sentence two. No service details."
    if reference == "earlier_check":
        return "Call current P and lap. In sentence two recall how many seconds ago the driver was in that same spot. Do not infer continuous occupancy."
    what = (
        "earlier best observed position"
        if reference == "earlier_best"
        else "first position observed"
    )
    return (
        "Call current P and lap. Save the "
        + what
        + " for sentence two. Use its P number only. No arithmetic or grid claims."
    )


def unsupported_context(text: str) -> bool:
    return bool(
        re.search(
            r"\b(?:not|never|no|all race|every|entire|throughout|since|always|will|could|might|would|must|"
            r"start\w*|grid|pole|finish\w*|penalt\w*|repair\w*|service|attack\w*|pass\w*|recover\w*|caus\w*|"
            r"overt\w*|battle\w*|rival\w*|contact|defen\w*|pressure|record|drop\w*|los\w*|gain\w*|climb\w*|"
            r"other|another|opponent\w*|team[ -]?mate\w*|safety car|pace car|qualifying|rubber|weather|rain|sectors?|laps|for \w+ (?:lap|seconds?|minutes?)|"
            r"smoke|debris|dust|sparks|clouds?|sun\w*|wet|dry|grip|field|pack|clear|fighting|flags?|traffic|"
            r"clocks? frozen|mark to chase|current number|needs?|(?:one|two|three|four|five|six|seven|eight|nine|ten)[- ](?:places?|positions?))\b"
            r"|n['’]t\b|\d+:\d+\.\d+\s+(?:minutes?|seconds?)\b",
            text,
            re.I,
        )
    )


_PRIOR = r"\b(?:(?:previous|preceding|prior|last)[ -](?:completed )?lap|lap before)\b"
_BEST = r"\bpersonal[ -]best\b"


def analysis_reasons(
    lead: str, line: str, plan: Microplan, comparison_data: dict[str, Any]
) -> list[str]:
    """The first sentence already binds the driver. The follow-up can use a pronoun."""
    reference = comparison_data["reference"]
    errors = []
    if len(line.split()) > 24:
        errors.append("analysis_length")
    fields: dict[str, str | int | float] = {}
    positions = re.findall(r"\bP\d+\b", line, re.I)
    if reference == "last_completed_lap":
        fields["lap_time"] = comparison_data["lap_time"]
        if (
            str(fields["lap_time"]) not in line
            or not re.search(_PRIOR, line, re.I)
            or re.search(
                r"\b(?:best|faster|quicker|slower|fastest|next|current|P\d+)\b", line, re.I
            )
        ):
            errors.append("analysis_last_lap")
    elif "direction" in comparison_data:
        if (
            plan.beat_id != "LAP_COMPLETE"
            or str(dict(plan.input_fields).get("lap_time")) not in lead
        ):
            errors.append("analysis_lap_missing")
        amount = comparison_data["difference_seconds"]
        fields["difference_seconds"] = amount
        expected = comparison_data["direction"]
        faster = bool(re.search(r"\b(?:faster|quicker|better|improvement)\b", line, re.I))
        slower = bool(re.search(r"\b(?:slower|off|behind)\b", line, re.I))
        prior = reference == "previous_lap"
        # The reference belongs after the comparison, never in the role of the faster lap.
        anchor = re.search(_PRIOR if prior else _BEST, line, re.I)
        if (
            (faster, slower) != (expected == "quicker", expected == "slower")
            or re.search(_BEST if prior else _PRIOR, line, re.I)
            or not anchor
            or not re.search(
                r"\b(?:faster|quicker|better|improvement|slower|off|behind)\b",
                line[: anchor.start()],
                re.I,
            )
        ):
            errors.append("analysis_reference")
        if re.search(r"\b(?:seconds?|quicker|faster|slower|personal.best)\b", lead, re.I):
            errors.append("analysis_mixed")
        values = re.findall(r"\b(\d+(?:\.\d+)?)[ -]seconds?\b", line, re.I)
        if (
            positions
            or len(values) != 1
            or float(values[0]) != amount
            or len(re.findall(r"\b\d+(?:\.\d+)?\b", line)) != 1
        ):
            errors.append("analysis_delta")
    else:
        pos = comparison_data["position"]
        fields["earlier_position"] = pos
        same = re.search(
            r"\b(?:same|also|unchanged|identical|matches|matched|equal\w*|again)\b", line, re.I
        )
        if [x.upper() for x in positions] != [f"P{pos}"] and not (
            reference == "earlier_check" and not positions and same
        ):
            errors.append("analysis_position")
        if (
            reference == "pit_entry"
            and same
            and dict(plan.input_fields).get("exit_position") != pos
        ):
            errors.append("analysis_pit_difference")
        position_anchor = {
            "earlier_check": r"\b(?:ago|earlier)\b",
            "earlier_best": r"\b(?:earlier|previously|had been|ran|was|reached)\b",
            "first_observation": r"\b(?:first|initial|earliest)\b",
            "pit_entry": r"\b(?:enter\w*|entry|came in|pitted|into the pits)\b",
        }[reference]
        if not re.search(position_anchor, line, re.I) or re.search(
            r"\b(?:now|currently|ahead|behind|exits?|leaves?|laps?|faster|slower|quicker)\b",
            line,
            re.I,
        ):
            errors.append("analysis_anchor")
        if reference == "earlier_best" and re.search(
            r"\b(?:low\w*|worst|last|initial|first|bottom|same|unchanged)\b", line, re.I
        ):
            errors.append("analysis_best")
        if reference != "earlier_best" and re.search(r"\b(?:best|highest|peak)\b", line, re.I):
            errors.append("analysis_unprovided_best")
        if reference == "earlier_check":
            seconds = comparison_data["seconds_ago"]
            fields["check_seconds"] = seconds
            if not re.search(rf"\b{seconds} seconds? (?:ago|earlier)\b", line, re.I) or re.search(
                r"\b(?:held|holding|stayed|remained|kept|spent|straight|continuously)\b", line, re.I
            ):
                errors.append("analysis_check_time")
        elif re.search(r"\b(?:seconds?|minutes?)\b|\b\d", line, re.I):
            errors.append("analysis_extra_number")
    check_plan = replace(
        plan,
        beat_id="PIT_ENTRY" if reference == "pit_entry" else "ANALYSIS",
        input_fields=tuple(fields.items()),
        story_fields=(),
    )
    reasons = story_reasons(line, check_plan, current=fields)
    if "subject_missing" in reasons:
        # A leading third-party name must not hide in sentence-initial capitalization.
        if not re.match(
            r"(?i)^(?:the|a|an|in|on|at|before|earlier|previously|his|her|their|that|this|it|he|she|they|there|compared|against|by|back|for|when|we|our|from|with|just|only|as|p\d+|\d+(?:\.\d+)?)\b",
            line,
        ):
            errors.append("analysis_unknown_subject")
        reasons = [r for r in reasons if r not in {"subject_missing", "actor_missing"}]
    return errors + reasons
