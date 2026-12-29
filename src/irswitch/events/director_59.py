"""Director 5.9: one story for a speaking slot, anchored to observed results."""

from __future__ import annotations

import re
from typing import Any

from irswitch.events.commentary_microplan import Microplan
from irswitch.events.director_57 import MOVES
from irswitch.events.director_58 import brief_58, check_58, fallback_58, system_58
from irswitch.events.director_arc import PACE, TIMING

Packet = dict[str, Any]


def system_59(packet: Packet) -> str:
    if "chapter" not in packet:
        return (
            system_58(packet)
            + " Keep the circuit name and its punctuation verbatim. Give a flag as its colour or type followed only by the word flag."
        )
    return (
        "You're calling a motor race in English for TV. Make the listener feel how this race has unfolded. "
        "Find an angle and develop it in punchy, conversational language. A short hook, then a thought that connects back. "
        "Vary the beat. Use natural contractions. Speak of the featured racer as he or leave the subject implied. "
        "Never say the driver, the car, onboard, seen, first observed, sample, recorded, data or benchmark. "
        "No fastest-in-session or race-leading claims. A personal best only compares his own laps. "
        "Do not begin with a lap number or a person's name. Keep lap numbers out unless they help tell the story. "
        "Every P position, lap time and gain belongs to him alone. No named rival can be assigned a P position. "
        "Use an opponent's surname only when describing the chase. No generic filler about rhythm, pressure or how exciting it is. "
        "Stay strictly within the supplied evidence. No predictions, motives, strategy, "
        "causes, leadership, grid, blame, contact or claims of passing. Don't mention missing information. "
        "Speak P positions as given. Use digits and exact times or leave them out. Never use a lap number as seconds. "
        "Avoid clichés, repeated points, empty conclusions, colons, slogans and headings. Use two or more short sentences unless immediate. "
        f"Aim for {packet['aim_words']} to {packet['max_words']} words total, 27 words or less per sentence. End with a period."
    )


def _pace(f: Packet) -> Packet:
    if "pace_delta" not in f:
        return {}
    delta = f["pace_delta"]
    return {
        "lap": f["pace_lap"],
        "against_previous_lap": "virtually identical" if delta < 0.05 else f["pace_direction"],
        "difference_seconds": delta,
    }


def _sample(p: Microplan, f: Packet) -> Packet:
    now = {**dict(p.story_fields), **dict(p.input_fields)}
    timing: Packet = {}
    for i, (_, name) in enumerate(p.actors[1:], 1):
        side = "behind" if p.beat_id == "HUNTED" or i == 2 else "ahead"
        gap = (
            now.get("gap_seconds")
            if p.beat_id == "HUNTING"
            else now.get("rear_gap_seconds" if side == "behind" else "front_gap_seconds")
        )
        point: Packet = {
            "rival": name,
            "role": (
                "target in front, he was chasing this rival"
                if side == "ahead"
                else "pursuer behind him, this rival was chasing him"
            ),
        }
        if gap:
            point["seconds"] = round(float(gap), 2) or 0.01
        if earlier := f.get(side + "_earlier_gap"):
            if gap and abs(earlier - float(gap)) >= 0.2:
                point.update(previous_seconds=earlier, change=f[side + "_direction"])
        if old := f.get(side + "_previous_side"):
            point["previously"] = old
        timing[side] = point
    return timing


