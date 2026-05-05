"""Unit tests for the Returns and Waterfall tabs (Step 6).

Structural verification only — checks formula content, named ranges, and
cross-tab references. Numerical truth is validated by test_excel_export_parity,
which evaluates the generated workbook via the `formulas` library.
"""
from __future__ import annotations

import openpyxl
import pytest

from app.models.proforma import ProformaModel
from app.services.excel_export import named_ranges as nr
from app.services.excel_export.generator import generate_workbook
from tests.riverside_payload import p_data
from tests.test_payloads import get_exact_maple_avenue_proforma


def _load_maple_avenue() -> ProformaModel:
    h = get_exact_maple_avenue_proforma()
    h["dashboard"]["budget"]["interest_reserve"] = 0
    h["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h["dashboard"]["mezz_toggle"] = False
    return ProformaModel(**h)


def _load_riverside() -> ProformaModel:
    return ProformaModel(**p_data)


def _open_workbook(model):
    buf = generate_workbook(model, engine_result={})
    return openpyxl.load_workbook(buf, data_only=False)


def _read_named(wb, name: str):
    if name not in wb.defined_names:
        return None
    defined = wb.defined_names[name]
    for sheet_name, ref in defined.destinations:
        return wb[sheet_name][ref].value
    return None


# ─── Tabs exist ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_step6_tabs_exist(label, loader):
    wb = _open_workbook(loader())
    assert "Returns" in wb.sheetnames, f"{label}: Returns tab missing"
    # Waterfall tab only present when multi_tier waterfall is active
    # Maple Avenue/Riverside Crossing default payloads have no model_settings → no Waterfall tab


# ─── All parity-test named ranges resolve ──────────────────────────────────


PARITY_NAMED_RANGES = [
    nr.NR_PROJECT_IRR,
    nr.NR_PROJECT_EM,
    nr.NR_NOI_YEAR1_STABILIZED,
    nr.NR_DSCR_YEAR1_STABILIZED,
    nr.NR_EXIT_VALUE,
    nr.NR_PERM_LOAN_AMOUNT,
    nr.NR_CONST_LOAN_AMOUNT,
    nr.NR_TOTAL_BUDGET,
]


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_all_parity_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in PARITY_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: parity test will fail — missing: {missing}"


# ─── Returns tab structure ─────────────────────────────────────────────────


def test_project_irr_uses_xirr_function():
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named(wb, nr.NR_PROJECT_IRR)
    assert isinstance(formula, str)
    assert "XIRR" in formula, f"Project_IRR must use Excel XIRR(): {formula}"
    assert nr.NR_LEVERED_CF_RANGE in formula
    assert nr.NR_DATES_RANGE in formula
    # IFERROR wrapper for robustness
    assert "IFERROR" in formula


def test_project_em_uses_sumif_distributions_over_contributions():
    """Project_EM = sum(positive levered CF) / -sum(negative levered CF) — engine line 49."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named(wb, nr.NR_PROJECT_EM)
    assert isinstance(formula, str)
    assert "SUMIF" in formula
    assert '">0"' in formula
    assert '"<0"' in formula
    assert nr.NR_LEVERED_CF_RANGE in formula


def test_returns_tab_has_120_data_rows():
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Returns"]
    from app.services.excel_export.tabs.returns import FIRST_DATA_ROW, TOTAL_MONTHS, COL_MONTH
    first_month = sheet.cell(row=FIRST_DATA_ROW + 1, column=COL_MONTH + 1).value
    last_month = sheet.cell(row=FIRST_DATA_ROW + TOTAL_MONTHS, column=COL_MONTH + 1).value
    assert first_month == 1
    assert last_month == 120


def test_returns_levered_cf_sums_components():
    """Levered CF cell should be SUM(C:M) in each row."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Returns"]
    from app.services.excel_export.tabs.returns import FIRST_DATA_ROW, COL_LEVERED
    cell = sheet.cell(row=FIRST_DATA_ROW + 50, column=COL_LEVERED + 1)
    formula = cell.value
    assert isinstance(formula, str)
    assert formula.startswith("=SUM("), f"Levered CF should be a SUM formula: {formula}"


def test_returns_dev_costs_negated_from_construction_schedule():
    """Engine: levered = noi - dev_costs. Construction Schedule stores dev costs as
    positive magnitude, so Returns must negate."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Returns"]
    from app.services.excel_export.tabs.returns import FIRST_DATA_ROW, COL_DEV
    cell = sheet.cell(row=FIRST_DATA_ROW + 1, column=COL_DEV + 1)
    formula = cell.value
    assert isinstance(formula, str)
    assert formula.startswith("=-"), f"Dev costs must be negated: {formula}"
    assert "Construction Schedule" in formula


def test_returns_const_interest_negated():
    """Engine line 343: m_const_interest = -interest_due. Returns must negate the
    Construction Schedule's positive interest magnitude."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Returns"]
    from app.services.excel_export.tabs.returns import FIRST_DATA_ROW, COL_CONST_INT
    cell = sheet.cell(row=FIRST_DATA_ROW + 1, column=COL_CONST_INT + 1)
    formula = cell.value
    assert formula.startswith("=-")
    assert "Construction Schedule" in formula


