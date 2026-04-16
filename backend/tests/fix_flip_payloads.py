"""Fix-and-Flip reference deals for parity testing.

Two deals exercise different formula paths:
- brooklyn: LTC-constrained (base_costs × 80% < ARV × 75%), 24-month hold, IO
- phillyrowhouse: LTV-constrained (base_costs × 85% > ARV × 70%), 12-month hold,
  different partnership split

The Brooklyn fixture re-exports from the existing engine regression suite.
Philly Rowhouse is synthetic — parity asserts Excel formulas == engine output,
so the engine is the source of truth.
"""
from __future__ import annotations

from app.models.proforma import (
    FixAndFlipInputs,
    FixFlipBudgetItem,
    FixFlipFinancing,
    FixFlipPartnership,
    FixFlipPropertyInfo,
    FixFlipTiming,
)

from tests.test_fix_and_flip import get_brooklyn_inputs  # noqa: F401 — re-exported


def get_philly_rowhouse_inputs() -> FixAndFlipInputs:
    """Synthetic LTV-constrained flip — smaller deal, shorter hold, different splits.

    Tuned so LTV binds the loan (aggressive LTC vs. tight LTV relative to purchase
    and ARV), exercising the LTV branch of the MIN formula in the Excel workbook.
    """
    return FixAndFlipInputs(
        property_info=FixFlipPropertyInfo(
            name="Philly Rowhouse",
            address="1234 N 5th St",
            city="Philadelphia",
            state="PA",
            zip_code="19122",
            year_built=1920,
            sf=1800.0,
            lot_size=1200.0,
            beds=3,
            baths=2,
            garage=0,
        ),
        timing=FixFlipTiming(
            start_date="2026-05-01",
            hold_months=12,
            purchase_month=0,
            construction_start_month=2,
            construction_end_month=8,
            marketing_period_months=2,
            sale_month=12,
        ),
        purchase_price=325_000.0,
        arv_per_sf=300.0,
        closing_cost_percent=0.03,
        acquisition_fee_percent=0.015,
        selling_cost_percent=0.06,
        budget_items=[
            FixFlipBudgetItem(name="Permits", total=8_000, start_month=0, end_month=2),
            FixFlipBudgetItem(name="Demolition", total=15_000, start_month=1, end_month=2),
            FixFlipBudgetItem(name="Construction", total=120_000, start_month=2, end_month=8),
            FixFlipBudgetItem(name="Finishes", total=25_000, start_month=6, end_month=9),
            FixFlipBudgetItem(name="Insurance & Taxes", total=6_000, start_month=0, end_month=12),
            FixFlipBudgetItem(name="Utilities", total=2_500, start_month=2, end_month=10),
            FixFlipBudgetItem(name="Marketing", total=1_500, start_month=9, end_month=12),
        ],
        financing=FixFlipFinancing(
            ltc_percent=0.85,
            ltv_percent=0.65,
            interest_rate=0.105,
            loan_fees_percent=0.015,
            interest_only=True,
            loan_fund_month=0,
            loan_payoff_month=12,
        ),
        partnership=FixFlipPartnership(
            sponsor_contribution_percent=0.20,
            sponsor_ownership_percent=0.50,
            lp_contribution_percent=0.80,
            lp_ownership_percent=0.50,
        ),
    )