def brief_59(p: Microplan, history: tuple[Packet, ...], now_ms: int) -> Packet:
    k = p.beat_id
    f: Packet = dict(p.race_fields)
    v: Packet = {**dict(p.input_fields), **dict(p.story_fields)}
    lap = v.get("lap_number")
    if (
        k not in TIMING | PACE | MOVES | {"FINISH", "FIELD_FACT"}
        or (
            k == "FIELD_FACT"
            and (
                "current_position" not in v
                or not (f.get("front_gap_seconds") or f.get("rear_gap_seconds"))
            )
        )
        or k == "FINISH"
        and not f.get("change")
    ):
        return brief_58(p, history, now_ms)
    facts: Packet = {}
    if lap:
        facts["lap"] = lap
    if "session" in v:
        facts["session"] = v["session"]
    chapter = "development"
    duration = [8, 15]
    words = [21, 38]
    recent = [
        r
        for r in history
        if r["session_id"] == p.session_id
        and dict(r["story_fields"]).get("epoch") == v.get("epoch")
        and r["actor_bindings"][0][1] == p.subject
        and 0 <= now_ms - r["played_mono_ms"] <= 120000
    ]
    if k == "FINISH":
        chapter = "race conclusion"
        facts.update(finish=v["finish_position"], first_seen=f["first_rank"], net_gain=f["change"])
        if "opening_rank" in f:
            facts.update(
                opening_lap_rank=f["opening_rank"], opening_lap_net_gain=f["opening_change"]
            )
        arcs = [
            {
                "lap": f[f"lap_{i}"],
                "he_reached": f[f"rank_{i}"],
                "he_had_been_chasing": f[f"rival_{i}"],
                **({"this_rival_later_behind_him": True} if f.get(f"behind_{i}") else {}),
            }
            for i in range(3)
            if f"rival_{i}" in f
        ]
        if arcs:
            facts["his_race_in_order"] = arcs
        if f.get("best_observed_lap"):
            minutes, ms = divmod(round(f["best_observed_lap"] * 1000), 60000)
            facts["best_lap"] = f"{minutes}:{ms/1000:06.3f}"
        if f.get("recovery") and f.get("lowest_observed_position"):
            facts["low_after_stop"] = f["lowest_observed_position"]
        if arcs or "opening_rank" in f or "low_after_stop" in facts:
            duration = [30, 45]
            words = [82, 118]
        goal = "Open with his exact P finish at the flag. Take us through his opening if known and then his pursuits in order. He gained each position after chasing the named rival. Keep him as the subject of each gain. If the last rival later chased him, bring that reversal to life. Close on his total change. Do not assign a rival a result or imply a grid place. Give the story room in 5 or 6 sentences."
    elif k in MOVES:
        pos = v["new_position"]
        v.setdefault("places_changed", abs(pos - v["old_position"]))
        facts.update(was=v["old_position"], position=pos, places_changed=v["places_changed"])
        if "chased" in f:
            facts["chased_before_gain"] = f["chased"]
            if "chase_lap" in f:
                facts["seen_ahead_on_lap"] = f["chase_lap"]
            goal = "Pay off the pursuit. Lead with his new P position. Tell us who he was chasing and since which lap if supplied. No claim of passing or where the rival is now."
            if "chase_initial_seconds" in f:
                facts.update(
                    first_deficit_seconds=f["chase_initial_seconds"],
                    closest_deficit_before_gain_seconds=f["chase_close_seconds"],
                )
                goal += " Tell the story of the sustained chase, how much the gap shrank before the gain, and what it took in laps. Both gaps are in the past."
                duration, words = [15, 25], [40, 62]
        elif f.get("change") and abs(int(f["change"])) > int(v["places_changed"]):
            facts.update(net_gain=f["change"], first_seen=f["first_rank"])
            if pos > 10 and f["change"] > 0 and pos % 2:
                facts["places_to_top_ten"] = pos - 10
                facts["target_rank"] = 10
            goal = "Give the new P position. Put this move in the context of the overall climb or setback, without counting overtakes."
            if pos > 10 and f["change"] > 0 and pos % 2:
                goal = "Focus on how close he is to the top ten. Give the new P position right away. Omit the baseline."
        else:
            chapter = "immediate call"
            goal = "Call the new P position and scale of the move with no cause."
            duration, words = [2, 5], [6, 14]
    elif k in TIMING:
        facts["sample"] = sample = _sample(p, f)
        if "current_position" in v:
            facts["sample_position"] = v["current_position"]
        changed = [side for side, x in sample.items() if "previously" in x]
        if changed:
            side = changed[0]
            facts["sample"] = {side: sample[side]}
            facts["turn"] = (
                "This rival used to be the target ahead and was now chasing him from behind."
                if side == "behind"
                else "This rival used to be behind him and was now his target ahead."
            )
            goal = "Bring back the named opponent and tell the reversal of roles clearly. Avoid speculating how it happened."
        elif any("change" in x for x in sample.values()):
            focus = next(side for side, x in sample.items() if "change" in x)
            facts["sample"] = {focus: sample[focus]}
            goal = "Show what the changing margin meant for this pursuit. Compare the earlier and later gap to the same named rival."
            if (pace := _pace(f)) and pace["lap"] != 2:
                facts["recent_pace"] = pace
                goal += (
                    " Tie in the change in his own lap time if it adds insight, no causal claims."
                )
        else:
            goal = "Set up the contest and mention every supplied rival once. Describe how close they were using at most one time gap."
        goal += " This is a look back. Use was or had. Use the named rival as the subject of their gap. No live measurements, no claims about the present."
    elif k in PACE:
        chapter = "pace analysis"
        facts.update(lap_time=v["lap_time"], personal_best=k == "PERSONAL_BEST")
        if pace := _pace(f):
            facts["pace"] = pace
            duration, words = [15, 25], [39, 62]
            if lap == 2 and f.get("opening_change"):
                facts["previous_was_opening_lap"] = True
            goal = "Interpret the rhythm across these successive laps. Only refer to the previous lap, no comparisons with other cars."
            if facts.get("previous_was_opening_lap"):
                goal = "Mark the personal best if supplied. Explain why the opening lap is a different reference from a normal racing lap. Don't extrapolate."
            if pace["against_previous_lap"] == "virtually identical":
                goal = "Give the exact time, and relate it to his previous lap. Two similar times only, avoid extrapolation."
                words = [20, 36]
                duration = [8, 15]
        elif lap == 1 and f.get("opening_change"):
            chapter = "opening lap recap"
            if "first_step" in f:
                facts["first_step"] = f["first_step"]
                facts["further_gain"] = int(f["first_step"]) - int(f["opening_rank"])
            facts.update(
                first_seen=f["first_rank"],
                opening_lap_rank=f["opening_rank"],
                net_gain=f["opening_change"],
            )
            duration, words = [20, 35], [52, 82]
            goal = "Take stock of the whole opening lap. Lead with its net change and where that left the car, not the clock. Explain how much he gained after the initial jump. Do not count passes or claim a grid position."
        else:
            goal = "Tell us what he just put on the clock. Say personal best only if marked true. No speculation or caveats."
            if "best_delta" in f:
                facts["relative_to_personal_best"] = f["best_direction"]
                facts["difference_seconds"] = f["best_delta"]
                goal = "Contrast that lap with his personal best. Avoid speculation."
            duration, words = [5, 9], [10, 22]
    else:
        pos = v["current_position"]
        facts.update(position=pos)
        for side in ("front", "rear"):
            if gap := f.get(side + "_gap_seconds"):
                facts[side + "_seconds"] = gap
                if prior := f.get("earlier_" + side):
                    if abs(prior - gap) >= 0.35:
                        facts["earlier_" + side + "_seconds"] = prior
                        facts[side + "_trend"] = "narrowed" if gap < prior else "widened"

        if f.get("first_race_snapshot"):
            chapter = "joining the race"
            goal = (
                "Set the scene for someone tuning in during the race. Lead with his P position. "
                "Give the gap to the car ahead first, then the gap to the car behind. Use exact digits and say seconds after each value. No suggestion of a change or an earlier position."
            )
        elif any(key.endswith("_trend") for key in facts):
            goal = "Describe the changing gaps around his P position. Keep the focus on one of them. No P numbers for adjacent cars. Past tense, never invent a cause or say whether the field changed."
        elif f.get("change") and not any(r["beat_id"] == "FIELD_FACT" for r in recent):
            facts.update(first_seen=f["first_rank"], net_gain=f["change"])
            goal = "Put this latest P position into the context of earlier progress. Use only one gap if useful."
            duration, words = [20, 35], [50, 78]
        else:
            return {"silence": "no_new_angle", "target_seconds": [0, 0], "max_words": 0}
    if recent:
        last = recent[-1]
        if re.match(r"^he\b", last.get("text", ""), re.I):
            goal += " Do not open with he, his or he's. Start with the change itself."
        elif last["beat_id"] == k and k not in MOVES:
            goal += " Vary the previous delivery. Do not open with a position or a lap number."
    return {
        "event": k,
        "chapter": chapter,
        "evidence": facts,
        "delivery": goal,
        "target_seconds": duration,
        "aim_words": words[0],
        "max_words": words[1],
    }


