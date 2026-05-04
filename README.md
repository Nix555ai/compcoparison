# Compensation Comparison Engine

A rules-first compensation due diligence prototype for comparing target-company
compensation plans against a standard internal plan library. AI is treated as an
intake and interpretation assistant, while deterministic formulas remain the
source of truth for earnings, deltas, and reportable outputs.

## Architecture

The prototype has three intentionally separate layers:

1. **Standard Plan Layer** — approved internal plans expressed as structured
   compensation objects with flat, marginal tiered, retroactive tiered, draw,
   bonus, and override support.
2. **Target Company Intake Layer** — messy target-company inputs, including AI
   extraction contracts, plan-noise records, revenue records, and human-reviewed
   target compensation plans.
3. **Comparison Engine Layer** — deterministic employee-level and role-level
   comparison outputs that separate target actuals, normalized target earnings,
   projected internal earnings, deltas, confidence, and narrative explanation.

## Key Design Principle

**AI interprets the mess. Formulas calculate the money. Humans approve
assumptions.**

The `compcoparison.ai_intake` module validates AI-assisted extraction payloads
and marks them as not calculation-ready. The calculation engine only accepts
approved `StandardPlan` and `TargetCompensationPlan` objects.

## Supported Deterministic Formula Features

- Flat commission rates
- Marginal tiered commissions
- Retroactive tiered commissions
- Recoverable draws
- Non-recoverable draws
- Guarantees
- Threshold bonuses
- Manager/team overrides
- Split revenue credits
- Plan-noise handling for discretionary or non-recurring items
- Confidence scoring based on role mapping, interpretation quality, exceptions,
  revenue completeness, and noise

## Example

```python
from compcoparison import ComparisonEngine, CommissionTier, DrawRule, Employee, StandardPlan
from compcoparison.models import CommissionType, ConfidenceLevel, RevenueRecord, TargetCompensationPlan

internal_plan = StandardPlan(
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

engine = ComparisonEngine({"Producer": internal_plan})
```

## Build Phases Represented

This repository implements the backbone for Phase 1 and Phase 2:

- A structured internal plan library model
- Target plan and revenue input models
- A rules engine for formulas
- Employee-level comparisons
- Role-level summaries
- AI intake contracts that flag unknowns and require human review

Future app layers can add FastAPI endpoints, React/Next.js review screens,
PostgreSQL persistence, file storage, and report exports on top of these domain
objects.

## Development

```bash
python -m pytest
```
