"""Domain models for compensation diligence comparisons.

The models intentionally separate AI-assisted interpretation artifacts from the
formula objects used by the deterministic calculation engine. Intake can remain
messy while approved plans become auditable, structured inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

Money = float
Rate = float


class ConfidenceLevel(str, Enum):
    """Human-readable confidence levels for comparison outputs."""

    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class CommissionType(str, Enum):
    """Supported deterministic commission formula families."""

    FLAT = "flat"
    MARGINAL_TIERED = "marginal_tiered"
    RETROACTIVE_TIERED = "retroactive_tiered"
    DISCRETIONARY = "discretionary"


@dataclass(frozen=True)
class Company:
    """Target company and deal context."""

    name: str
    acquisition_project: str
    revenue_basis: str
    fiscal_year: int
    notes: str = ""


@dataclass(frozen=True)
class Employee:
    """Target-company employee with an approved or suggested role mapping."""

    employee_id: str
    name: str
    current_title: str
    target_function: str
    mapped_internal_role: str
    mapping_confidence: ConfidenceLevel
    manager_id: str | None = None
    team: str | None = None
    notes: str = ""


@dataclass(frozen=True)
class RevenueRecord:
    """Revenue credit used for target actuals or internal-plan simulation."""

    employee_id: str
    amount: Money
    revenue_type: str
    period: str
    split_percent: Rate = 1.0
    client_owner: str | None = None
    candidate_owner: str | None = None
    team_credit: Money = 0.0

    @property
    def credited_amount(self) -> Money:
        """Return the employee-level credited revenue after split percentage."""

        return self.amount * self.split_percent


@dataclass(frozen=True)
class CommissionTier:
    """A commission breakpoint.

    ``upper_bound`` is inclusive for readability and ``None`` means no cap.
    """

    lower_bound: Money
    upper_bound: Money | None
    rate: Rate

    def contains(self, revenue: Money) -> bool:
        """Return whether a revenue amount falls within this tier."""

        if revenue < self.lower_bound:
            return False
        return self.upper_bound is None or revenue <= self.upper_bound


@dataclass(frozen=True)
class DrawRule:
    """Draw, salary, or guarantee treatment."""

    type: Literal["none", "recoverable", "non_recoverable", "guarantee"] = "none"
    monthly_amount: Money = 0.0
    months: int = 12

    @property
    def annual_amount(self) -> Money:
        """Return total draw or guarantee amount for the modeled period."""

        return self.monthly_amount * self.months


@dataclass(frozen=True)
class BonusRule:
    """Threshold bonus calculated by the deterministic engine."""

    name: str
    threshold: Money
    rate: Rate
    basis: Literal["revenue", "commission"] = "revenue"
    above_threshold_only: bool = True


@dataclass(frozen=True)
class OverrideRule:
    """Manager/team override compensation rule."""

    name: str
    rate: Rate
    basis: Literal["team_revenue", "team_commission"] = "team_revenue"


@dataclass(frozen=True)
class StandardPlan:
    """Approved internal compensation plan used as a source of truth."""

    plan_name: str
    role_family: str
    revenue_basis: str
    commission_type: CommissionType
    flat_rate: Rate | None = None
    tiers: tuple[CommissionTier, ...] = ()
    draw: DrawRule = field(default_factory=DrawRule)
    bonuses: tuple[BonusRule, ...] = ()
    override_rules: tuple[OverrideRule, ...] = ()
    notes: str = ""


@dataclass(frozen=True)
class TargetCompensationPlan:
    """Structured target-company plan after AI extraction and human review."""

    employee_id: str
    plan_name: str
    base_or_draw: DrawRule
    commission_type: CommissionType
    flat_rate: Rate | None = None
    tiers: tuple[CommissionTier, ...] = ()
    bonus_rules: tuple[BonusRule, ...] = ()
    override_rules: tuple[OverrideRule, ...] = ()
    exceptions: tuple[str, ...] = ()
    interpretation_confidence: float = 1.0


@dataclass(frozen=True)
class PlanNoise:
    """Non-formula compensation item that should be modeled separately."""

    employee_id: str
    noise_type: str
    amount: Money
    treatment: Literal["exclude_recurring", "include_economic", "scenario_only"]
    explanation: str


@dataclass(frozen=True)
class PlanInterpretation:
    """AI-assisted extraction payload pending human review.

    This object is not used as calculation truth until converted into a
    ``TargetCompensationPlan`` or ``StandardPlan`` by a reviewer.
    """

    employee_id: str
    target_role: str
    comp_plan_summary: str
    known_variables: dict[str, Any]
    unknowns: tuple[str, ...]
    confidence: float


@dataclass(frozen=True)
class ComparisonResult:
    """Employee-level comparison output."""

    employee_id: str
    employee_name: str
    target_role: str
    mapped_internal_role: str
    actual_revenue: Money
    actual_target_earnings: Money
    normalized_target_earnings: Money
    projected_internal_earnings: Money
    delta: Money
    better_or_worse: Literal["Better under our plan", "Worse under our plan", "Neutral"]
    confidence: ConfidenceLevel
    explanation: str


@dataclass(frozen=True)
class InternalPlanSimulation:
    """Persistable simulation record for reporting and audit."""

    employee_id: str
    internal_plan: str
    revenue_basis: str
    simulated_earnings: Money
    delta_vs_actual: Money
    better_or_worse: str
    explanation: str