def fallback_59(p: Microplan) -> str:
    """One local backup for the same evidence. It is never in the LLM prompt."""
    f = dict(p.race_fields)
    k = p.beat_id
    v = {**dict(p.input_fields), **dict(p.story_fields)}
    if k in TIMING:
        for side, point in _sample(p, f).items():
            rival = point["rival"]
            if other := point.get("previously"):
                return f"Earlier {rival} was {other}. When the gap came up again, the same rival was {side}."
            if earlier := point.get("previous_seconds"):
                return f"{rival} had been {earlier} seconds {side}. The gap then {point['change']} to {point['seconds']} seconds."
        front = p.actors[1][1]
        if k == "BATTLE_FOR_POSITION":
            return f"At the last check it was {front} ahead and {p.actors[2][1]} behind."
        side = "behind" if k == "HUNTED" else "ahead"
        gap = v.get("rear_gap_seconds" if side == "behind" else "gap_seconds")
        interval = f" {float(gap):.2f} seconds" if gap else ""
        return f"At the last check {front} was{interval} {side}."
    if k in MOVES:
        if "chased" in f:
            earlier = f" since lap {f['chase_lap']}" if "chase_lap" in f else ""
            if "chase_initial_seconds" in f:
                return (
                    f"Up to P{v['new_position']} after chasing {f['chased']}{earlier}. "
                    f"That gap had been {f['chase_initial_seconds']} seconds when the chase began. "
                    f"It came down to just {f['chase_close_seconds']} seconds before the change of position."
                )
            return f"Up to P{v['new_position']}. He'd been chasing {f['chased']}{earlier}, and that's a place gained."
        if f.get("change") and abs(int(f["change"])) > abs(
            int(v["old_position"]) - int(v["new_position"])
        ):
            diff = int(f["change"])
            return f"From P{v['old_position']} to P{v['new_position']}. That puts him {abs(diff)} places {'up' if diff>0 else 'down'} overall from P{f['first_rank']}."
    if k == "FINISH" and f.get("change"):
        result = f"P{v['finish_position']} at the flag, a long way from P{f['first_rank']} earlier in the race."
        if f.get("opening_rank"):
            result += f" By the end of the opening lap he was in P{f['opening_rank']}."
        last_chaser = None
        for i in range(3):
            if name := f.get(f"rival_{i}"):
                result += (
                    f" After chasing {name}, he reached P{f[f'rank_{i}']} on lap {f[f'lap_{i}']}."
                )
                if f.get(f"behind_{i}"):
                    last_chaser = name
        if last_chaser:
            result += f" Later it was {last_chaser} doing the chasing."
        change = int(f["change"])
        return (
            result
            + f" That's {abs(change)} {'place' if abs(change)==1 else 'places'} {'gained' if change>0 else 'lost'} overall."
        )
    if k in PACE and v.get("lap_number") == 1 and f.get("opening_change"):
        result = f"From P{f['first_rank']} to P{f['opening_rank']} in the opening lap."
        if step := f.get("first_step"):
            result += f" He was already in P{step} early in the lap, and there was more movement before he crossed the line."
        return result
    if k == "FIELD_FACT" and (pos := v.get("current_position")):
        if f.get("first_race_snapshot"):
            return (
                f"He was running in P{pos}. There were {f['front_gap_seconds']} seconds to the car ahead "
                f"and {f['rear_gap_seconds']} seconds back to the next car."
            )
        for side in ("front", "rear"):
            prev, latest = f.get("earlier_" + side), f.get(side + "_gap_seconds")
            if prev and latest and abs(float(prev) - float(latest)) >= 0.35:
                label = "ahead" if side == "front" else "behind"
                return f"In P{pos}, the gap {label} went from {prev} seconds to {latest} seconds."
        if f.get("change"):
            return f"He was in P{pos}, having been in P{f['first_rank']} earlier."
    return fallback_58(p)


