"""Input-owned commentary briefs. Style never grants authority for a new fact."""

from __future__ import annotations

from dataclasses import dataclass

from irswitch.events.commentary_microplan import Microplan
from irswitch.events.director_memory import BATTLES, POSITIONS

DELIVERY = {
    "A": "Prioritize clarity and exact results.",
    "B": "Prefer a short, natural update for a live audience.",
    "C": "Choose the strongest opening and rhythm for live racing.",
}
SYSTEM = (
    "English GT4 broadcast. The Director has selected the story and computed every relationship. "
    "Say only the required facts with names, roles, numbers and units intact. "
    "No additional claims, causes, predictions, motives or race leadership. "
    "One natural spoken sentence, maximum 24 words. Say each fact once. Return only the line."
)


def _short_gain(subject: str, target: str, gain: float, gap: float) -> tuple[str, ...]:
    """Use strict bounds for a gain and a gap instead of reading two long decimals."""
    gain_ms, gap_ms = round(gain * 1000), round(gap * 1000)
    # Keep exact figures for short calls. Only replace two full sets of
    # thousandths, and only when both bounds follow from the measurements.
    if not (200 < gain_ms < 1000 and 0 < gap_ms < 1000 and gain_ms % 10 and gap_ms % 10):
        return ()
    tenths = gain_ms // 100
    words = ("two", "three", "four", "five", "six", "seven", "eight", "nine")
    amount = f"over {words[tenths - 2]} tenths"
    limit = "half a second" if gap < 0.5 else "a second"
    return (
        f"{subject} gains {amount}, now within {limit} of {target}.",
        f"{subject} is within {limit} of {target} after gaining {amount}.",
    )


@dataclass(frozen=True)
class Brief:
    profile: str
    variants: tuple[str, ...]

    def prompt(self, recent: tuple[str, ...] = ()) -> str:
        # Use history only to rank current, independently verified alternatives.
        # Never pass an old name, time or gap back to the model as evidence.
        def opening(line: str) -> tuple[str, ...]:
            return tuple(line.casefold().split()[:3])

        used = {opening(line) for line in recent}
        lines = list(dict.fromkeys(self.variants))
        fresh = [line for line in lines if opening(line) not in used]

        # A fractional second takes several spoken words even with one token.
        def speech_cost(line: str) -> tuple[int, int]:
            return (len(line.split()) + sum(c.isdigit() for c in line), len(line))

        options = sorted(fresh or lines, key=speech_cost)[:3]
        return (
            "Required facts in verified calls. Choose one line as written. "
            "Prefer concise delivery. Return just the line.\n"
            + "\n".join(options)
            + "\nDelivery: "
            + DELIVERY[self.profile]
            + "\nPreserve the exact numeric notation, units and driver names. No extra context."
        )

    def accepts(self, text: str) -> bool:
        return len(text.split()) <= 24 and any(
            text.casefold() == line.casefold() for line in self.variants
        )


def build_brief(plan: Microplan) -> Brief:
    kind = plan.beat_id
    fields = dict(plan.input_fields)
    subject = plan.subject
    choices = plan.allowed
    profile = "B"
    if kind in POSITIONS or kind in {
        "FINISH",
        "INCIDENT",
        "INCIDENT_AFTERMATH",
        "SESSION_FLAG",
        "FIELD_FACT",
        "FINAL_LAP",
    }:
        profile = "A"
        choices = choices[:1]
        if kind == "INCIDENT" and fields.get("incident_points_added") == 1:
            total = fields["incident_points_total"]
            choices = (f"{subject} has gained one incident point, bringing the total to {total}.",)
        elif kind in POSITIONS:
            verb = "climbs" if kind == "POSITION_GAINED" else "slips"
            choices = (
                f"{subject} {verb} from P{fields['old_position']} to P{fields['new_position']}.",
                *choices,
            )
        elif kind == "FIELD_FACT" and "current_position" in fields and "lap_number" in fields:
            choices += (
                f"Lap {fields['lap_number']}, {subject} runs P{fields['current_position']}.",
            )
        elif (
            kind == "INCIDENT_AFTERMATH"
            and fields.get("aftermath_state") == "rolling"
            and "incident_points_total" not in fields
        ):
            choices += (f"After the incident, {subject} is moving.",)
    elif kind in BATTLES:
        profile = "C"
        target = plan.actors[1][1]
        if kind == "HUNTING" and "gap_reduction_seconds" in fields:
            gain = f"{float(fields['gap_reduction_seconds']):.3f}".rstrip("0").rstrip(".")
            gap = f"{float(fields['gap_seconds']):.3f}".rstrip("0").rstrip(".")
            choices = _short_gain(subject, target, float(gain), float(gap)) or (
                f"{subject} has cut the gap to {target} by {gain} seconds and is now {gap} seconds behind.",
                f"{subject} is now {gap} seconds behind {target} after closing by {gain} seconds.",
                f"{subject} has gained {gain} seconds on {target}, narrowing the gap to {gap} seconds.",
            )
        elif kind == "HUNTING" and "gap_seconds" in fields:
            gap = f"{float(fields['gap_seconds']):.3f}".rstrip("0").rstrip(".")
            choices += (f"Now {gap} seconds behind, {subject} is closing on {target}.",)
            choices += tuple(
                f"{subject} is closing {direction} {target}, {link} {qualifier}{gap} seconds."
                for direction in ("on", "in on")
                for link in (
                    "with a gap of",
                    "and the gap is",
                    "with the gap at",
                    "with the gap now at",
                )
                for qualifier in ("", "just ")
            )
        elif kind in {"APPROACH", "HUNTING"}:
            choices += (f"{subject} is closing in on {target}.",)
            if kind == "HUNTING":
                choices += (f"{subject} gains on {target}.", f"{subject} is catching {target}.")
        elif kind == "HUNTED":
            choices += (
                f"{target} is putting pressure on {subject}.",
                f"{target} is putting {subject} under pressure.",
                f"{subject} is feeling the pressure from {target}.",
            )
        elif kind == "SIDE_BY_SIDE":
            choices += (
                f"{subject} and {target} are side by side.",
                f"{target} and {subject} are side by side.",
                f"{subject} and {target} are running side by side.",
            )
    elif kind == "LAP_COMPLETE" and "delta_to_best_seconds" in fields:
        delta = fields["delta_to_best_seconds"]
        direction = "quicker" if " quicker " in plan.facts[-1][1] else "slower"
        lap = fields["lap_time"]
        choices = (
            f"{subject} completes a lap in {lap}, {delta} seconds {direction} than the previous best.",
            f"{subject} clocks {lap}, {delta} seconds {direction} than the previous best.",
            f"{lap} for {subject}, {delta} seconds {direction} than the previous best.",
        )
    return Brief(profile, choices)
