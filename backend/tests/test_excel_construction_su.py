"""Unit tests for the Sources & Uses + Construction Schedule tabs.

Structural verification only. Numerical correctness is covered by
test_excel_export_parity via the `formulas` library.
"""
from __future__ import annotations

import openpyxl
import pytest

from app.models.proforma import ProformaModel
from app.services.excel_export import named_ranges as nr
from app.services.excel_export.generator import generate_workbook
from app.services.excel_export.tabs.construction import (
    FIRST_DATA_ROW,
    SHEET_NAME as CONST_SHEET,
    TOTAL_MONTHS,
)
from tests.riverside_payload import p_data
from tests.test_payloads import get_exact_maple_avenue_proforma


def _load_maple_avenue() -> ProformaModel:
    h_data = get_exact_maple_avenue_proforma()
    h_data["dashboard"]["budget"]["interest_reserve"] = 0
    h_data["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h_data["dashboard"]["mezz_toggle"] = False
    return ProformaModel(**h_data)


def _load_riverside() -> ProformaModel:
    return ProformaModel(**p_data)


def _open_workbook(model):
    buffer = generate_workbook(model, engine_result={})
    return openpyxl.load_workbook(buffer, data_only=False)


def _read_named_value(wb, name: str):
    if name not in wb.defined_names:
        return None
    defined = wb.defined_names[name]
    for sheet_name, ref in defined.destinations:
        return wb[sheet_name][ref].value
    return None


# ─── Both tabs exist ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_step4_tabs_exist(label, loader):
    wb = _open_workbook(loader())
    assert CONST_SHEET in wb.sheetnames, f"{label}: Construction Schedule tab missing"
    assert "Sources & Uses" in wb.sheetnames, f"{label}: Sources & Uses tab missing"


# ─── Construction Schedule structure ────────────────────────────────────────


CONSTRUCTION_NAMED_RANGES = [
    nr.NR_CONST_LOAN_AMOUNT,
    nr.NR_TOTAL_FIN_COSTS_SCHED,
    nr.NR_DRAW_RATIO_HARD_TO_TOTAL,
    nr.NR_TOTAL_CONST_DRAWS,
    nr.NR_TOTAL_CONST_INTEREST_PAID,
]


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_construction_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in CONSTRUCTION_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: missing construction named ranges: {missing}"


def test_construction_schedule_has_120_rows():
    """Schedule should write a row for each of M1..M120."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb[CONST_SHEET]
    # Check the month column (col A, 1-indexed) at FIRST_DATA_ROW + 0 and + 119
    first_month = sheet.cell(row=FIRST_DATA_ROW + 1, column=1).value
    last_month = sheet.cell(row=FIRST_DATA_ROW + TOTAL_MONTHS, column=1).value
    assert first_month == 1, f"First data row should be month 1, got {first_month}"
    assert last_month == 120, f"Last data row should be month 120, got {last_month}"


def test_const_loan_amount_uses_lender_quoted():
    """Phase 1: Const_Loan_Amount falls back to Const_Lender_Quoted when set."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_CONST_LOAN_AMOUNT)
    assert isinstance(formula, str), f"Expected formula, got {formula!r}"
    assert "Const_Lender_Quoted" in formula, (
        f"Const_Loan_Amount should reference Const_Lender_Quoted: {formula}"
    )
    assert "IF" in formula


def test_total_fin_costs_sched_unconditional_mezz():
    """Schedule-basis fin costs MUST include mezz reserve unconditionally
    (matches engine line 264-270, NOT budget.py's conditional version)."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_TOTAL_FIN_COSTS_SCHED)
    # Critical: mezz reserve included WITHOUT IF wrapper
    assert nr.NR_BUDGET_MEZZ_INTEREST_RESERVE in formula, (
        f"Total_Fin_Costs_Sched must include mezz reserve (engine line 264-270): {formula}"
    )
    # Should NOT contain an IF (it's an unconditional sum)
    # Note: the formula is just additions, no IF
    assert "IF" not in formula, (
        f"Total_Fin_Costs_Sched should be unconditional sum, found IF: {formula}"
    )
    # Must include all 5 financing line items
    for ref in (
        nr.NR_BUDGET_LOAN_ORIGINATION,
        nr.NR_BUDGET_LENDER_LEGAL,
        nr.NR_BUDGET_GUARANTOR_FEE,
        nr.NR_BUDGET_INTEREST_RESERVE,
        nr.NR_BUDGET_MEZZ_INTEREST_RESERVE,
    ):
        assert ref in formula, f"Total_Fin_Costs_Sched missing {ref}: {formula}"


def test_draw_ratio_formula_structure():
    """Draw_Ratio_HardToTotal = Hard_Total / (Hard_Total + Soft_Total)."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_DRAW_RATIO_HARD_TO_TOTAL)
    assert nr.NR_HARD_TOTAL in formula
    assert nr.NR_SOFT_TOTAL in formula
    assert formula.count(nr.NR_HARD_TOTAL) >= 2  # used in numerator AND denominator


def test_construction_interest_not_capitalized():
    """The Ending Balance formula must NOT add Interest. Engine line 346 explicit."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb[CONST_SHEET]
    # Pick a mid-construction row and inspect the End Balance cell formula
    # Column M = COL_END_BAL = 12 → openpyxl col index 13
    mid_row = FIRST_DATA_ROW + 10  # 10th data row
    end_bal_cell = sheet.cell(row=mid_row + 1, column=13)
    formula = end_bal_cell.value
    assert isinstance(formula, str) and formula.startswith("=")
    # Should be of the form =I12+L12 (begin + draw), NOT begin + draw + interest
    # We check by counting the number of '+' operators — should be exactly one
    plus_count = formula.count("+")
    assert plus_count == 1, (
        f"End Balance formula should be 'begin + draw' (1 plus), got: {formula}"
    )


def test_loan_draw_uses_drain_at_end_of_construction():
    """Engine line 330-332: at construction end month, drain remaining loan capacity."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb[CONST_SHEET]
    mid_row = FIRST_DATA_ROW + 5
    loan_draw_cell = sheet.cell(row=mid_row + 1, column=12)  # COL_LOAN_DRAW=11 → openpyxl 12
    formula = loan_draw_cell.value
    assert isinstance(formula, str)
    assert nr.NR_PHASE_CONSTRUCTION_END in formula, (
        f"Loan Draw should special-case construction end month: {formula}"
    )
    assert "MAX" in formula and "MIN" in formula


def test_loan_draw_gated_by_phase_flag():
    """Loan draws should only happen during construction phase (col C = 1)."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb[CONST_SHEET]
    row = FIRST_DATA_ROW + 50
    loan_draw_formula = sheet.cell(row=row + 1, column=12).value  # COL_LOAN_DRAW
    # The formula should start with IF(C{row}=0, 0, ...)
    assert isinstance(loan_draw_formula, str)
    assert "=0,0," in loan_draw_formula or "=0, 0," in loan_draw_formula, (
        f"Loan Draw must be 0 when phase flag = 0: {loan_draw_formula}"
    )


def test_construction_raw_weights_written():
    """Raw S-curve weights from hard_cost_draws should be written into column D."""
    model = _load_maple_avenue()
    raw_weights = model.dashboard.budget.hard_cost_draws
    assert raw_weights, "Maple Avenue should have hard_cost_draws"

    wb = _open_workbook(model)
    sheet = wb[CONST_SHEET]

    # Find a construction-period row by checking the engine's known const_m_start
    phase_dict = {p.phase_name.lower(): p for p in model.dashboard.phases}
    const_phase = phase_dict.get("construction")
    const_m_start = int(const_phase.start_month) if const_phase else 3

    # The raw weight at month c_idx should appear in the row for month const_m_start
    # Excel row = FIRST_DATA_ROW + (const_m_start - 1), 1-indexed = +1
    target_row = FIRST_DATA_ROW + (const_m_start - 1) + 1
    cell_value = sheet.cell(row=target_row, column=4).value  # col D = COL_RAW_WEIGHT=3 → openpyxl 4
    assert cell_value == pytest.approx(raw_weights[0]), (
        f"Raw weight at first construction month should equal raw_weights[0]={raw_weights[0]}, got {cell_value}"
    )


# ─── Sources & Uses structure ──────────────────────────────────────────────


SU_NAMED_RANGES = [
    nr.NR_USES_TOTAL,
    nr.NR_SOURCES_TOTAL,
    nr.NR_SPONSOR_EQUITY,
]


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_su_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in SU_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: missing S&U named ranges: {missing}"


def test_su_uses_references_budget_subtotals():
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_USES_TOTAL)
    for ref in (nr.NR_LAND_TOTAL, nr.NR_HARD_TOTAL, nr.NR_SOFT_TOTAL, nr.NR_FINANCING_TOTAL):
        assert ref in formula, f"Uses_Total formula missing {ref}: {formula}"


def test_su_sponsor_equity_is_plug():
    """Sponsor_Equity = Total_Budget - Const_Loan - IF(Mezz_Toggle, Mezz_Lender_Quoted, 0)."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_SPONSOR_EQUITY)
    assert nr.NR_TOTAL_BUDGET in formula
    assert nr.NR_CONST_LOAN_AMOUNT in formula
    assert nr.NR_MEZZ_TOGGLE in formula