def _result_reasons(text: str, v: Packet) -> list[str]:
    """The named car was the target, never the subject of our scoring evidence."""
    rivals = [m["he_had_been_chasing"] for m in v.get("his_race_in_order", [])]
    if "chased_before_gain" in v:
        rivals.append(v["chased_before_gain"])
    for rival in rivals:
        name = re.escape(rival)
        if not re.search(rf"\b{name}\b", text, re.I):
            return ["missing_rival"]
        if re.search(
            rf"\b{name}\b(?:\s+(?:had|also|then|later|was|in|now|just|into|up|to|took|moved|on|at|climbed|got|made|reached|gained|held|secured|earned|took|finally|claimed|finished|grabbed|for|sitting|running|down|jumped|came|went|his|way)){{0,8}}\s+P\d+\b",
            text,
            re.I,
        ) and not re.search(
            rf"\b(?:chasing|pursuit of|chase (?:of|after)|hunting) {name} for P\d+\b", text, re.I
        ):
            return ["wrong_scorer"]
        if re.search(
            rf"\b{name} (?:had |then |later )*(?:gained|reached|climbed|moved|took|earned|finished|claimed|picked up)\b",
            text,
            re.I,
        ):
            return ["wrong_scorer"]
    for m in v.get("his_race_in_order", []):
        name = re.escape(m["he_had_been_chasing"])
        if m.get("this_rival_later_behind_him") and re.search(
            rf"\b(?:later|then|finally|ended up|finished|eventually)\b[^.!?]{{0,40}}\bbehind {name}\b",
            text,
            re.I,
        ):
            return ["relative_order"]
    return []


