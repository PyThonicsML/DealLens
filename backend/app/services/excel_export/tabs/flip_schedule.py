"""Fix-and-Flip Monthly Schedule tab — frozen S-curve, live balance/interest.

Engine computes draw fractions via logistic S-curve (non-closed-form in Excel);
those per-month fractions are written as frozen values. Balance = loan × fraction
and monthly interest = balance × rate / 12 stay as live formulas, so rate and
loan-size changes flow through.
"""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_FF_INTEREST_RESERVE,
    NR_FF_LOAN_AMOUNT,
    NR_FF_RATE,
)
from ..utils import define_name_cell

SHEET_NAME = "Schedule"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 10)
    sheet.set_column("B:D", 18)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 3, "Monthly Schedule — Fix & Flip", formats["title"])
    sheet.merge_range(
        1, 0, 1, 3,
        "Draw fractions come from the engine's S-curve. Loan balance, monthly interest, and total reserve are live formulas.",
        formats["subtitle"],
    )

    row = 3
    for col, label in enumerate(["Month", "Draw Fraction", "Loan Balance", "Monthly Interest"]):
        sheet.write(row, col, label, formats["table_header"])
    row += 1

    financing = engine_result.get("financing", {}) if engine_result else {}
    loan_balance = financing.get("loan_balance", []) or []
    loan_amount_engine = float(financing.get("loan_amount", 0.0) or 0.0)

    if loan_amount_engine > 0 and loan_balance:
        fractions = [
            (float(b) / loan_amount_engine) if loan_amount_engine else 0.0
            for b in loan_balance
        ]
    else:
        fractions = [0.0] * len(loan_balance)

    interest_start = row
    for m, frac in enumerate(fractions):
        frac_cell = xl_rowcol_to_cell(row, 1)
        balance_cell = xl_rowcol_to_cell(row, 2)
        sheet.write_number(row, 0, m, formats["calc_number"])
        sheet.write_number(row, 1, round(frac, 10), formats["frozen_value"])
        sheet.write_formula(
            row, 2,
            f"={NR_FF_LOAN_AMOUNT}*{frac_cell}",
            formats["calc_currency"],
        )
        sheet.write_formula(
            row, 3,
            f"={balance_cell}*{NR_FF_RATE}/12",
            formats["calc_currency"],
        )
        row += 1
    interest_end = max(row - 1, interest_start)

    row += 1
    sheet.write(row, 0, "Interest Reserve", formats["label"])
    if fractions:
        range_ref = (
            f"{xl_rowcol_to_cell(interest_start, 3)}:{xl_rowcol_to_cell(interest_end, 3)}"
        )
        sheet.write_formula(
            row, 2, f"=SUM({range_ref})", formats["total_currency"],
        )
    else:
        sheet.write_number(row, 2, 0.0, formats["total_currency"])
    define_name_cell(workbook, NR_FF_INTEREST_RESERVE, SHEET_NAME, row, 2)
