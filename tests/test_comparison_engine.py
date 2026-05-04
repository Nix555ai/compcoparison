from compcoparison.engine import ComparisonEngine
from compcoparison.models import (
    CommissionTier,
    CommissionType,
    ConfidenceLevel,
    DrawRule,
    Employee,
    PlanNoise,
    RevenueRecord,
    StandardPlan,
    TargetCompensationPlan,
)


def _internal_plan():
    return StandardPlan(
        plan_name="KBIC Producer Plan",
        role_family="Producer",
        revenue_basis="individual_collections",
        commission_type=CommissionType.MARGINAL_TIERED,
        tiers=(
            CommissionTier(0, 500_000, 0.35),
            CommissionTier(500_000, None, 0.40),
        ),
        draw=DrawRule(type="recoverable", monthly_amount=8_000),
    )


def test_compare_employee_separates_actual_normalized_projected_and_delta():
    employee = Employee(
        employee_id="e-1",
        name="Jane Smith",
        current_title="Senior Recruiter",
        target_function="Direct revenue producer",
        mapped_internal_role="Producer",
        mapping_confidence=ConfidenceLevel.HIGH,
    )
    target_plan = TargetCompensationPlan(
        employee_id="e-1",
        plan_name="Target Producer Plan",
        base_or_draw=DrawRule(type="recoverable", monthly_amount=10_000),
        commission_type=CommissionType.FLAT,
        flat_rate=0.40,
        interpretation_confidence=0.90,
    )
    records = [RevenueRecord(employee_id="e-1", amount=850_000, revenue_type="collections", period="2026")]
    engine = ComparisonEngine({"Producer": _internal_plan()})

    result = engine.compare_employee(employee, target_plan, records)

    assert result.actual_target_earnings == 340_000
    assert result.normalized_target_earnings == 340_000
    assert result.projected_internal_earnings == 315_000
    assert result.delta == -25_000
    assert result.better_or_worse == "Worse under our plan"
    assert result.confidence == ConfidenceLevel.HIGH


def test_plan_noise_can_normalize_economic_comp_and_lower_confidence():
    employee = Employee(
        employee_id="e-2",
        name="Bob Jones",
        current_title="Practice Lead",
        target_function="Producer manager hybrid",
        mapped_internal_role="Producer",
        mapping_confidence=ConfidenceLevel.MEDIUM,
    )
    target_plan = TargetCompensationPlan(
        employee_id="e-2",
        plan_name="Verbal Hybrid Plan",
        base_or_draw=DrawRule(type="none"),
        commission_type=CommissionType.FLAT,
        flat_rate=0.30,
        exceptions=("Discretionary annual bonus",),
        interpretation_confidence=0.70,
    )
    records = [RevenueRecord(employee_id="e-2", amount=500_000, revenue_type="billings", period="2026")]
    noise = [
        PlanNoise(
            employee_id="e-2",
            noise_type="forgiven_draw",
            amount=25_000,
            treatment="include_economic",
            explanation="Recoverable draw was forgiven and should be treated as economic comp.",
        ),
        PlanNoise(
            employee_id="e-2",
            noise_type="retention_payment",
            amount=50_000,
            treatment="exclude_recurring",
            explanation="One-time stay payment excluded from recurring comparison.",
        ),
    ]
    engine = ComparisonEngine({"Producer": _internal_plan()})

    result = engine.compare_employee(employee, target_plan, records, plan_noise=noise)

    assert result.actual_target_earnings == 150_000
    assert result.normalized_target_earnings == 175_000
    assert result.confidence == ConfidenceLevel.MEDIUM
    assert "1 non-recurring" in result.explanation


def test_summarize_by_role_aggregates_results():
    employee = Employee(
        employee_id="e-1",
        name="Jane Smith",
        current_title="Senior Recruiter",
        target_function="Direct revenue producer",
        mapped_internal_role="Producer",
        mapping_confidence=ConfidenceLevel.HIGH,
    )
    target_plan = TargetCompensationPlan(
        employee_id="e-1",
        plan_name="Target Producer Plan",
        base_or_draw=DrawRule(type="none"),
        commission_type=CommissionType.FLAT,
        flat_rate=0.40,
        interpretation_confidence=0.95,
    )
    engine = ComparisonEngine({"Producer": _internal_plan()})
    result = engine.compare_employee(
        employee,
        target_plan,
        [RevenueRecord(employee_id="e-1", amount=500_000, revenue_type="collections", period="2026")],
    )

    summary = engine.summarize_by_role([result])

    assert summary == [
        {
            "role_family": "Producer",
            "employees": 1,
            "actual_comp": 200_000,
            "our_plan_comp": 175_000,
            "delta": -25_000,
        }
    ]
