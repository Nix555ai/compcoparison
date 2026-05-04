import pytest

from compcoparison.ai_intake import interpretation_to_review_packet, validate_interpretation_payload


def test_ai_interpretation_payload_requires_human_review_before_calculation():
    interpretation = validate_interpretation_payload(
        {
            "employee_id": "e-1",
            "target_role": "Senior Recruiter",
            "comp_plan_summary": "40% on collections after recoverable draw.",
            "known_variables": {"commission_rate": 0.40},
            "unknowns": ["Whether split fees are gross or net."],
            "confidence": 0.78,
        }
    )

    packet = interpretation_to_review_packet(interpretation)

    assert packet["review_required"] is True
    assert packet["calculation_allowed"] is False


def test_ai_interpretation_payload_validates_confidence_bounds():
    with pytest.raises(ValueError, match="confidence"):
        validate_interpretation_payload(
            {
                "employee_id": "e-1",
                "target_role": "Senior Recruiter",
                "comp_plan_summary": "Unknown.",
                "known_variables": {},
                "unknowns": [],
                "confidence": 1.5,
            }
        )
