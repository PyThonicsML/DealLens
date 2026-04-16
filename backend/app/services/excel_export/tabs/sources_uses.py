"""Sources & Uses tab.

Classic two-column display: Uses (development budget by category) on the left,
Sources (debt + equity) on the right. Every cell is a formula referencing
named ranges from the Budget and Construction Schedule tabs.

Sponsor equity is the plug: Total_Budget - Const_Loan_Amount - Mezz_Loan
(when toggle is on).
"""
from __future__ import annotations

from typing import Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_CONST_LOAN_AMOUNT,
    NR_FINANCING_TOTAL,
    NR_HARD_TOTAL,
    NR_LAND_TOTAL,
    NR_MEZZ_LENDER_QUOTED,
    NR_MEZZ_TOGGLE,
    NR_SOFT_TOTAL,
    NR_SOURCES_TOTAL,
    NR_SPONSOR_EQUITY,
    NR_TOTAL_BUDGET,
    NR_USES_TOTAL,
)
from ..utils import define_name_cell

SHEET_NAME = "Sources & Uses"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 28)
    sheet.set_column("B:B", 18)
    sheet.set_column("C:C", 4)
    sheet.set_column("D:D", 28)
    sheet.set_column("E:E", 18)

    # Header
    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 4, "Sources & Uses", formats["title"])
    sheet.merge_range(
        1, 0, 1, 4,
        "Two columns must balance. Edit Budget or Lender Quoted Amount to recalculate.",
        formats["subtitle"],
    )

    # Section headers row 3
    sheet.set_row(3, 22)
    sheet.merge_range(3, 0, 3, 1, "USES", formats["table_header"])
    sheet.merge_range(3, 3, 3, 4, "SOURCES", formats["table_header"])

    # ─── Uses (left side) ────────────────────────────────────────────────
    uses = [
        ("Land Costs", f"={NR_LAND_TOTAL}"),
        ("Hard Costs", f"={NR_HARD_TOTAL}"),
        ("Soft Costs", f"={NR_SOFT_TOTAL}"),
        ("Financing Costs", f"={NR_FINANCING_TOTAL}"),
    ]
    for i, (label, formula) in enumerate(uses):
        row = 4 + i
        sheet.write(row, 0, label, formats["label"])
        sheet.write_formula(row, 1, formula, formats["calc_currency"])

    uses_total_row = 4 + len(uses) + 1
    sheet.write(uses_total_row, 0, "Total Uses", formats["label"])
    sheet.write_formula(
        uses_total_row, 1,
        f"={NR_LAND_TOTAL}+{NR_HARD_TOTAL}+{NR_SOFT_TOTAL}+{NR_FINANCING_TOTAL}",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_USES_TOTAL, SHEET_NAME, uses_total_row, 1)

    # ─── Sources (right side) ────────────────────────────────────────────
    sources = [
        ("Construction Loan", f"={NR_CONST_LOAN_AMOUNT}"),
        # Mezz only contributes when toggle is on. Use IF(toggle, lender_quoted, 0).
        # When constraint sizing exists in a later step this will reference Mezz_Loan_Amount.
        (
            "Mezzanine Loan",
            f"=IF({NR_MEZZ_TOGGLE},{NR_MEZZ_LENDER_QUOTED},0)",
        ),
        ("Sponsor Equity (plug)", f"={NR_TOTAL_BUDGET}-{NR_CONST_LOAN_AMOUNT}-IF({NR_MEZZ_TOGGLE},{NR_MEZZ_LENDER_QUOTED},0)"),
    ]
    for i, (label, formula) in enumerate(sources):
        row = 4 + i
        sheet.write(row, 3, label, formats["label"])
        sheet.write_formula(row, 4, formula, formats["calc_currency"])
        if label.startswith("Sponsor Equity"):
            define_name_cell(workbook, NR_SPONSOR_EQUITY, SHEET_NAME, row, 4)

    sources_total_row = 4 + len(sources) + 1
    sheet.write(sources_total_row, 3, "Total Sources", formats["label"])
    sheet.write_formula(
        sources_total_row, 4,
        # Total Sources = Const Loan + Mezz (toggled) + Sponsor Equity
        # Sponsor Equity = Total_Budget - Const - Mezz, so Total Sources = Total_Budget by definition.
        # Compute the long way to make the relationship explicit in the formula.
        f"={NR_CONST_LOAN_AMOUNT}+IF({NR_MEZZ_TOGGLE},{NR_MEZZ_LENDER_QUOTED},0)+({NR_TOTAL_BUDGET}-{NR_CONST_LOAN_AMOUNT}-IF({NR_MEZZ_TOGGLE},{NR_MEZZ_LENDER_QUOTED},0))",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_SOURCES_TOTAL, SHEET_NAME, sources_total_row, 4)

    # ─── Balance check ───────────────────────────────────────────────────
    check_row = sources_total_row + 2
    sheet.merge_range(check_row, 0, check_row, 4,
        "Balance Check: Total Uses − Total Sources should equal $0",
        formats["frozen_label"])

    sheet.write(check_row + 1, 0, "Difference", formats["label"])
    sheet.write_formula(
        check_row + 1, 1,
        f"={NR_USES_TOTAL}-{NR_SOURCES_TOTAL}",
        formats["calc_currency"],
    )
