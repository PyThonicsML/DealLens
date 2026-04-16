"""Fix-and-Flip Waterfall tab — GP/LP tier allocation from engine results.

Written only when waterfall_mode == "multi_tier" and tiers are configured.
Displays the engine's waterfall_breakdown (computed via build_fixflip_equity_cf
+ calculate_waterfall) as a summary table with headline GP/LP IRR and EM.

Structure mirrors the Refinance waterfall tab — the waterfall_breakdown payload
is deal-type-agnostic, so the display logic is identical.
"""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import NR_GP_EM, NR_GP_IRR, NR_GP_TOTAL, NR_LP_EM, NR_LP_IRR, NR_LP_TOTAL
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Waterfall"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any],
) -> None:
    wb_data = engine_result.get("waterfall_breakdown") if engine_result else None
    if not wb_data:
        return

    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 22)
    sheet.set_column("B:G", 16)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 5, "Waterfall — GP / LP Distribution", formats["title"])
    sheet.merge_range(
        1, 0, 1, 5,
        "N-tier IRR-based waterfall applied to synthetic equity cash flows.",
        formats["subtitle"],
    )

    row = 3

    metric_labels = ["GP IRR", "LP IRR", "GP Equity Multiple", "LP Equity Multiple"]
    sheet.set_row(row, 16)
    for i, label in enumerate(metric_labels):
        sheet.write(row, i, label, formats["frozen_label"])
    row += 1
    sheet.set_row(row, 24)

    sheet.write_number(row, 0, safe_number(wb_data.get("gp_irr")), formats["calc_percent"])
    define_name_cell(workbook, NR_GP_IRR, SHEET_NAME, row, 0)
    sheet.write_number(row, 1, safe_number(wb_data.get("lp_irr")), formats["calc_percent"])
    define_name_cell(workbook, NR_LP_IRR, SHEET_NAME, row, 1)
    sheet.write_number(row, 2, safe_number(wb_data.get("gp_equity_multiple")), formats["calc_number"])
    define_name_cell(workbook, NR_GP_EM, SHEET_NAME, row, 2)
    sheet.write_number(row, 3, safe_number(wb_data.get("lp_equity_multiple")), formats["calc_number"])
    define_name_cell(workbook, NR_LP_EM, SHEET_NAME, row, 3)
    row += 2

    sheet.merge_range(row, 0, row, 5, "Tier Allocation", formats["section"])
    row += 1

    tier_headers = ["Tier", "Hurdle", "GP Promote", "Total Distributed", "GP Amount", "LP Amount"]
    for c, h in enumerate(tier_headers):
        sheet.write(row, c, h, formats["table_header"])
    row += 1

    for t in wb_data.get("tiers", []) or []:
        sheet.write(row, 0, t.get("label", ""), formats["label"])
        hurdle = t.get("irr_hurdle")
        if hurdle is not None:
            sheet.write_number(row, 1, hurdle, formats["calc_percent"])
        else:
            sheet.write(row, 1, "—", formats["frozen_value"])
        sheet.write_number(row, 2, safe_number(t.get("gp_promote_pct")), formats["calc_percent"])
        sheet.write_number(row, 3, safe_number(t.get("total_distributed")), formats["calc_currency"])
        sheet.write_number(row, 4, safe_number(t.get("gp_amount")), formats["calc_currency"])
        sheet.write_number(row, 5, safe_number(t.get("lp_amount")), formats["calc_currency"])
        row += 1

    row += 1
    sheet.write(row, 0, "GP Total", formats["label"])
    sheet.write_number(row, 4, safe_number(wb_data.get("gp_total")), formats["subtotal_currency"])
    define_name_cell(workbook, NR_GP_TOTAL, SHEET_NAME, row, 4)

    sheet.write(row + 1, 0, "LP Total", formats["label"])
    sheet.write_number(row + 1, 5, safe_number(wb_data.get("lp_total")), formats["subtotal_currency"])
    define_name_cell(workbook, NR_LP_TOTAL, SHEET_NAME, row + 1, 5)
