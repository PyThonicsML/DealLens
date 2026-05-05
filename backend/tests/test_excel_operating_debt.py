"""Unit tests for Operating Monthly + Operating Annual + Debt Schedule + the
Construction Schedule loan-sizing update from Step 5.

Structural verification only. Numerical correctness is validated by
test_excel_export_parity via the `formulas` library.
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


# ─── Tab existence ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_step5_tabs_exist(label, loader):
    wb = _open_workbook(loader())
    for sheet in ("Operating Monthly", "Operating Annual", "Debt Schedule"):
        assert sheet in wb.sheetnames, f"{label}: {sheet} tab missing"


# ─── Operating Monthly named ranges + helper block ──────────────────────────


OPERATING_NAMED_RANGES = [
    nr.NR_TOTAL_PGI_STABILIZED,
    nr.NR_VACANCY_LOSS_STABILIZED,
    nr.NR_EGI_STABILIZED,
    nr.NR_RES_EGI_FOR_MGMT,
    nr.NR_MGMT_FEE_AMOUNT,
    nr.NR_TOTAL_OPEX_STABILIZED,
    nr.NR_STABILIZED_NOI,
    nr.NR_NOI_YEAR1_STABILIZED,
    nr.NR_PROJECTED_VALUE,
]


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_operating_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in OPERATING_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: missing operating named ranges: {missing}"


def test_rent_roll_res_com_pgi_named_ranges_exist():
    """Step 5 added Res_PGI_Annual / Com_PGI_Annual to the Rent Roll tab."""
    wb = _open_workbook(_load_maple_avenue())
    assert nr.NR_RES_PGI_ANNUAL in wb.defined_names
    assert nr.NR_COM_PGI_ANNUAL in wb.defined_names


def test_stabilized_noi_formula_matches_engine_base_noi():
    """NOI_Year1_Stabilized = EGI - Total_OpEx — engine line 596."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_STABILIZED_NOI)
    assert isinstance(formula, str)
    assert nr.NR_EGI_STABILIZED in formula
    assert nr.NR_TOTAL_OPEX_STABILIZED in formula
    # Both Stabilized_NOI and NOI_Year1_Stabilized point to the same cell
    formula_alt = _read_named_value(wb, nr.NR_NOI_YEAR1_STABILIZED)
    assert formula == formula_alt


def test_management_fee_uses_residential_egi_only():
    """Engine line 48-52: management fee = (res_pgi + other) * (1 - vacancy) * mgmt_pct.

    NOT total EGI — this is a critical engine quirk we must preserve.
    """
    wb = _open_workbook(_load_maple_avenue())
    res_egi_formula = _read_named_value(wb, nr.NR_RES_EGI_FOR_MGMT)
    assert nr.NR_RES_PGI_ANNUAL in res_egi_formula
    assert nr.NR_OTHER_INCOME_ANNUAL in res_egi_formula
    assert nr.NR_VACANCY_RATE in res_egi_formula
    # Should NOT include commercial PGI
    assert nr.NR_COM_PGI_ANNUAL not in res_egi_formula, (
        f"Management fee base must NOT include commercial PGI: {res_egi_formula}"
    )

    mgmt_fee_formula = _read_named_value(wb, nr.NR_MGMT_FEE_AMOUNT)
    assert nr.NR_RES_EGI_FOR_MGMT in mgmt_fee_formula
    assert nr.NR_MGMT_FEE_PCT in mgmt_fee_formula


def test_total_opex_stabilized_includes_mgmt_fee():
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_TOTAL_OPEX_STABILIZED)
    assert nr.NR_RESIDENTIAL_OPEX_ANNUAL in formula
    assert nr.NR_COMMERCIAL_OPEX_ANNUAL in formula
    assert nr.NR_MGMT_FEE_AMOUNT in formula