def check_59(text: str, p: Microplan, packet: Packet) -> list[str]:
    """Bound free narration to an observation. This is a guard, not a proof of semantics."""
    if "chapter" not in packet:
        if p.beat_id == "INCIDENT_AFTERMATH" and packet.get("angle") != "possible_contact":
            state = dict(p.input_fields).get("aftermath_state")
            if state == "stopped" and not re.search(
                r"\b(?:stop|stopped|standstill|stationary)\b", text, re.I
            ):
                return ["missing_stop"]
            if state == "off_track" and not re.search(
                r"\boff[ -](?:the )?(?:track|circuit|course|road)\b", text, re.I
            ):
                return ["missing_excursion"]
        return check_58(text, p, packet)
    v = packet["evidence"]
    k = p.beat_id
    if len(text.split()) > packet["max_words"] or len(text.split()) < packet["aim_words"] // 2:
        return ["length"]
    if re.search(r"(?<!\w)" + re.escape(p.subject) + r"(?!\w)", text, re.I):
        return ["onboard_name"]
    if re.search(
        r"\b(?:onboard|observations?|sample[s]?|benchmark|first seen|first recorded|same gap|matched the gap|matching (?:the|his) (?:gap|margin)|crash\w*|blame|damage|penalt\w*|collision|contact|spun|spin|fault|overtak\w*|pass(?:ed|es|ing)?|winning|won|winner|grid|pole|started|starting|tyres?|tires?|fuel|rain|weather|strategy|pit\w*|brak\w*|will|might|could|would|must|never|let's|we|us|our|my|I|camera|viewer\w*|prompt|data|metadata|instructions?|less room|smaller gap|tighter gap|anything can happen)\b",
        text,
        re.I,
    ):
        return ["editorial"]
    positions = {
        v[key]
        for key in (
            "position",
            "was",
            "first_seen",
            "opening_lap_rank",
            "finish",
            "sample_position",
            "low_after_stop",
        )
        if key in v
    }
    if "first_step" in v:
        positions.add(v["first_step"])
    if "target_rank" in v:
        positions.add(v["target_rank"])
    positions.update(m["he_reached"] for m in v.get("his_race_in_order", []))
    if any(int(n) not in positions for n in re.findall(r"\bP(\d+)\b", text)):
        return ["position"]
    if packet["chapter"] == "joining the race":
        # The two values alone cannot tell us whether the model switched sides.
        gaps = re.findall(r"\b(\d+(?:\.\d+)?)[ -]seconds?\b", text, re.I)
        if (
            not re.search(rf"\bP{v['position']}\b", text)
            or not re.search(r"\b(?:ahead|in front)\b.+\b(?:behind|back)\b", text, re.I)
            or [float(x) for x in gaps] != [v["front_seconds"], v["rear_seconds"]]
            or re.search(
                r"\b(?:gained|closed|lost|opened|narrowed|widened|rose|fell|climbed|dropped)\b",
                text,
                re.I,
            )
        ):
            return ["opening_order"]
    if k in MOVES | {"FINISH"}:
        if reasons := _result_reasons(text, v):
            return reasons
        expected = v.get("position", v.get("finish"))
        if not re.search(rf"\bP{expected}\b", text.split(". ")[0]):
            return ["result"]
        if k == "FINISH" and not re.search(
            r"\b(?:finish\w*|flag|line|result|race ends|takes? the chequered|takes? the checkered)\b",
            text,
            re.I,
        ):
            return ["result"]
        if k in MOVES:
            gain = k == "POSITION_GAINED"
            contradicts = (
                r"down|lost|loss|lose[sd]?|dropped|drops?|fallen|fell|slipped"
                if gain
                else r"up|gain\w*|climb\w*|risen|rose"
            )
            # A single loss can coexist with a net gain. Only the opening call is
            # about this move when the two directions differ.
            net = v.get("net_gain", 0)
            call = text.split(". ")[0] if net and (net > 0) != gain else text
            if re.search(rf"\b(?:{contradicts})\b", call, re.I) or re.search(
                rf"\b(?:from\s+)?P{expected}\s+(?:back\s+)?(?:to|into)\s+P{v['was']}\b", text, re.I
            ):
                return ["direction"]
    if k in TIMING:
        if not re.search(
            r"\b(?:was|were|had|sat|ran|stood|found|held|came|saw|looked|closed|fell|grew|dropped|narrowed|widened|went|left|put|kept|cut|brought|lay|took)\b",
            text,
            re.I,
        ) or re.search(r"\b(?:is|are|stays?|remains?|currently|now|has|have)\b", text, re.I):
            return ["snapshot_tense"]
        for side, point in v["sample"].items():
            name = re.escape(point["rival"])
            if not re.search(rf"\b{name}\b", text, re.I):
                return ["missing_rival"]
            if re.search(
                (
                    rf"\b(?:behind|trailing|chasing) {name}\b"
                    if side == "behind"
                    else rf"\b(?:ahead of|in front of|led) {name}\b"
                ),
                text,
                re.I,
            ) and not point.get("previously"):
                return ["relative_order"]
            wrong = (
                "behind|back|in the mirrors" if side == "ahead" else "ahead|in front|up the road"
            )
            if point.get("previously"):
                # Require a positive description of the new side after the pivot.
                tail = re.split(r"\b(?:then|later|but|instead|subsequently)\b", text, flags=re.I)[
                    -1
                ]
                behind = rf"\b(?:behind(?! {name}\b)|back|chaser|pursuer|mirrors?|chasing(?! {name}\b)|in pursuit|trailing(?! {name}\b))\b"
                ahead = (
                    rf"\b(?:ahead(?! of {name}\b)|in front(?! of {name}\b)|target|chasing {name})\b"
                )
                if not re.search(behind if side == "behind" else ahead, tail, re.I) or re.search(
                    r"\b(?:all along|whole time|throughout|remained|never)\b", text, re.I
                ):
                    return ["reversal"]
            if (
                side == "ahead"
                and not point.get("previously")
                and re.search(
                    rf"\b{name} (?:had |was )?(?:cut|closed|reduced|trimmed|narrowed|hunting him|chasing him|in pursuit)\b",
                    text,
                    re.I,
                )
            ):
                return ["wrong_chaser"]
            if "previously" not in point and re.search(
                rf"\b{name}\b (?:was |sat |ran |just |only |[\d.]+ seconds? )*(?:{wrong})\b",
                text,
                re.I,
            ):
                return ["rival_side"]
    if (
        k in PACE
        and not v["personal_best"]
        and "relative_to_personal_best" not in v
        and re.search(r"personal best", text, re.I)
    ):
        return ["unsupported_best"]
    if k in PACE and re.search(
        r"\b(?:fastest|quickest|time to beat|session best|race best|overall best)\b", text, re.I
    ):
        return ["unsupported_overall_best"]
    if k in PACE and (compare := v.get("pace")):
        direction = compare["against_previous_lap"]
        wrong_pace = {"quicker": "slower", "faster": "slower", "slower": "quicker|faster"}.get(
            direction
        )
        if wrong_pace and re.search(rf"\b(?:{wrong_pace})\b", text, re.I):
            return ["pace_direction"]
    laps: set[float] = set()
    seconds: set[float] = set()
    numbers: set[float] = set()
    names: set[str] = set()
    times: set[str] = set()

    def collect(data: Any) -> None:
        if isinstance(data, dict):
            for key, x in data.items():
                if type(x) in (float, int):
                    if key.endswith("seconds"):
                        seconds.add(float(x))
                    if key in {"lap", "seen_ahead_on_lap"}:
                        laps.add(float(x))
                if key in {"rival", "chased_before_gain", "he_had_been_chasing"}:
                    names.add(x)
                elif key in {"lap_time", "best_lap"}:
                    times.add(x)
                elif key not in {
                    "position",
                    "was",
                    "first_seen",
                    "opening_lap_rank",
                    "finish",
                    "sample_position",
                    "he_reached",
                    "first_step",
                    "low_after_stop",
                }:
                    collect(x)
        elif isinstance(data, list):
            for item in data:
                collect(item)
        elif type(data) in {int, float}:
            numbers.add(abs(float(data)))

    collect(v)
    clean = re.sub(r"\bP\d+\b", "", text)
    for name in sorted(names, key=len, reverse=True):
        clean = re.sub(r"\b" + re.escape(name) + r"\b", "rival", clean, flags=re.I)
    for clock in re.findall(r"\d+:\d+(?:\.\d+)?", clean):
        if clock not in times:
            return ["clock"]
        clean = clean.replace(clock, "time")
    if any(
        float(n) not in seconds
        for n in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)[ -]seconds?\b", clean, re.I)
    ):
        return ["gap"]
    if any(float(n) not in laps for n in re.findall(r"\blap (\d+)\b", clean, re.I)):
        return ["lap"]
    if re.search(
        r"(?:^|[.!?] )[A-Z][a-z]+(?:'s|’s)? (?:was chasing|was ahead|was behind|chased|gained|finished|reached|moved|trailed|closed|led)\b",
        re.sub(
            r"\b(?:He|It|That|The|There|Pace|This|Who|Nothing|What|Everything|Nobody)\b", "x", clean
        ),
    ):
        return ["unknown_name"]
    if v.get("target_rank") == 10:
        clean = re.sub(r"\btop[ -]10\b", "top ten", clean, flags=re.I)
    if any(float(n) not in numbers for n in re.findall(r"\d+(?:\.\d+)?", clean)):
        return ["unprovided_number"]
    if re.search(r"\b[A-Z][a-z]{2,}\b", re.sub(r"(^|\. )[A-Z]\w*", "", clean)):
        return ["unknown_name"]
    return []
