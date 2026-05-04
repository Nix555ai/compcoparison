"""Comparison engine that separates interpretation, calculation, and reporting."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .models import (
    ComparisonResult,
    ConfidenceLevel,
    Employee,
    Money,
    PlanNoise,
    RevenueRecord,
    StandardPlan,
    TargetCompensationPlan,
)
from .rules import calculate_plan_earnings


@dataclass(frozen=True)
class ComparisonEngine:
    """Run employee and role-level compensation comparisons."""

    internal_plans: dict[str, StandardPlan]

    def compare_employee(
        self,
        employee: Employee,
        target_plan: TargetCompensationPlan,
        revenue_records: list[RevenueRecord],
        *,
        plan_noise: list[PlanNoise] | None = None,
        team_revenue: Money = 0.0,
        team_commission: Money = 0.0,
    ) -> ComparisonResult:
        """Compare a target employee against the mapped internal plan."""

        if employee.mapped_internal_role not in self.internal_plans:
            raise KeyError(f"no internal plan configured for role {employee.mapped_internal_role}")

        revenue = sum(record.credited_amount for record in revenue_records if record.employee_id == employee.employee_id)
        target_actual = calculate_plan_earnings(
            target_plan,
            revenue,
            team_revenue=team_revenue,
            team_commission=team_commission,
        )
        recurring_noise, economic_noise = self._classify_noise(employee.employee_id, plan_noise or [])
        normalized_target = target_actual + economic_noise
        internal_plan = self.internal_plans[employee.mapped_internal_role]
        internal_earnings = calculate_plan_earnings(
            internal_plan,
            revenue,
            team_revenue=team_revenue,
            team_commission=team_commission,
        )
        delta = internal_earnings - normalized_target
        confidence = self._confidence(employee, target_plan, recurring_noise, revenue)
        return ComparisonResult(
            employee_id=employee.employee_id,
            employee_name=employee.name,
            target_role=employee.current_title,
            mapped_internal_role=employee.mapped_internal_role,
            actual_revenue=revenue,
            actual_target_earnings=target_actual,
            normalized_target_earnings=normalized_target,
            projected_internal_earnings=internal_earnings,
            delta=delta,
            better_or_worse=self._direction(delta),
            confidence=confidence,
            explanation=self._explain(employee, target_plan, internal_plan, delta, confidence, recurring_noise),
        )

    def summarize_by_role(self, results: list[ComparisonResult]) -> list[dict[str, Money | int | str]]:
        """Aggregate comparison results by mapped role family."""

        grouped: dict[str, dict[str, Money | int | str]] = defaultdict(
            lambda: {"role_family": "", "employees": 0, "actual_comp": 0.0, "our_plan_comp": 0.0, "delta": 0.0}
        )
        for result in results:
            row = grouped[result.mapped_internal_role]
            row["role_family"] = result.mapped_internal_role
            row["employees"] = int(row["employees"]) + 1
            row["actual_comp"] = float(row["actual_comp"]) + result.normalized_target_earnings
            row["our_plan_comp"] = float(row["our_plan_comp"]) + result.projected_internal_earnings
            row["delta"] = float(row["delta"]) + result.delta
        return list(grouped.values())

    @staticmethod
    def _classify_noise(employee_id: str, plan_noise: list[PlanNoise]) -> tuple[int, Money]:
        recurring_noise_count = 0
        economic_noise = 0.0
        for item in plan_noise:
            if item.employee_id != employee_id:
                continue
            if item.treatment == "include_economic":
                economic_noise += item.amount
            elif item.treatment in {"exclude_recurring", "scenario_only"}:
                recurring_noise_count += 1
        return recurring_noise_count, economic_noise

    @staticmethod
    def _confidence(
        employee: Employee,
        target_plan: TargetCompensationPlan,
        recurring_noise_count: int,
        revenue: Money,
    ) -> ConfidenceLevel:
        if revenue <= 0 or target_plan.interpretation_confidence < 0.55:
            return ConfidenceLevel.LOW
        if (
            employee.mapping_confidence == ConfidenceLevel.HIGH
            and target_plan.interpretation_confidence >= 0.85
            and not target_plan.exceptions
            and recurring_noise_count == 0
        ):
            return ConfidenceLevel.HIGH
        if target_plan.interpretation_confidence >= 0.65:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW

    @staticmethod
    def _direction(delta: Money) -> str:
        if delta > 0:
            return "Better under our plan"
        if delta < 0:
            return "Worse under our plan"
        return "Neutral"

    @staticmethod
    def _explain(
        employee: Employee,
        target_plan: TargetCompensationPlan,
        internal_plan: StandardPlan,
        delta: Money,
        confidence: ConfidenceLevel,
        recurring_noise_count: int,
    ) -> str:
        direction = "higher" if delta > 0 else "lower" if delta < 0 else "equal"
        noise_sentence = (
            f" {recurring_noise_count} non-recurring or scenario-only noise item(s) were excluded."
            if recurring_noise_count
            else ""
        )
        return (
            f"{employee.name} was mapped from {employee.current_title} to {internal_plan.role_family}. "
            f"The approved target plan '{target_plan.plan_name}' was compared with "
            f"'{internal_plan.plan_name}', producing {direction} projected earnings under our plan. "
            f"Confidence is {confidence.value}." + noise_sentence
        )