def test_projected_value_formula():
    """Projected_Value = Stabilized_NOI / Exit_Cap_Rate — used by both LTV calcs."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_PROJECTED_VALUE)
    assert nr.NR_STABILIZED_NOI in formula
    assert nr.NR_EXIT_CAP_RATE in formula


# ─── Operating Annual ──────────────────────────────────────────────────────


def test_exit_value_formula():
    """Exit_Value = Exit_NOI / Exit_Cap_Rate, where Exit_NOI grows base by sale year."""
    wb = _open_workbook(_load_maple_avenue())
    exit_noi = _read_named_value(wb, nr.NR_EXIT_NOI)
    assert isinstance(exit_noi, str)
    assert nr.NR_EGI_STABILIZED in exit_noi
    assert nr.NR_TOTAL_OPEX_STABILIZED in exit_noi
    assert nr.NR_RENT_GROWTH_RATE in exit_noi
    assert nr.NR_OPEX_GROWTH_RATE in exit_noi
    assert "POWER" in exit_noi  # year_idx exponent
    assert nr.NR_SALE_MONTH in exit_noi

    exit_val = _read_named_value(wb, nr.NR_EXIT_VALUE)
    assert nr.NR_EXIT_NOI in exit_val
    assert nr.NR_EXIT_CAP_RATE in exit_val


def test_operating_annual_has_10_year_rows():
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Operating Annual"]
    # Year column should have 1..10 starting at A_FIRST_DATA_ROW
    from app.services.excel_export.tabs.operating import A_FIRST_DATA_ROW
    for y in range(1, 11):
        cell = sheet.cell(row=A_FIRST_DATA_ROW + (y - 1) + 1, column=1)
        assert cell.value == y, f"Year column row {y}: expected {y}, got {cell.value}"


# ─── Debt Schedule ─────────────────────────────────────────────────────────


DEBT_NAMED_RANGES = [
    nr.NR_PERM_ANNUAL_PMT_PER_DOLLAR,
    nr.NR_PERM_LOAN_AMOUNT,
    nr.NR_PERM_MONTHLY_PMT,
    nr.NR_ANNUAL_DEBT_SERVICE_Y1,
    nr.NR_DSCR_YEAR1_STABILIZED,
]


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_debt_schedule_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in DEBT_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: missing debt schedule named ranges: {missing}"


def test_perm_loan_sizing_uses_constraint_min():
    """Perm_Loan_Amount = IF(quoted>0, quoted, MROUND(MIN(LTV, DSCR, DY), 10000))."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_PERM_LOAN_AMOUNT)
    assert "IF" in formula
    assert nr.NR_PERM_LENDER_QUOTED in formula
    assert "MIN" in formula
    assert "MROUND" in formula


def test_perm_pmt_uses_excel_pmt_function():
    """Monthly PMT uses Excel's native PMT(rate, nper, pv)."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_PERM_MONTHLY_PMT)
    assert "PMT" in formula
    assert nr.NR_PERM_INTEREST_RATE in formula
    assert nr.NR_PERM_AMORT_YEARS in formula
    assert nr.NR_PERM_LOAN_AMOUNT in formula


def test_dscr_year1_formula():
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_DSCR_YEAR1_STABILIZED)
    assert nr.NR_STABILIZED_NOI in formula
    assert nr.NR_ANNUAL_DEBT_SERVICE_Y1 in formula


def test_debt_schedule_has_120_amortization_rows():
    from app.services.excel_export.tabs.debt_schedule import FIRST_DATA_ROW, TOTAL_MONTHS
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Debt Schedule"]
    first_month = sheet.cell(row=FIRST_DATA_ROW + 1, column=1).value
    last_month = sheet.cell(row=FIRST_DATA_ROW + TOTAL_MONTHS, column=1).value
    assert first_month == 1
    assert last_month == 120


# ─── Construction Schedule loan sizing UPDATE ──────────────────────────────


def test_construction_loan_sizing_now_uses_constraints():
    """Step 5 update: Const_Loan_Amount uses constraint MIN, not just lender_quoted."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_CONST_LOAN_AMOUNT)
    assert nr.NR_CONST_LENDER_QUOTED in formula  # IF branch
    assert "FLOOR" in formula  # rounds down to nearest 10K
    assert "MIN" in formula
    # Must reference all 4 constraint inputs
    assert nr.NR_CONST_MAX_LTV in formula
    assert nr.NR_CONST_MAX_LTC in formula
    assert nr.NR_CONST_MIN_DSCR in formula
    assert nr.NR_CONST_MIN_DY in formula
    # LTV uses Projected_Value, LTC uses Total_Budget — engine pattern
    assert nr.NR_PROJECTED_VALUE in formula
    assert nr.NR_TOTAL_BUDGET in formula
    # DSCR-derived uses NOI/DSCR/rate (construction is IO)
    assert nr.NR_STABILIZED_NOI in formula
    assert nr.NR_CONST_INTEREST_RATE in formula


def test_construction_loan_lender_quoted_still_takes_priority():
    """Both reference deals use lender_quoted, so the IF branch fires first."""
    wb = _open_workbook(_load_maple_avenue())
    formula = _read_named_value(wb, nr.NR_CONST_LOAN_AMOUNT)
    # Formula must START with IF(lender_quoted > 0
    assert formula.startswith(f"=IF({nr.NR_CONST_LENDER_QUOTED}>0"), (
        f"Lender quoted must be the first IF branch: {formula[:80]}"
    )


# ─── Operating Annual reads Debt Schedule by row index ─────────────────────


def test_operating_annual_reads_debt_schedule_per_year():
    """Operating Annual sums Debt Schedule's column F (Total DS) by year ranges."""
    wb = _open_workbook(_load_maple_avenue())
    sheet = wb["Operating Annual"]
    from app.services.excel_export.tabs.operating import A_FIRST_DATA_ROW, A_COL_DEBT_SERVICE
    # Year 1 row, debt service column
    cell = sheet.cell(row=A_FIRST_DATA_ROW + 1, column=A_COL_DEBT_SERVICE + 1)
    formula = cell.value
    assert isinstance(formula, str)
    assert "Debt Schedule" in formula, f"DS column should sum from Debt Schedule: {formula}"
