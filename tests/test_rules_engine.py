from compcoparison.models import (
    BonusRule,
    CommissionTier,
    CommissionType,
    DrawRule,
    StandardPlan,
)
from compcoparison.rules import calculate_plan_earnings


def test_marginal_tiered_commission_with_recoverable_draw():
    plan = StandardPlan(
        plan_name="Standard Producer Plan",
        role_family="Producer",
        revenue_basis="individual_collections",
        commission_type=CommissionType.MARGINAL_TIERED,
        tiers=(
            CommissionTier(0, 500_000, 0.35),
            CommissionTier(500_000, 1_000_000, 0.40),
            CommissionTier(1_000_000, None, 0.45),
        ),
        draw=DrawRule(type="recoverable", monthly_amount=8_000),
    )

    assert calculate_plan_earnings(plan, 850_000) == 315_000


def test_non_recoverable_draw_and_bonus_are_separate_formula_components():
    plan = StandardPlan(
        plan_name="BD Plan",
        role_family="Business Development",
        revenue_basis="contract_revenue",
        commission_type=CommissionType.FLAT,
        flat_rate=0.20,
        draw=DrawRule(type="non_recoverable", monthly_amount=5_000),
        bonuses=(BonusRule(name="Stretch", threshold=500_000, rate=0.05),),
    )

    assert calculate_plan_earnings(plan, 600_000) == 185_000


def test_retroactive_tiered_commission_uses_reached_tier_rate():
    plan = StandardPlan(
        plan_name="Retro Plan",
        role_family="Producer",
        revenue_basis="collections",
        commission_type=CommissionType.RETROACTIVE_TIERED,
        tiers=(
            CommissionTier(0, 500_000, 0.30),
            CommissionTier(500_000, None, 0.40),
        ),
    )

    assert calculate_plan_earnings(plan, 600_000) == 240_000
