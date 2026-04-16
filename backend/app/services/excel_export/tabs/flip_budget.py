"""Fix-and-Flip Budget tab — line-item budget + base project cost totals."""
from __future__ import annotations

from typing import Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_FF_ACQ_FEE,
    NR_FF_ACQ_FEE_PCT,
    NR_FF_BASE_PROJECT_COSTS,
    NR_FF_CLOSING_PCT,
    NR_FF_PURCHASE,
    NR_FF_PURCHASE_CLOSING,
    NR_FF_USER_BUDGET_TOTAL,
)
from ..utils import define_name_cell, safe_number, safe_text

SHEET_NAME = "Budget"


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
    sheet.set_column("B:D", 16)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 3, "Budget — Fix & Flip", formats["title"])
    sheet.merge_range(
        1, 0, 1, 3,
        "Edit line-item totals; the sum flows into downstream cost calculations.",
        formats["subtitle"],
    )

    row = 3
    sheet.merge_range(row, 0, row, 3, "Budget Line Items", formats["section"])
    row += 1

    header_row = row
    for col, label in enumerate(["Line Item", "Total", "Start Month", "End Month"]):
        sheet.write(header_row, col, label, formats["table_header"])
    row += 1

    items_start = row
    for item in ff.budget_items:
        sheet.write_string(row, 0, safe_text(item.name), formats["label"])
        sheet.write_number(row, 1, safe_number(item.total), formats["input_currency"])
        sheet.write_number(row, 2, safe_number(item.start_month), formats["input_number"])
        sheet.write_number(row, 3, safe_number(item.end_month), formats["input_number"])
        row += 1
    items_end = max(row - 1, items_start)

    sheet.write(row, 0, "User Budget Total", formats["label"])
    if ff.budget_items:
        total_col_range = (
            f"{xl_rowcol_to_cell(items_start, 1)}:{xl_rowcol_to_cell(items_end, 1)}"
        )
        sheet.write_formula(
            row, 1, f"=SUM({total_col_range})", formats["subtotal_currency"],
        )
    else:
        sheet.write_number(row, 1, 0.0, formats["subtotal_currency"])
    define_name_cell(workbook, NR_FF_USER_BUDGET_TOTAL, SHEET_NAME, row, 1)
    row += 2

    # ─── Derived Cost Block ──────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Derived Costs", formats["section"])
    row += 1

    sheet.write(row, 0, "Purchase Closing Costs", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_PURCHASE}*{NR_FF_CLOSING_PCT}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_PURCHASE_CLOSING, SHEET_NAME, row, 1)
    row += 1

    sheet.write(row, 0, "Acquisition Fee", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_PURCHASE}*{NR_FF_ACQ_FEE_PCT}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_ACQ_FEE, SHEET_NAME, row, 1)
    row += 1

    sheet.write(row, 0, "Base Project Costs", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_PURCHASE}+{NR_FF_PURCHASE_CLOSING}+{NR_FF_ACQ_FEE}+{NR_FF_USER_BUDGET_TOTAL}",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_FF_BASE_PROJECT_COSTS, SHEET_NAME, row, 1)
