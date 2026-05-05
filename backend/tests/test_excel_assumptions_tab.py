"""Unit test for the Excel export Assumptions tab.

Independent of the full parity test harness. This test only checks that:
  1. The generator produces a valid xlsx for Maple Avenue + Riverside Crossing
  2. Every expected named range exists on the Assumptions tab
  3. Spot-checked values match the input model

Runs in <1 second, no external dependencies beyond openpyxl.
"""
from __future__ import annotations

import openpyxl
import pytest

from app.models.proforma import ProformaModel
from app.services.excel_export import named_ranges as nr
from app.services.excel_export.generator import generate_workbook
from tests.riverside_payload import p_data
from tests.test_payloads import get_exact_maple_avenue_proforma

# Every named range the Assumptions tab is responsible for creating.
# Phase named ranges depend on whether the model has those phases — checked separately.
ASSUMPTIONS_TAB_NAMED_RANGES = [
    # Project metadata
    nr.NR_PROJECT_TITLE,
    nr.NR_PROJECT_ADDRESS,
    nr.NR_PROJECT_CITY_STATE_ZIP,
    nr.NR_SITE_AREA_SF,
    nr.NR_GROSS_BUILDING_AREA_SF,
    nr.NR_SPONSOR_NAME,
    # Hold / timing
    nr.NR_ACQUISITION_DATE,
    nr.NR_HOLD_PERIOD_YEARS,
    nr.NR_SALE_MONTH,
    nr.NR_PERM_DEBT_START_MONTH,
    # Exit / return
    nr.NR_EXIT_CAP_RATE,
    nr.NR_VACANCY_RATE,
    nr.NR_SALES_COMMISSION_PCT,
    nr.NR_CLOSING_COSTS_PCT,
    nr.NR_AM_FEE_PCT,
    # Operating
    nr.NR_RENT_GROWTH_RATE,
    nr.NR_OPEX_GROWTH_RATE,
    nr.NR_MGMT_FEE_PCT,
    nr.NR_CAPEX_RESERVE_PER_UNIT_MONTH,
    nr.NR_OTHER_INCOME_ANNUAL,
    nr.NR_RESIDENTIAL_OPEX_ANNUAL,
    nr.NR_COMMERCIAL_OPEX_ANNUAL,
    # Construction debt (9)
    nr.NR_CONST_MAX_LTV,
    nr.NR_CONST_MAX_LTC,
    nr.NR_CONST_MIN_DSCR,
    nr.NR_CONST_MIN_DY,
    nr.NR_CONST_INTEREST_RATE,
    nr.NR_CONST_AMORT_YEARS,
    nr.NR_CONST_IO_MONTHS,
    nr.NR_CONST_LOAN_FEES,
    nr.NR_CONST_LENDER_QUOTED,
    # Permanent debt (9)
    nr.NR_PERM_MAX_LTV,
    nr.NR_PERM_MAX_LTC,
    nr.NR_PERM_MIN_DSCR,
    nr.NR_PERM_MIN_DY,
    nr.NR_PERM_INTEREST_RATE,
    nr.NR_PERM_AMORT_YEARS,
    nr.NR_PERM_IO_MONTHS,
    nr.NR_PERM_LOAN_FEES,
    nr.NR_PERM_LENDER_QUOTED,
    # Mezzanine debt (10 incl toggle)
    nr.NR_MEZZ_TOGGLE,
    nr.NR_MEZZ_MAX_LTV,
    nr.NR_MEZZ_MAX_LTC,
    nr.NR_MEZZ_MIN_DSCR,
    nr.NR_MEZZ_MIN_DY,
    nr.NR_MEZZ_INTEREST_RATE,
    nr.NR_MEZZ_AMORT_YEARS,
    nr.NR_MEZZ_IO_MONTHS,
    nr.NR_MEZZ_LOAN_FEES,
    nr.NR_MEZZ_LENDER_QUOTED,
    # Equity splits
    nr.NR_GP_EQUITY_PCT,
    nr.NR_LP_EQUITY_PCT,
    nr.NR_GP_REFI_PCT,
    nr.NR_LP_REFI_PCT,
]


