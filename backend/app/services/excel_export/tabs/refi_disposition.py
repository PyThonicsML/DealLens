"""Refinance Disposition tab — exit/sale analysis (only when mode=disposition)."""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import NR_REFI_PROPERTY_VALUE
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Disposition"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any],
) -> None:
    refi = model.refinance
    disp = refi.disposition
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 28)
    sheet.set_column("B:B", 16)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 1, "Disposition Analysis", formats["title"])
    sheet.merge_range(1, 0, 1, 1,
                      "Exit scenario — net proceeds from property sale.",
                      formats["subtitle"])

    row = 3
    sheet.merge_range(row, 0, row, 1, "Sale Proceeds", formats["section"])
    row += 1

    def _formula_row(label, formula, fmt="calc_currency"):
        nonlocal row
        sheet.write(row, 0, label, formats["label"])
        sheet.write_formula(row, 1, formula, formats[fmt])
        row += 1

    def _value_row(label, value, fmt="calc_currency"):
        nonlocal row
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, safe_number(value), formats[fmt])
        row += 1

    # Gross = Property Value (from Loan Sizing)
    _formula_row("Gross Sale Price", f"={NR_REFI_PROPERTY_VALUE}")
    _formula_row("Selling Costs (7%)", f"=-{NR_REFI_PROPERTY_VALUE}*0.07")
    _formula_row("Net Sale Price", f"={NR_REFI_PROPERTY_VALUE}*0.93")
    row += 1

    sheet.merge_range(row, 0, row, 1, "Costs & Payoffs", formats["section"])
    row += 1

    curr_bal = safe_number(disp.current_loan_balance if disp else 0)
    broker_pct = safe_number(disp.broker_fee_percent if disp else 0)
    lender_pct = safe_number(disp.lender_fee_percent if disp else 0)

    _formula_row("Broker Fee", f"={NR_REFI_PROPERTY_VALUE}*{broker_pct}")
    _value_row("Lender Fee", curr_bal * lender_pct)
    _value_row("Loan Closing Fees", safe_number(disp.loan_closing_fees if disp else 0))
    _value_row("Title Fees", safe_number(disp.title_fees if disp else 0))
    _value_row("Prepay Penalty (1%)", curr_bal * 0.01)
    _value_row("Loan Payoff", curr_bal)
    _value_row("Unreturned Capital", safe_number(disp.unreturned_capital if disp else 0))
    row += 1

    # Net Proceeds (from engine — too many inputs to formula-chain cleanly)
    disp_result = engine_result.get("disposition") or {}
    sheet.write(row, 0, "Net Proceeds", formats["label"])
    sheet.write_number(row, 1, safe_number(disp_result.get("net_proceeds")),
                       formats["total_currency"])
