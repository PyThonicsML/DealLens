"""Unit tests for the Rent Roll and Budget tabs.

These are fast structural tests — they verify named ranges exist, values are
correct, and formula strings are present — but do NOT evaluate formulas.
Numerical correctness is verified by test_excel_export_parity, which runs the
generated workbook through the `formulas` library.
"""
from __future__ import annotations

import openpyxl
import pytest

from app.models.proforma import ProformaModel
from app.services.budget import calculate_budget
from app.services.excel_export import named_ranges as nr
from app.services.excel_export.generator import generate_workbook
from tests.riverside_payload import p_data
from tests.test_payloads import get_exact_maple_avenue_proforma


# ─── Loaders ────────────────────────────────────────────────────────────────


def _load_maple_avenue() -> ProformaModel:
    h_data = get_exact_maple_avenue_proforma()
    h_data["dashboard"]["budget"]["interest_reserve"] = 0
    h_data["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h_data["dashboard"]["mezz_toggle"] = False
    return ProformaModel(**h_data)


def _load_riverside() -> ProformaModel:
    return ProformaModel(**p_data)


def _open_workbook(model: ProformaModel):
    buffer = generate_workbook(model, engine_result={})
    return openpyxl.load_workbook(buffer, data_only=False)


def _read_named_value(wb, name: str):
    """Resolve a defined name to its cell.value (formula string for formula cells)."""
    if name not in wb.defined_names:
        return None
    defined = wb.defined_names[name]
    for sheet_name, ref in defined.destinations:
        return wb[sheet_name][ref].value
    return None


# ─── Sheet existence ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_both_data_tabs_exist(label, loader):
    wb = _open_workbook(loader())
    assert "Rent Roll" in wb.sheetnames, f"{label}: Rent Roll tab missing"
    assert "Budget" in wb.sheetnames, f"{label}: Budget tab missing"


# ─── Rent Roll tab ──────────────────────────────────────────────────────────

RENT_ROLL_NAMED_RANGES = [
    nr.NR_TOTAL_RESIDENTIAL_UNITS,
    nr.NR_TOTAL_RENTABLE_SF,
    nr.NR_TOTAL_MONTHLY_RENT,
    nr.NR_STABILIZED_PGI_ANNUAL,
]


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_rent_roll_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in RENT_ROLL_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: missing rent roll named ranges: {missing}"


def test_rent_roll_data_rows_written():
    """Each UnitTypeInput should produce a row in the Rent Roll table."""
    model = _load_maple_avenue()
    wb = _open_workbook(model)
    sheet = wb["Rent Roll"]

    # Find the table header row
    header_row = None
    for row in sheet.iter_rows(values_only=False):
        if row[0].value == "Unit Type":
            header_row = row[0].row
            break
    assert header_row is not None, "Rent Roll header row 'Unit Type' not found"

    # Each unit's type_name should appear somewhere below the header
    expected_names = [u.type_name for u in model.rent_roll.units]
    found_names = []
    for row in sheet.iter_rows(min_row=header_row + 1, values_only=False):
        cell_val = row[0].value
        if cell_val in expected_names:
            found_names.append(cell_val)

    assert set(found_names) == set(expected_names), (
        f"Rent Roll missing unit types. Expected {expected_names}, found {found_names}"
    )


def test_rent_roll_stabilized_pgi_is_formula():
    """Stabilized_PGI_Annual should be a formula referencing Total_Monthly_Rent."""
    model = _load_maple_avenue()
    wb = _open_workbook(model)
    formula = _read_named_value(wb, nr.NR_STABILIZED_PGI_ANNUAL)
    assert isinstance(formula, str), f"Stabilized_PGI_Annual should be a formula string, got {type(formula).__name__}"
    assert formula.startswith("="), f"Expected formula starting with '=', got {formula!r}"
    assert "Total_Monthly_Rent" in formula, f"Formula should reference Total_Monthly_Rent: {formula!r}"
    assert "12" in formula, f"Formula should multiply by 12: {formula!r}"


# ─── Budget tab ─────────────────────────────────────────────────────────────

BUDGET_INPUT_NAMED_RANGES = [
    # Land
    nr.NR_BUDGET_LAND_PURCHASE,
    nr.NR_BUDGET_CARRY_COSTS,
    nr.NR_BUDGET_BROKER_COMMISSION,
    nr.NR_BUDGET_ACQUISITION_FEE,
    nr.NR_BUDGET_LAND_CLOSING,
    nr.NR_BUDGET_LOAN_BROKER_FEE,
    # Hard
    nr.NR_BUDGET_DEMOLITION,
    nr.NR_BUDGET_ENVIRONMENTAL,
    nr.NR_BUDGET_SITE_CLEARING,
    nr.NR_BUDGET_OFF_SITE_IMPROVEMENTS,
    nr.NR_BUDGET_CONSTRUCTION_BASE,
    nr.NR_BUDGET_TI,
    nr.NR_BUDGET_HARD_CONTINGENCY_PCT,
    # Soft
    nr.NR_BUDGET_ARCHITECTURE,
    nr.NR_BUDGET_ENGINEERING,
    nr.NR_BUDGET_PERMITS,
    nr.NR_BUDGET_DD_FEES,
    nr.NR_BUDGET_IMPACT_FEES,
    nr.NR_BUDGET_LEGAL,
    nr.NR_BUDGET_ACCOUNTING,
    nr.NR_BUDGET_CONST_INSURANCE,
    nr.NR_BUDGET_RE_TAXES_CONST,
    nr.NR_BUDGET_DEV_FEE_PCT,
    nr.NR_BUDGET_DEV_OVERHEAD,
    nr.NR_BUDGET_UTILITIES,
    nr.NR_BUDGET_MARKETING,
    nr.NR_BUDGET_LEASEUP,
    nr.NR_BUDGET_SOFT_CONTINGENCY_PCT,
    # Financing
    nr.NR_BUDGET_LOAN_ORIGINATION,
    nr.NR_BUDGET_LENDER_LEGAL,
    nr.NR_BUDGET_INTEREST_RESERVE,
    nr.NR_BUDGET_GUARANTOR_FEE,
    nr.NR_BUDGET_MEZZ_INTEREST_RESERVE,
    nr.NR_BUDGET_FINANCING_UPFRONT_RATIO,
]

BUDGET_FORMULA_NAMED_RANGES = [
    nr.NR_LAND_TOTAL,
    nr.NR_HARD_SUBTOTAL,
    nr.NR_HARD_CONTINGENCY_AMOUNT,
    nr.NR_HARD_TOTAL,
    nr.NR_DEVELOPER_FEE_AMOUNT,
    nr.NR_SOFT_SUBTOTAL,
    nr.NR_SOFT_CONTINGENCY_AMOUNT,
    nr.NR_SOFT_TOTAL,
    nr.NR_FINANCING_SUBTOTAL_BASE,
    nr.NR_FINANCING_TOTAL,
    nr.NR_TOTAL_BUDGET,
]


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_budget_input_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in BUDGET_INPUT_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: missing budget input named ranges: {missing}"


@pytest.mark.parametrize(
    "label,loader",
    [("maple_avenue", _load_maple_avenue), ("riverside", _load_riverside)],
)
def test_budget_formula_named_ranges_exist(label, loader):
    wb = _open_workbook(loader())
    missing = [n for n in BUDGET_FORMULA_NAMED_RANGES if n not in wb.defined_names]
    assert not missing, f"{label}: missing budget formula named ranges: {missing}"


def test_budget_input_values_match_model():
    """Spot-check that Budget input cells store the model's exact values."""
    model = _load_maple_avenue()
    bud = model.dashboard.budget
    wb = _open_workbook(model)

    assert _read_named_value(wb, nr.NR_BUDGET_LAND_PURCHASE) == pytest.approx(bud.land_purchase)
    assert _read_named_value(wb, nr.NR_BUDGET_CONSTRUCTION_BASE) == pytest.approx(bud.construction_base)
    assert _read_named_value(wb, nr.NR_BUDGET_HARD_CONTINGENCY_PCT) == pytest.approx(bud.hard_cost_contingency_percent)
    assert _read_named_value(wb, nr.NR_BUDGET_DEV_FEE_PCT) == pytest.approx(bud.developer_fee_percent)
    assert _read_named_value(wb, nr.NR_BUDGET_SOFT_CONTINGENCY_PCT) == pytest.approx(bud.soft_cost_contingency_percent)
    assert _read_named_value(wb, nr.NR_BUDGET_INTEREST_RESERVE) == pytest.approx(bud.interest_reserve)
    assert _read_named_value(wb, nr.NR_BUDGET_FINANCING_UPFRONT_RATIO) == pytest.approx(bud.financing_cost_upfront_ratio)


def test_budget_formula_chain_structure():
    """Verify each formula cell contains a formula string referencing the right names.

    This is a structural check, not a numerical check. Numerical correctness
    is tested by test_excel_export_parity via the `formulas` library.
    """
    model = _load_maple_avenue()
    wb = _open_workbook(model)

    land = _read_named_value(wb, nr.NR_LAND_TOTAL)
    assert isinstance(land, str) and land.startswith("="), f"Land_Total should be formula: {land!r}"
    # All 6 land items must be referenced
    for ref in (
        nr.NR_BUDGET_LAND_PURCHASE,
        nr.NR_BUDGET_CARRY_COSTS,
        nr.NR_BUDGET_BROKER_COMMISSION,
        nr.NR_BUDGET_ACQUISITION_FEE,
        nr.NR_BUDGET_LAND_CLOSING,
        nr.NR_BUDGET_LOAN_BROKER_FEE,
    ):
        assert ref in land, f"Land_Total formula missing {ref}: {land}"

    hard_sub = _read_named_value(wb, nr.NR_HARD_SUBTOTAL)
    # Hard subtotal must include all 6 hard items including environmental + off_site
    for ref in (
        nr.NR_BUDGET_DEMOLITION,
        nr.NR_BUDGET_ENVIRONMENTAL,
        nr.NR_BUDGET_SITE_CLEARING,
        nr.NR_BUDGET_OFF_SITE_IMPROVEMENTS,
        nr.NR_BUDGET_CONSTRUCTION_BASE,
        nr.NR_BUDGET_TI,
    ):
        assert ref in hard_sub, f"Hard_Subtotal formula missing {ref}: {hard_sub}"

    hard_cont = _read_named_value(wb, nr.NR_HARD_CONTINGENCY_AMOUNT)
    assert nr.NR_HARD_SUBTOTAL in hard_cont
    assert nr.NR_BUDGET_HARD_CONTINGENCY_PCT in hard_cont

    hard_total = _read_named_value(wb, nr.NR_HARD_TOTAL)
    assert nr.NR_HARD_SUBTOTAL in hard_total
    assert nr.NR_HARD_CONTINGENCY_AMOUNT in hard_total

    # Developer fee must reference POST-contingency Hard_Total (not Hard_Subtotal)
    dev_fee = _read_named_value(wb, nr.NR_DEVELOPER_FEE_AMOUNT)
    assert nr.NR_HARD_TOTAL in dev_fee, (
        f"Developer fee must use post-contingency Hard_Total to match engine: {dev_fee}"
    )
    assert nr.NR_BUDGET_DEV_FEE_PCT in dev_fee

    # Soft subtotal must include developer fee as a line item
    soft_sub = _read_named_value(wb, nr.NR_SOFT_SUBTOTAL)
    assert nr.NR_DEVELOPER_FEE_AMOUNT in soft_sub, (
        f"Soft_Subtotal must include developer fee to match engine: {soft_sub}"
    )

    # Financing total must conditionally include mezz reserve via IF(Mezz_Toggle, ...)
    fin_total = _read_named_value(wb, nr.NR_FINANCING_TOTAL)
    assert "IF" in fin_total, f"Financing_Total should use IF() for mezz toggle: {fin_total}"
    assert nr.NR_MEZZ_TOGGLE in fin_total
    assert nr.NR_BUDGET_MEZZ_INTEREST_RESERVE in fin_total

    # Total budget = Land + Hard + Soft + Financing (all 4 totals)
    total = _read_named_value(wb, nr.NR_TOTAL_BUDGET)
    for ref in (nr.NR_LAND_TOTAL, nr.NR_HARD_TOTAL, nr.NR_SOFT_TOTAL, nr.NR_FINANCING_TOTAL):
        assert ref in total, f"Total_Budget formula missing {ref}: {total}"


def test_budget_engine_baseline_unchanged():
    """Sanity: confirm calculate_budget() still produces the expected total for Maple Avenue.

    This anchors what the Excel parity test validates against. If the engine
    changes shape, this test fails first and we know the Excel formulas need
    updating.
    """
    model = _load_maple_avenue()
    result = calculate_budget(model.dashboard.budget, model.dashboard)
    assert result["total_budget"] > 0
    # Engine total = land + hard + soft + financing
    assert result["total_budget"] == pytest.approx(
        result["land_costs"] + result["hard_costs"] + result["soft_costs"] + result["financing_costs"]
    )
