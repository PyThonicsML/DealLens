"""Refinance Rent Roll tab — individual unit tables with footer totals."""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import NR_REFI_COM_GPR, NR_REFI_RES_GPR, NR_REFI_UNIT_FEES_ANNUAL
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Rent Roll"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    refi = model.refinance
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 8, "Rent Roll — Residential & Commercial", formats["title"])
    sheet.merge_range(1, 0, 1, 8,
                      "Per-unit rent and fee detail. Annual totals feed into the P&L tab.",
                      formats["subtitle"])

    row = 3

    # ─── Residential ─────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 8, "Residential Units", formats["section"])
    row += 1
    res_headers = ["Unit", "Beds", "Baths", "SF", "Mo Rent", "Utility", "Parking", "Bike", "Annual Rent"]
    widths = [8, 6, 6, 7, 11, 10, 10, 8, 13]
    for c, (h, w) in enumerate(zip(res_headers, widths)):
        sheet.set_column(c, c, w)
        sheet.write(row, c, h, formats["table_header"])
    row += 1
    first_res_row = row

    for u in refi.residential_units:
        sheet.write(row, 0, u.unit_id or "", formats["input_text"])
        sheet.write_number(row, 1, u.beds or 0, formats["input_number"])
        sheet.write_number(row, 2, u.baths or 0, formats["input_number"])
        sheet.write_number(row, 3, u.sf or 0, formats["input_number"])
        sheet.write_number(row, 4, safe_number(u.monthly_rent), formats["input_currency"])
        sheet.write_number(row, 5, safe_number(u.monthly_utility_fee), formats["input_currency"])
        sheet.write_number(row, 6, safe_number(u.monthly_parking), formats["input_currency"])
        sheet.write_number(row, 7, safe_number(u.monthly_bike_parking), formats["input_currency"])
        rent_cell = xl_rowcol_to_cell(row, 4)
        sheet.write_formula(row, 8, f"={rent_cell}*12", formats["calc_currency"])
        row += 1

    last_res_row = row - 1

    # Residential footer: GPR + unit fees
    sheet.write(row, 0, "Total", formats["label"])
    if first_res_row <= last_res_row:
        rent_range = f"{xl_rowcol_to_cell(first_res_row, 8)}:{xl_rowcol_to_cell(last_res_row, 8)}"
        sheet.write_formula(row, 8, f"=SUM({rent_range})", formats["subtotal_currency"])
        define_name_cell(workbook, NR_REFI_RES_GPR, SHEET_NAME, row, 8)

        # Unit-based fee totals (utility + parking + bike) annualized
        util_range = f"{xl_rowcol_to_cell(first_res_row, 5)}:{xl_rowcol_to_cell(last_res_row, 5)}"
        park_range = f"{xl_rowcol_to_cell(first_res_row, 6)}:{xl_rowcol_to_cell(last_res_row, 6)}"
        bike_range = f"{xl_rowcol_to_cell(first_res_row, 7)}:{xl_rowcol_to_cell(last_res_row, 7)}"
        res_fees_formula = f"=(SUM({util_range})+SUM({park_range})+SUM({bike_range}))*12"
    else:
        sheet.write_number(row, 8, 0, formats["subtotal_currency"])
        define_name_cell(workbook, NR_REFI_RES_GPR, SHEET_NAME, row, 8)
        res_fees_formula = "=0"
    res_fees_row = row + 1
    row += 2

    # ─── Commercial ──────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 8, "Commercial Tenants", formats["section"])
    row += 1
    com_headers = ["Unit", "Tenant", "SF", "Mo Rent", "CAM", "NNN", "Annual Rent", "", ""]
    for c, h in enumerate(com_headers):
        if h:
            sheet.write(row, c, h, formats["table_header"])
    row += 1
    first_com_row = row

    for t in refi.commercial_tenants:
        sheet.write(row, 0, t.unit_id or "", formats["input_text"])
        sheet.write(row, 1, t.tenant_name or "", formats["input_text"])
        sheet.write_number(row, 2, t.sf or 0, formats["input_number"])
        sheet.write_number(row, 3, safe_number(t.monthly_rent), formats["input_currency"])
        sheet.write_number(row, 4, safe_number(t.monthly_cam), formats["input_currency"])
        sheet.write_number(row, 5, safe_number(t.monthly_nnn), formats["input_currency"])
        rent_cell = xl_rowcol_to_cell(row, 3)
        sheet.write_formula(row, 6, f"={rent_cell}*12", formats["calc_currency"])
        row += 1

    last_com_row = row - 1

    # Commercial footer: GPR + CAM/NNN fees
    sheet.write(row, 0, "Total", formats["label"])
    if first_com_row <= last_com_row:
        com_rent_range = f"{xl_rowcol_to_cell(first_com_row, 6)}:{xl_rowcol_to_cell(last_com_row, 6)}"
        sheet.write_formula(row, 6, f"=SUM({com_rent_range})", formats["subtotal_currency"])
        define_name_cell(workbook, NR_REFI_COM_GPR, SHEET_NAME, row, 6)

        cam_range = f"{xl_rowcol_to_cell(first_com_row, 4)}:{xl_rowcol_to_cell(last_com_row, 4)}"
        nnn_range = f"{xl_rowcol_to_cell(first_com_row, 5)}:{xl_rowcol_to_cell(last_com_row, 5)}"
        com_fees_formula = f"=(SUM({cam_range})+SUM({nnn_range}))*12"
    else:
        sheet.write_number(row, 6, 0, formats["subtotal_currency"])
        define_name_cell(workbook, NR_REFI_COM_GPR, SHEET_NAME, row, 6)
        com_fees_formula = "=0"

    row += 2

    # ─── Unit Fees Annual (combined residential + commercial) ────────────
    sheet.write(row, 0, "Unit-Based Fees (Annual)", formats["label"])
    sheet.write_formula(row, 1, f"{res_fees_formula}+{com_fees_formula.lstrip('=')}", formats["calc_currency"])
    define_name_cell(workbook, NR_REFI_UNIT_FEES_ANNUAL, SHEET_NAME, row, 1)