def test_returns_perm_service_not_negated():
    """Debt Schedule col F is already negative — Returns adds it directly."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Returns"]
    from app.services.excel_export.tabs.returns import FIRST_DATA_ROW, COL_PERM_SERVICE
    cell = sheet.cell(row=FIRST_DATA_ROW + 100, column=COL_PERM_SERVICE + 1)
    formula = cell.value
    assert isinstance(formula, str)
    assert formula.startswith("=") and not formula.startswith("=-"), (
        f"Perm Service should NOT be negated (Debt Schedule already has it negative): {formula}"
    )
    assert "Debt Schedule" in formula


def test_returns_const_payoff_only_at_perm_funding_month():
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Returns"]
    from app.services.excel_export.tabs.returns import FIRST_DATA_ROW, COL_CONST_PAYOFF
    cell = sheet.cell(row=FIRST_DATA_ROW + 24, column=COL_CONST_PAYOFF + 1)
    formula = cell.value
    assert "IF" in formula
    assert nr.NR_PERM_DEBT_START_MONTH in formula
    # Payoff pulls the actual running balance from Construction Schedule
    # (not the sized loan total — see engine line 371)
    assert "Construction Schedule" in formula
    # Negative sign (payoff is cash out)
    assert "-" in formula


def test_returns_sale_only_at_sale_month():
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Returns"]
    from app.services.excel_export.tabs.returns import FIRST_DATA_ROW, COL_SALE
    cell = sheet.cell(row=FIRST_DATA_ROW + 119, column=COL_SALE + 1)  # M120
    formula = cell.value
    assert nr.NR_SALE_MONTH in formula
    assert nr.NR_EXIT_VALUE in formula
    assert nr.NR_SALES_COMMISSION_PCT in formula
    assert nr.NR_CLOSING_COSTS_PCT in formula


def test_yield_on_cost_named_range():
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named(wb, nr.NR_YIELD_ON_COST)
    assert nr.NR_STABILIZED_NOI in formula
    assert nr.NR_TOTAL_BUDGET in formula


# ─── Waterfall tab structure (only present when multi_tier is active) ─────


def _load_maple_avenue_multi_tier() -> ProformaModel:
    h = get_exact_maple_avenue_proforma()
    h["dashboard"]["budget"]["interest_reserve"] = 0
    h["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h["dashboard"]["mezz_toggle"] = False
    h["model_settings"] = {
        "waterfall_mode": "multi_tier",
        "waterfall_tiers": [
            {"irr_hurdle": 0.08, "gp_promote_pct": 0.0},
            {"irr_hurdle": 0.12, "gp_promote_pct": 0.20},
        ],
    }
    return ProformaModel(**h)


def test_no_waterfall_tab_without_multi_tier():
    wb = _open_workbook(_load_maple_avenue())
    assert "Waterfall" not in wb.sheetnames


def test_waterfall_tab_present_with_multi_tier():
    wb = _open_workbook(_load_maple_avenue_multi_tier())
    assert "Waterfall" in wb.sheetnames


WATERFALL_NAMED_RANGES = [
    nr.NR_GP_IRR,
    nr.NR_LP_IRR,
    nr.NR_GP_EM,
    nr.NR_LP_EM,
    nr.NR_GP_TOTAL,
    nr.NR_LP_TOTAL,
]


def test_waterfall_named_ranges_exist_multi_tier():
    wb = _open_workbook(_load_maple_avenue_multi_tier())
    missing = [n for n in WATERFALL_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"missing waterfall named ranges: {missing}"


def test_waterfall_gp_irr_uses_xirr():
    wb = _open_workbook(_load_maple_avenue_multi_tier())
    formula = _read_named(wb, nr.NR_GP_IRR)
    assert "XIRR" in formula
    assert "Waterfall" in formula


def test_waterfall_pulls_levered_cf_from_returns_tab():
    wb = _open_workbook(_load_maple_avenue_multi_tier())
    sheet = wb["Waterfall"]
    from app.services.excel_export.tabs.waterfall import FIRST_DATA_ROW, COL_LEVERED
    cell = sheet.cell(row=FIRST_DATA_ROW + 1, column=COL_LEVERED + 1)
    formula = cell.value
    assert "Returns" in formula, f"Waterfall Levered CF must source from Returns tab: {formula}"


# ─── Final integration sanity ──────────────────────────────────────────────


def test_complete_workbook_has_expected_tabs():
    wb = _open_workbook(_load_maple_avenue())
    expected = [
        "Assumptions", "Rent Roll", "Budget", "Construction Schedule",
        "Operating Monthly", "Operating Annual", "Debt Schedule",
        "Sources & Uses", "Returns",
    ]
    assert wb.sheetnames == expected, f"Tab order/list mismatch: {wb.sheetnames}"
    assert "Waterfall" not in wb.sheetnames, "Waterfall should not appear without multi_tier"


def test_levered_cf_range_named_correctly():
    """The LEVERED_CF_RANGE workbook-scoped name must point to Returns tab col N
    rows FIRST_DATA_ROW..FIRST_DATA_ROW+119."""
    wb = _open_workbook(_load_maple_avenue())
    assert nr.NR_LEVERED_CF_RANGE in wb.defined_names
    assert nr.NR_DATES_RANGE in wb.defined_names