def _load_maple_avenue() -> ProformaModel:
    h_data = get_exact_maple_avenue_proforma()
    h_data["dashboard"]["budget"]["interest_reserve"] = 0
    h_data["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h_data["dashboard"]["mezz_toggle"] = False
    return ProformaModel(**h_data)


def _load_riverside() -> ProformaModel:
    return ProformaModel(**p_data)


def _generate_and_open(model: ProformaModel):
    """Generate the workbook and open with openpyxl (input values, not formula caches)."""
    buffer = generate_workbook(model, engine_result={})
    return openpyxl.load_workbook(buffer, data_only=False)


def _read_named(wb, name: str):
    """Resolve a defined name to its cell value. Returns None if name is missing."""
    if name not in wb.defined_names:
        return None
    defined = wb.defined_names[name]
    for sheet_name, ref in defined.destinations:
        return wb[sheet_name][ref].value
    return None


@pytest.mark.parametrize(
    "label,loader",
    [
        ("maple_avenue", _load_maple_avenue),
        ("riverside", _load_riverside),
    ],
)
def test_workbook_generates_without_error(label, loader):
    model = loader()
    buffer = generate_workbook(model, engine_result={})
    assert buffer.getbuffer().nbytes > 0, f"{label}: empty buffer"

    # Basic structural validation
    wb = openpyxl.load_workbook(buffer, data_only=False)
    assert "Assumptions" in wb.sheetnames, f"{label}: Assumptions tab missing"


@pytest.mark.parametrize(
    "label,loader",
    [
        ("maple_avenue", _load_maple_avenue),
        ("riverside", _load_riverside),
    ],
)
def test_all_assumptions_named_ranges_exist(label, loader):
    model = loader()
    wb = _generate_and_open(model)

    missing = [name for name in ASSUMPTIONS_TAB_NAMED_RANGES if name not in wb.defined_names]
    assert not missing, f"{label}: missing named ranges: {missing}"


def test_maple_avenue_input_values_match_model():
    """Spot-check that input cells store the model's values verbatim."""
    model = _load_maple_avenue()
    d = model.dashboard
    wb = _generate_and_open(model)

    # Text fields
    assert _read_named(wb, nr.NR_PROJECT_TITLE) == d.project_title
    assert _read_named(wb, nr.NR_PROJECT_ADDRESS) == d.address
    assert _read_named(wb, nr.NR_PROJECT_CITY_STATE_ZIP) == d.city_state_zip

    # Numeric fields
    assert _read_named(wb, nr.NR_EXIT_CAP_RATE) == pytest.approx(d.exit_cap_rate)
    assert _read_named(wb, nr.NR_VACANCY_RATE) == pytest.approx(d.vacancy_rate)
    assert _read_named(wb, nr.NR_RENT_GROWTH_RATE) == pytest.approx(d.rent_growth_rate)
    assert _read_named(wb, nr.NR_OPEX_GROWTH_RATE) == pytest.approx(d.opex_growth_rate)
    assert _read_named(wb, nr.NR_HOLD_PERIOD_YEARS) == pytest.approx(d.hold_period_years)
    assert _read_named(wb, nr.NR_SALE_MONTH) == pytest.approx(d.sale_month)

    # Equity splits
    assert _read_named(wb, nr.NR_GP_EQUITY_PCT) == pytest.approx(d.gp_equity_percent)
    assert _read_named(wb, nr.NR_LP_EQUITY_PCT) == pytest.approx(d.lp_equity_percent)

    # Construction debt
    assert _read_named(wb, nr.NR_CONST_MAX_LTV) == pytest.approx(d.construction_debt.max_ltv)
    assert _read_named(wb, nr.NR_CONST_INTEREST_RATE) == pytest.approx(d.construction_debt.interest_rate)
    assert _read_named(wb, nr.NR_CONST_MIN_DSCR) == pytest.approx(d.construction_debt.min_dscr)

    # Permanent debt
    assert _read_named(wb, nr.NR_PERM_MAX_LTV) == pytest.approx(d.permanent_debt.max_ltv)
    assert _read_named(wb, nr.NR_PERM_INTEREST_RATE) == pytest.approx(d.permanent_debt.interest_rate)

    # Mezz toggle (Maple Avenue: False after our override)
    assert _read_named(wb, nr.NR_MEZZ_TOGGLE) is False


def test_riverside_mezz_toggle_active():
    """Riverside Crossing uses mezzanine debt — toggle should be True."""
    model = _load_riverside()
    wb = _generate_and_open(model)
    assert _read_named(wb, nr.NR_MEZZ_TOGGLE) is True


def test_lender_quoted_none_becomes_zero():
    """Optional[float] None values must become 0 in the workbook (not break)."""
    model = _load_maple_avenue()
    wb = _generate_and_open(model)

    # All three lender_quoted cells should be numeric (0 if model had None)
    for name in (nr.NR_CONST_LENDER_QUOTED, nr.NR_PERM_LENDER_QUOTED, nr.NR_MEZZ_LENDER_QUOTED):
        value = _read_named(wb, name)
        assert isinstance(value, (int, float)), f"{name} should be numeric, got {type(value).__name__}"
        assert value >= 0


def test_phase_named_ranges_match_model_phases():
    """Phase named ranges should be created for phases whose names match the keyword map."""
    model = _load_maple_avenue()
    wb = _generate_and_open(model)

    phase_names = {p.phase_name.lower() for p in model.dashboard.phases}

    # If "construction" appears in any phase name, NR_PHASE_CONSTRUCTION_START must exist
    if any("construction" in name for name in phase_names):
        assert nr.NR_PHASE_CONSTRUCTION_START in wb.defined_names
        assert nr.NR_PHASE_CONSTRUCTION_END in wb.defined_names

    if any("acquisition" in name for name in phase_names):
        assert nr.NR_PHASE_ACQUISITION_START in wb.defined_names

    if any("lease" in name for name in phase_names):
        assert nr.NR_PHASE_LEASEUP_START in wb.defined_names


def test_methodology_toggles_displayed_as_text():
    """Frozen methodology section should write enum string values, not None."""
    model = _load_maple_avenue()
    wb = _generate_and_open(model)
    sheet = wb["Assumptions"]

    # Find rows containing 'Debt Sizing Method' label and assert the adjacent cell is a string
    found = False
    for row in sheet.iter_rows(values_only=False):
        for cell in row:
            if cell.value == "Debt Sizing Method":
                neighbor = sheet.cell(row=cell.row, column=cell.column + 1).value
                assert isinstance(neighbor, str) and neighbor, (
                    f"Debt Sizing Method neighbor should be non-empty string, got {neighbor!r}"
                )
                found = True
                break
        if found:
            break
    assert found, "Did not find 'Debt Sizing Method' frozen label on Assumptions tab"
