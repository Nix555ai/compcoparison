"""Deterministic compensation formulas.

No AI output is accepted here. Callers must pass approved plan objects and
explicit revenue values so calculations remain reproducible and auditable.
"""

from __future__ import annotations

from .models import (
    BonusRule,
    CommissionTier,
    CommissionType,
    DrawRule,
    Money,
    OverrideRule,
    Rate,
    StandardPlan,
    TargetCompensationPlan,
)


def calculate_flat_commission(revenue: Money, rate: Rate | None) -> Money:
    """Calculate a flat commission and require an explicit rate."""

    if rate is None:
        raise ValueError("flat commission plans require flat_rate")
    return revenue * rate


def calculate_marginal_tiered_commission(
    revenue: Money, tiers: tuple[CommissionTier, ...]
) -> Money:
    """Calculate marginal tiered commission.

    Example: with 35% from 0-500k and 40% above 500k, only the dollars above
    500k receive 40%.
    """

    if not tiers:
        raise ValueError("tiered commission plans require at least one tier")

    total = 0.0
    for tier in sorted(tiers, key=lambda item: item.lower_bound):
        if revenue <= tier.lower_bound:
            continue
        upper = revenue if tier.upper_bound is None else min(revenue, tier.upper_bound)
        taxable_amount = max(0.0, upper - tier.lower_bound)
        total += taxable_amount * tier.rate
    return total


def calculate_retroactive_tiered_commission(
    revenue: Money, tiers: tuple[CommissionTier, ...]
) -> Money:
    """Calculate retroactive tiered commission using the reached tier rate."""

    if not tiers:
        raise ValueError("tiered commission plans require at least one tier")

    applicable = None
    for tier in sorted(tiers, key=lambda item: item.lower_bound):
        if tier.contains(revenue):
            applicable = tier
            break
    if applicable is None:
        raise ValueError(f"no tier applies to revenue {revenue}")
    return revenue * applicable.rate


def apply_draw(gross_formula_comp: Money, draw: DrawRule) -> Money:
    """Apply draw, salary, or guarantee economics to formula compensation.

    Recoverable draw means the employee receives at least the draw but formula
    commission above the draw is paid when earned. Non-recoverable draw is added
    to commission. Guarantee floors total earnings at the guarantee amount.
    """

    if draw.type == "none":
        return gross_formula_comp
    if draw.type == "recoverable":
        return max(gross_formula_comp, draw.annual_amount)
    if draw.type == "non_recoverable":
        return gross_formula_comp + draw.annual_amount
    if draw.type == "guarantee":
        return max(gross_formula_comp, draw.annual_amount)
    raise ValueError(f"unsupported draw type: {draw.type}")


def calculate_bonus(revenue: Money, commission: Money, bonus: BonusRule) -> Money:
    """Calculate a threshold bonus against revenue or commission basis."""

    basis_value = revenue if bonus.basis == "revenue" else commission
    if basis_value <= bonus.threshold:
        return 0.0
    bonus_basis = basis_value - bonus.threshold if bonus.above_threshold_only else basis_value
    return bonus_basis * bonus.rate


def calculate_overrides(team_revenue: Money, team_commission: Money, rules: tuple[OverrideRule, ...]) -> Money:
    """Calculate manager or team overrides from approved team basis values."""

    total = 0.0
    for rule in rules:
        basis_value = team_revenue if rule.basis == "team_revenue" else team_commission
        total += basis_value * rule.rate
    return total


def calculate_plan_earnings(
    plan: StandardPlan | TargetCompensationPlan,
    revenue: Money,
    *,
    team_revenue: Money = 0.0,
    team_commission: Money = 0.0,
) -> Money:
    """Calculate total plan earnings with deterministic formulas only."""

    commission_type = plan.commission_type
    if commission_type == CommissionType.FLAT:
        commission = calculate_flat_commission(revenue, plan.flat_rate)
    elif commission_type == CommissionType.MARGINAL_TIERED:
        commission = calculate_marginal_tiered_commission(revenue, plan.tiers)
    elif commission_type == CommissionType.RETROACTIVE_TIERED:
        commission = calculate_retroactive_tiered_commission(revenue, plan.tiers)
    elif commission_type == CommissionType.DISCRETIONARY:
        commission = 0.0
    else:
        raise ValueError(f"unsupported commission type: {commission_type}")

    draw = plan.draw if isinstance(plan, StandardPlan) else plan.base_or_draw
    formula_comp = apply_draw(commission, draw)
    bonuses = sum(calculate_bonus(revenue, commission, bonus) for bonus in _bonuses(plan))
    overrides = calculate_overrides(team_revenue, team_commission, _overrides(plan))
    return formula_comp + bonuses + overrides


def _bonuses(plan: StandardPlan | TargetCompensationPlan) -> tuple[BonusRule, ...]:
    return plan.bonuses if isinstance(plan, StandardPlan) else plan.bonus_rules


def _overrides(plan: StandardPlan | TargetCompensationPlan) -> tuple[OverrideRule, ...]:
    return plan.override_rules
