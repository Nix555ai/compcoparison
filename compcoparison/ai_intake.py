"""AI intake contracts for messy compensation plan interpretation.

This module defines the structured output expected from an AI assistant. The
engine does not calculate from these objects directly; a human reviewer must
promote them into approved plan models first.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .models import PlanInterpretation


REQUIRED_INTERPRETATION_FIELDS = {
    "employee_id",
    "target_role",
    "comp_plan_summary",
    "known_variables",
    "unknowns",
    "confidence",
}


def validate_interpretation_payload(payload: dict[str, Any]) -> PlanInterpretation:
    """Validate and convert an AI extraction payload into a typed contract."""

    missing = REQUIRED_INTERPRETATION_FIELDS - payload.keys()
    if missing:
        raise ValueError(f"AI interpretation payload missing fields: {sorted(missing)}")

    confidence = float(payload["confidence"])
    if confidence < 0 or confidence > 1:
        raise ValueError("confidence must be between 0 and 1")

    return PlanInterpretation(
        employee_id=str(payload["employee_id"]),
        target_role=str(payload["target_role"]),
        comp_plan_summary=str(payload["comp_plan_summary"]),
        known_variables=dict(payload["known_variables"]),
        unknowns=tuple(str(item) for item in payload["unknowns"]),
        confidence=confidence,
    )


def interpretation_to_review_packet(interpretation: PlanInterpretation) -> dict[str, Any]:
    """Create a human-review packet that makes unknowns explicit."""

    packet = asdict(interpretation)
    packet["review_required"] = bool(interpretation.unknowns) or interpretation.confidence < 0.9
    packet["calculation_allowed"] = False
    packet["review_note"] = (
        "Convert this interpretation into an approved TargetCompensationPlan before running calculations."
    )
    return packet
