"""Fix-and-Flip Returns tab — profit, margin, partnership split.

XIRR and equity multiple are frozen from engine output (matches refi pattern —
XIRR on synthetic dated cash flows is complex to reproduce exactly in Excel
formulas and adds parity risk).
"""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_FF_ANNUALIZED_MARGIN,
    NR_FF_EQUITY_MULTIPLE,
    NR_FF_HOLD,
    NR_FF_LEVERED_IRR,
    NR_FF_LOAN_AMOUNT,
    NR_FF_LP_CONTRIB,
    NR_FF_LP_DIST,
    NR_FF_LP_EQUITY,
    NR_FF_LP_OWN,
    NR_FF_LP_PROFIT,
    NR_FF_NET_PROJECT_PROFIT,
    NR_FF_NET_SALE_PROCEEDS,
    NR_FF_PROFIT_MARGIN,
    NR_FF_SPONSOR_CONTRIB,
    NR_FF_SPONSOR_DIST,
    NR_FF_SPONSOR_EQUITY,
    NR_FF_SPONSOR_OWN,
    NR_FF_SPONSOR_PROFIT,
    NR_FF_TOTAL_EQUITY,
)
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Returns"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 30)
    sheet.set_column("B:B", 18)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 1, "Returns — Fix & Flip", formats["title"])
    sheet.merge_range(
        1, 0, 1, 1,
        "Profit and partnership splits are live formulas. IRR and equity multiple are frozen from the engine at export time.",
        formats["subtitle"],
    )

    row = 3

    # ─── Project Returns ─────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Project Returns", formats["section"])
    row += 1
    sheet.write(row, 0, "Net Project Profit", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_NET_SALE_PROCEEDS}-{NR_FF_LOAN_AMOUNT}-{NR_FF_TOTAL_EQUITY}",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_FF_NET_PROJECT_PROFIT, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Profit Margin", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_FF_NET_PROJECT_PROFIT}/{NR_FF_TOTAL_EQUITY},0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_FF_PROFIT_MARGIN, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Annualized Margin", formats["label"])
    sheet.write_formula(
        row, 1,
        f"=IFERROR({NR_FF_PROFIT_MARGIN}/({NR_FF_HOLD}/12),0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_FF_ANNUALIZED_MARGIN, SHEET_NAME, row, 1)
    row += 2

    # ─── Frozen returns from engine ──────────────────────────────────────
    returns = (engine_result or {}).get("returns", {}) or {}
    sheet.merge_range(row, 0, row, 1, "Engine-Computed Returns", formats["section"])
    row += 1
    sheet.write(row, 0, "Equity Multiple", formats["frozen_label"])
    sheet.write_number(row, 1, safe_number(returns.get("equity_multiple")), formats["frozen_value"])
    define_name_cell(workbook, NR_FF_EQUITY_MULTIPLE, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Levered IRR", formats["frozen_label"])
    irr_fmt = workbook.add_format({
        "font_size": 10,
        "italic": True,
        "font_color": "#888888",
        "bg_color": "#F4F2ED",
        "border": 1,
        "border_color": "#D4D4D4",
        "align": "right",
        "num_format": "0.00%",
    })
    sheet.write_number(row, 1, safe_number(returns.get("levered_irr")), irr_fmt)
    define_name_cell(workbook, NR_FF_LEVERED_IRR, SHEET_NAME, row, 1)
    row += 2

    # ─── Partnership Split ───────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Partnership — Sponsor", formats["section"])
    row += 1
    sheet.write(row, 0, "Contribution", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_SPONSOR_EQUITY}", formats["calc_currency"])
    row += 1
    sheet.write(row, 0, "Profit", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_NET_PROJECT_PROFIT}*{NR_FF_SPONSOR_OWN}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_SPONSOR_PROFIT, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Distribution", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_SPONSOR_EQUITY}+{NR_FF_SPONSOR_PROFIT}",
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_FF_SPONSOR_DIST, SHEET_NAME, row, 1)
    row += 2

    sheet.merge_range(row, 0, row, 1, "Partnership — LP", formats["section"])
    row += 1
    sheet.write(row, 0, "Contribution", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_LP_EQUITY}", formats["calc_currency"])
    row += 1
    sheet.write(row, 0, "Profit", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_NET_PROJECT_PROFIT}*{NR_FF_LP_OWN}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_LP_PROFIT, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Distribution", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_LP_EQUITY}+{NR_FF_LP_PROFIT}",
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_FF_LP_DIST, SHEET_NAME, row, 1)
