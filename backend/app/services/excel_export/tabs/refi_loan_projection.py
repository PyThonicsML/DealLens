"""Refinance Loan Sizing & 5-Year Projection tab.

Section A: Loan sizing with live formulas (PMT, MIN, MROUND).
Section B: 5-year projection — engine values for debt service (I/O-aware
month-by-month amortization is too complex for single-cell formulas), with
NOI grown from base via named ranges.
"""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_REFI_AMORT_YEARS,
    NR_REFI_ANNUAL_DS,
    NR_REFI_BALLOON,
    NR_REFI_CAP_RATE,
    NR_REFI_DEBT_YIELD,
    NR_REFI_DSCR,
    NR_REFI_FINAL_LOAN,
    NR_REFI_INTEREST_RATE,
    NR_REFI_LTV,
    NR_REFI_MONTHLY_PMT,
    NR_REFI_NOI,
    NR_REFI_ORIGINATION_FEE_AMOUNT,
    NR_REFI_ORIGINATION_FEE_PCT,
    NR_REFI_PROPERTY_VALUE,
    NR_REFI_Y1_CFADS,
    NR_REFI_Y1_DSCR,
)
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Loan & Projection"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 22)
    sheet.set_column("B:B", 16)
    sheet.set_column("C:C", 4)
    sheet.set_column("D:D", 22)
    sheet.set_column("E:E", 16)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 4, "Loan Sizing & 5-Year Projection", formats["title"])
    sheet.merge_range(1, 0, 1, 4,
                      "Loan sized from P&L NOI. Edit cap rate, LTV, or DSCR on Assumptions "
                      "and the loan resizes. Projection debt service frozen at export time "
                      "(I/O-aware month-by-month amortization).",
                      formats["subtitle"])

    row = 3

    # ═══════════════════════════════════════════════════════════════════════
    # Section A: Loan Sizing (live formulas)
    # ═══════════════════════════════════════════════════════════════════════
    sheet.merge_range(row, 0, row, 4, "Loan Sizing", formats["section"])
    row += 1

    # Property Value = NOI / Cap Rate
    sheet.write(row, 0, "Property Value", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_REFI_NOI}/{NR_REFI_CAP_RATE},0)",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_REFI_PROPERTY_VALUE, SHEET_NAME, row, 1)
    row += 1

    # ADS per dollar (helper)
    sheet.write(row, 0, "ADS per $1 (helper)", formats["frozen_label"])
    sheet.write_formula(
        row, 1,
        f"=-PMT({NR_REFI_INTEREST_RATE}/12,{NR_REFI_AMORT_YEARS}*12,1)*12",
        formats["calc_number"],
    )
    ads_per_dollar_cell = xl_rowcol_to_cell(row, 1, row_abs=True, col_abs=True)
    row += 1

    # Three constraint loans
    sheet.write(row, 0, "LTV Loan", formats["label"])
    sheet.write_formula(row, 1, f"={NR_REFI_PROPERTY_VALUE}*{NR_REFI_LTV}", formats["calc_currency"])
    ltv_cell = xl_rowcol_to_cell(row, 1, row_abs=True, col_abs=True)
    row += 1

    sheet.write(row, 0, "DSCR Loan", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_REFI_NOI}/({NR_REFI_DSCR}*{ads_per_dollar_cell}),0)",
        formats["calc_currency"],
    )
    dscr_cell = xl_rowcol_to_cell(row, 1, row_abs=True, col_abs=True)
    row += 1

    sheet.write(row, 0, "Debt Yield Loan", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_REFI_NOI}/{NR_REFI_DEBT_YIELD},0)",
        formats["calc_currency"],
    )
    dy_cell = xl_rowcol_to_cell(row, 1, row_abs=True, col_abs=True)
    row += 1

    # Final Loan = FLOOR(MIN(LTV, DSCR, DY) / 10000) * 10000
    sheet.write(row, 0, "Final Loan", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=FLOOR(MIN({ltv_cell},{dscr_cell},{dy_cell})/10000,1)*10000",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_REFI_FINAL_LOAN, SHEET_NAME, row, 1)
    row += 1

    # Constraining factor
    sheet.write(row, 0, "Constraining Factor", formats["label"])
    sheet.write_formula(
        row, 1,
        f'=IF({NR_REFI_FINAL_LOAN}=FLOOR({ltv_cell}/10000,1)*10000,"LTV",'
        f'IF({NR_REFI_FINAL_LOAN}=FLOOR({dscr_cell}/10000,1)*10000,"DSCR","Debt Yield"))',
        formats["calc_number"],
    )
    row += 1

    # Annual DS and Monthly Payment
    sheet.write(row, 0, "Annual Debt Service", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_REFI_FINAL_LOAN}*{ads_per_dollar_cell}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_REFI_ANNUAL_DS, SHEET_NAME, row, 1)
    row += 1

    sheet.write(row, 0, "Monthly Payment", formats["label"])
    sheet.write_formula(row, 1, f"={NR_REFI_ANNUAL_DS}/12", formats["calc_currency"])
    define_name_cell(workbook, NR_REFI_MONTHLY_PMT, SHEET_NAME, row, 1)
    row += 1

    # Origination fee amount — live formula of final loan × pct on Assumptions.
    # Displayed here so users see the dollar impact tied to the input.
    sheet.write(row, 0, "Origination Fee", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_REFI_FINAL_LOAN}*{NR_REFI_ORIGINATION_FEE_PCT}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_REFI_ORIGINATION_FEE_AMOUNT, SHEET_NAME, row, 1)
    row += 1

    # Actual ratios
    sheet.write(row, 0, "Actual LTV", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_REFI_FINAL_LOAN}/{NR_REFI_PROPERTY_VALUE},0)",
        formats["calc_percent"],
    )
    row += 1
    sheet.write(row, 0, "Actual DSCR", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_REFI_NOI}/{NR_REFI_ANNUAL_DS},0)",
        formats["calc_number"],
    )
    row += 1
    sheet.write(row, 0, "Actual Debt Yield", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_REFI_NOI}/{NR_REFI_FINAL_LOAN},0)",
        formats["calc_percent"],
    )
    row += 2

    # ═══════════════════════════════════════════════════════════════════════
    # Section B: 5-Year Projection (engine values for DS, formulas where possible)
    # ═══════════════════════════════════════════════════════════════════════
    sheet.merge_range(row, 0, row, 5, "5-Year Projection", formats["section"])
    row += 1

    proj_headers = ["Year", "NOI", "Debt Service", "CFADS", "DSCR", "Ending Balance"]
    for c, h in enumerate(proj_headers):
        sheet.write(row, c, h, formats["table_header"])
    sheet.set_column(1, 5, 16)
    row += 1

    years = engine_result.get("projection", {}).get("years", [])
    for yr_data in years:
        yr = yr_data["year"]
        sheet.write_number(row, 0, yr, formats["calc_number"])
        sheet.write_number(row, 1, yr_data["noi"], formats["calc_currency"])
        sheet.write_number(row, 2, yr_data["debt_service"], formats["calc_currency"])
        # CFADS as a live formula — Year 1 subtracts the origination fee
        # (live, responds to pct edits on Assumptions); Years 2–5 don't.
        noi_cell = xl_rowcol_to_cell(row, 1, row_abs=True, col_abs=True)
        ds_cell = xl_rowcol_to_cell(row, 2, row_abs=True, col_abs=True)
        if yr == 1:
            sheet.write_formula(
                row, 3,
                f"={noi_cell}-{ds_cell}-{NR_REFI_ORIGINATION_FEE_AMOUNT}",
                formats["calc_currency"],
            )
        else:
            sheet.write_formula(
                row, 3, f"={noi_cell}-{ds_cell}", formats["calc_currency"],
            )
        sheet.write_number(row, 4, yr_data["dscr"], formats["calc_number"])
        sheet.write_number(row, 5, yr_data["ending_balance"], formats["calc_currency"])

        if yr == 1:
            define_name_cell(workbook, NR_REFI_Y1_CFADS, SHEET_NAME, row, 3)
            define_name_cell(workbook, NR_REFI_Y1_DSCR, SHEET_NAME, row, 4)
        row += 1

    # Balloon payment
    balloon = engine_result.get("projection", {}).get("balloon_payment", 0)
    sheet.write(row, 0, "Balloon", formats["label"])
    sheet.write_number(row, 5, balloon, formats["subtotal_currency"])
    define_name_cell(workbook, NR_REFI_BALLOON, SHEET_NAME, row, 5)
