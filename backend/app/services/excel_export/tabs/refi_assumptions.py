"""Refinance Assumptions tab — editable inputs with named ranges."""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_REFI_AMORT_YEARS,
    NR_REFI_CAP_RATE,
    NR_REFI_DEBT_YIELD,
    NR_REFI_ORIGINATION_FEE_PCT,
    NR_REFI_DSCR,
    NR_REFI_EXP_INSURANCE,
    NR_REFI_EXP_REPAIRS,
    NR_REFI_EXP_RESERVES,
    NR_REFI_EXP_TAXES,
    NR_REFI_EXP_UTILITIES,
    NR_REFI_INTEREST_RATE,
    NR_REFI_IO_MONTHS,
    NR_REFI_IO_TOGGLE,
    NR_REFI_LTV,
    NR_REFI_MGMT_FEE_PCT,
    NR_REFI_OI_CLEANING,
    NR_REFI_OI_INTERNET,
    NR_REFI_OI_LATE_FEES,
    NR_REFI_OI_OTHER,
    NR_REFI_OI_PET_FEES,
    NR_REFI_OI_RUBS,
    NR_REFI_OI_STORAGE,
    NR_REFI_TERM_YEARS,
    NR_REFI_VACANCY_COM,
    NR_REFI_VACANCY_OTHER,
    NR_REFI_VACANCY_RES,
)
from ..utils import define_name_cell, safe_number, safe_text

SHEET_NAME = "Assumptions"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    refi = model.refinance
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 28)
    sheet.set_column("B:F", 16)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 4, "Assumptions — Refinance", formats["title"])
    sheet.merge_range(1, 0, 1, 4,
                      "Edit any value below and downstream tabs will recalculate.",
                      formats["subtitle"])

    row = 3

    # ─── Property Info ───────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Property Info", formats["section"])
    row += 1
    pi = refi.property_info
    for label, val in [
        ("Property Name", safe_text(pi.property_name if pi else "")),
        ("Address", safe_text(pi.address if pi else "")),
        ("City", safe_text(pi.city if pi else "")),
        ("State", safe_text(pi.state if pi else "")),
        ("Zip Code", safe_text(pi.zip_code if pi else "")),
    ]:
        sheet.write(row, 0, label, formats["label"])
        sheet.write(row, 1, val, formats["input_text"])
        row += 1

    row += 1

    # ─── Vacancy Rates ───────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Vacancy Rates", formats["section"])
    row += 1
    vacancy_items = [
        ("Residential Vacancy", refi.residential_vacancy_rate, NR_REFI_VACANCY_RES),
        ("Commercial Vacancy", refi.commercial_vacancy_rate, NR_REFI_VACANCY_COM),
        ("Other Income Vacancy", refi.other_income_vacancy_rate, NR_REFI_VACANCY_OTHER),
    ]
    for label, val, nr in vacancy_items:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, safe_number(val), formats["input_percent"])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Operating Expenses ──────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Operating Expenses", formats["section"])
    row += 1
    exp = refi.expenses
    expense_items = [
        ("Real Estate Taxes", exp.real_estate_taxes, NR_REFI_EXP_TAXES, "input_currency"),
        ("Insurance", exp.insurance, NR_REFI_EXP_INSURANCE, "input_currency"),
        ("Utilities", exp.utilities, NR_REFI_EXP_UTILITIES, "input_currency"),
        ("Repairs & Maintenance", exp.repairs_maintenance, NR_REFI_EXP_REPAIRS, "input_currency"),
        ("Management Fee %", exp.management_fee_percent, NR_REFI_MGMT_FEE_PCT, "input_percent"),
        ("Reserves", exp.reserves, NR_REFI_EXP_RESERVES, "input_currency"),
    ]
    for label, val, nr, fmt in expense_items:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, safe_number(val), formats[fmt])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Loan Assumptions ────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Loan Assumptions", formats["section"])
    row += 1
    la = refi.loan_assumptions
    loan_items = [
        ("Interest Rate", la.interest_rate, NR_REFI_INTEREST_RATE, "input_percent"),
        ("Amortization (Years)", la.amortization_years, NR_REFI_AMORT_YEARS, "input_number"),
        ("Term (Years)", la.term_years, NR_REFI_TERM_YEARS, "input_number"),
        ("Cap Rate", la.cap_rate, NR_REFI_CAP_RATE, "input_percent"),
        ("Max LTV", la.ltv, NR_REFI_LTV, "input_percent"),
        ("Min DSCR", la.dscr, NR_REFI_DSCR, "input_number"),
        ("Min Debt Yield", la.debt_yield, NR_REFI_DEBT_YIELD, "input_percent"),
        ("Origination Fee", la.origination_fee_percent, NR_REFI_ORIGINATION_FEE_PCT, "input_percent"),
        ("Interest Only", 1 if la.interest_only else 0, NR_REFI_IO_TOGGLE, "input_number"),
        ("I/O Period (Months)", la.io_period_months, NR_REFI_IO_MONTHS, "input_number"),
    ]
    for label, val, nr, fmt in loan_items:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, safe_number(val), formats[fmt])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Other Income ────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Other Income (Annual)", formats["section"])
    row += 1
    oi = refi.other_income
    oi_items = [
        ("Internet", oi.internet, NR_REFI_OI_INTERNET),
        ("Late Fees", oi.late_fees, NR_REFI_OI_LATE_FEES),
        ("Pet Fees", oi.pet_fees, NR_REFI_OI_PET_FEES),
        ("RUBS", oi.rubs, NR_REFI_OI_RUBS),
        ("Cleaning Deposits", oi.cleaning_deposits, NR_REFI_OI_CLEANING),
        ("Storage", oi.storage, NR_REFI_OI_STORAGE),
        ("Other", oi.other, NR_REFI_OI_OTHER),
    ]
    for label, val, nr in oi_items:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, safe_number(val), formats["input_currency"])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Growth Rates (5-year table) ─────────────────────────────────────
    sheet.merge_range(row, 0, row, 5, "Growth Rates (per year)", formats["section"])
    row += 1
    gr = refi.growth_rates
    sheet.write(row, 0, "", formats["label"])
    for yr in range(5):
        sheet.write(row, 1 + yr, f"Year {yr + 1}", formats["table_header"])
    row += 1
    growth_categories = [
        ("Residential Rent Growth", gr.residential_rent_growth),
        ("Commercial Rent Growth", gr.commercial_rent_growth),
        ("Expense Inflation", gr.expense_inflation),
        ("Other Income Growth", gr.other_income_growth),
    ]
    for label, rates in growth_categories:
        sheet.write(row, 0, label, formats["label"])
        for yr_idx, rate in enumerate(rates[:5]):
            sheet.write_number(row, 1 + yr_idx, rate, formats["input_percent"])
        row += 1
