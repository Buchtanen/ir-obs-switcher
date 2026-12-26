"""Input-owned commentary briefs. Style never grants authority for a new fact."""

from __future__ import annotations

from dataclasses import dataclass

from irswitch.events.commentary_microplan import Microplan
from irswitch.events.director_memory import BATTLES, POSITIONS

DELIVERY = {
    "A": "Keep the exact facts and their order. Minimal copy editing only.",
    "B": "Paraphrase in natural broadcast English. Keep the order of the required facts. Use straightforward language, no imagery.",
    "C": "Choose the strongest opening and rhythm. Use lively idiomatic broadcast English. No metaphors.",
}
SYSTEM = (
    "English GT4 broadcast. The Director has selected the story and computed every relationship. "
    "Say only the required facts with names, roles, numbers and units intact. "
    "No additional claims, causes, predictions, motives or race leadership. "
    "One natural spoken sentence, maximum 24 words. Say each fact once. Return only the line."
)


@dataclass(frozen=True)
class Brief:
    profile: str
    variants: tuple[str, ...]

    def prompt(self) -> str:
        return (
            "Required facts and reference: "
            + self.variants[0]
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
    elif kind in BATTLES:
        profile = "C"
        target = plan.actors[1][1]
        if kind == "HUNTING" and "gap_reduction_seconds" in fields:
            gain = f"{float(fields['gap_reduction_seconds']):.3f}".rstrip("0").rstrip(".")
            gap = f"{float(fields['gap_seconds']):.3f}".rstrip("0").rstrip(".")
            choices = (
                f"{subject} has cut the gap to {target} by {gain} seconds and is now {gap} seconds behind.",
                f"{subject} is now {gap} seconds behind {target} after closing by {gain} seconds.",
                f"{subject} has gained {gain} seconds on {target}, narrowing the gap to {gap} seconds.",
            )
        elif kind == "HUNTING" and "gap_seconds" in fields:
            gap = f"{float(fields['gap_seconds']):.3f}".rstrip("0").rstrip(".")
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
        )
    return Brief(profile, choices)
