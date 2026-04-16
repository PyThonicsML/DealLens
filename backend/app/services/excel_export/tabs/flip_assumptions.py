"""Fix-and-Flip Assumptions tab — editable inputs with named ranges."""
from __future__ import annotations

from typing import Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_FF_ACQ_FEE_PCT,
    NR_FF_ADDRESS,
    NR_FF_ARV_PSF,
    NR_FF_BATHS,
    NR_FF_BEDS,
    NR_FF_CITY,
    NR_FF_CLOSING_PCT,
    NR_FF_CONST_END,
    NR_FF_CONST_START,
    NR_FF_FEE_PCT,
    NR_FF_FUND_MONTH,
    NR_FF_HOLD,
    NR_FF_LP_CONTRIB,
    NR_FF_LP_OWN,
    NR_FF_LTC_PCT,
    NR_FF_LTV_PCT,
    NR_FF_PAYOFF_MONTH,
    NR_FF_PROPERTY_NAME,
    NR_FF_PURCHASE,
    NR_FF_RATE,
    NR_FF_SALE_MONTH,
    NR_FF_SELLING_PCT,
    NR_FF_SF,
    NR_FF_SPONSOR_CONTRIB,
    NR_FF_SPONSOR_OWN,
    NR_FF_STATE,
    NR_FF_START_DATE,
    NR_FF_ZIP,
)
from ..utils import define_name_cell, safe_number, safe_text

SHEET_NAME = "Assumptions"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    ff = model.fix_and_flip
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 30)
    sheet.set_column("B:F", 18)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 4, "Assumptions — Fix & Flip", formats["title"])
    sheet.merge_range(
        1, 0, 1, 4,
        "Edit any value below and downstream tabs will recalculate.",
        formats["subtitle"],
    )

    row = 3

    # ─── Property Info ───────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Property Info", formats["section"])
    row += 1
    pi = ff.property_info
    text_rows = [
        ("Property Name", safe_text(pi.name), NR_FF_PROPERTY_NAME),
        ("Address", safe_text(pi.address), NR_FF_ADDRESS),
        ("City", safe_text(pi.city), NR_FF_CITY),
        ("State", safe_text(pi.state), NR_FF_STATE),
        ("Zip Code", safe_text(pi.zip_code), NR_FF_ZIP),
    ]
    for label, val, nr in text_rows:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_string(row, 1, val, formats["input_text"])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    number_rows = [
        ("Square Feet", safe_number(pi.sf), NR_FF_SF, "input_number"),
        ("Beds", safe_number(pi.beds), NR_FF_BEDS, "input_number"),
        ("Baths", safe_number(pi.baths), NR_FF_BATHS, "input_number"),
    ]
    for label, val, nr, fmt in number_rows:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, val, formats[fmt])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Timing ──────────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Timing", formats["section"])
    row += 1
    t = ff.timing

    sheet.write(row, 0, "Start Date", formats["label"])
    sheet.write_string(row, 1, safe_text(t.start_date), formats["input_text"])
    define_name_cell(workbook, NR_FF_START_DATE, SHEET_NAME, row, 1)
    row += 1

    timing_rows = [
        ("Hold (Months)", safe_number(t.hold_months), NR_FF_HOLD),
        ("Construction Start Month", safe_number(t.construction_start_month), NR_FF_CONST_START),
        ("Construction End Month", safe_number(t.construction_end_month), NR_FF_CONST_END),
        ("Sale Month", safe_number(t.sale_month), NR_FF_SALE_MONTH),
    ]
    for label, val, nr in timing_rows:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, val, formats["input_number"])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Purchase & ARV ──────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Purchase & ARV", formats["section"])
    row += 1
    purchase_rows = [
        ("Purchase Price", safe_number(ff.purchase_price), NR_FF_PURCHASE, "input_currency"),
        ("ARV per SF", safe_number(ff.arv_per_sf), NR_FF_ARV_PSF, "input_currency"),
        ("Closing Cost %", safe_number(ff.closing_cost_percent), NR_FF_CLOSING_PCT, "input_percent"),
        ("Acquisition Fee %", safe_number(ff.acquisition_fee_percent), NR_FF_ACQ_FEE_PCT, "input_percent"),
        ("Selling Cost %", safe_number(ff.selling_cost_percent), NR_FF_SELLING_PCT, "input_percent"),
    ]
    for label, val, nr, fmt in purchase_rows:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, val, formats[fmt])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Financing ───────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Financing", formats["section"])
    row += 1
    fin = ff.financing
    fin_rows = [
        ("LTC %", safe_number(fin.ltc_percent), NR_FF_LTC_PCT, "input_percent"),
        ("LTV %", safe_number(fin.ltv_percent), NR_FF_LTV_PCT, "input_percent"),
        ("Interest Rate", safe_number(fin.interest_rate), NR_FF_RATE, "input_percent"),
        ("Loan Fees %", safe_number(fin.loan_fees_percent), NR_FF_FEE_PCT, "input_percent"),
        ("Loan Fund Month", safe_number(fin.loan_fund_month), NR_FF_FUND_MONTH, "input_number"),
        ("Loan Payoff Month", safe_number(fin.loan_payoff_month), NR_FF_PAYOFF_MONTH, "input_number"),
    ]
    for label, val, nr, fmt in fin_rows:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, val, formats[fmt])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    row += 1

    # ─── Partnership ─────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Partnership", formats["section"])
    row += 1
    p = ff.partnership
    p_rows = [
        ("Sponsor Contribution %", safe_number(p.sponsor_contribution_percent), NR_FF_SPONSOR_CONTRIB),
        ("Sponsor Ownership %", safe_number(p.sponsor_ownership_percent), NR_FF_SPONSOR_OWN),
        ("LP Contribution %", safe_number(p.lp_contribution_percent), NR_FF_LP_CONTRIB),
        ("LP Ownership %", safe_number(p.lp_ownership_percent), NR_FF_LP_OWN),
    ]
    for label, val, nr in p_rows:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, val, formats["input_percent"])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1
