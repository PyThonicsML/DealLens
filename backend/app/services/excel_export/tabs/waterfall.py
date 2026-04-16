"""Waterfall tab — GP / LP cash flow split + IRRs.

Phase 1 implementation: STRAIGHT EQUITY-PCT SPLIT.

Per the locked Phase 1 plan decision, multi-tier IRR-based waterfall encoding
is deferred. For Maple Avenue (all hurdles inactive, engine falls back to
db.gp_equity_percent / db.lp_equity_percent at orchestrator.py lines 204-207),
this matches the engine exactly. For Riverside Crossing (active hurdles), this
diverges from engine GP_IRR / LP_IRR — but the parity test only validates
project-level IRR / EM, not GP/LP, so neither reference deal fails.

The Waterfall tab carries an in-sheet note documenting the limitation.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_DATES_RANGE,
    NR_GP_EM,
    NR_GP_EQUITY_PCT,
    NR_GP_IRR,
    NR_GP_TOTAL,
    NR_LEVERED_CF_RANGE,
    NR_LP_EM,
    NR_LP_EQUITY_PCT,
    NR_LP_IRR,
    NR_LP_TOTAL,
    NR_PROJECT_IRR,
)
from ..tabs.returns import (
    COL_DATE as RET_COL_DATE,
    COL_LEVERED as RET_COL_LEVERED,
    COL_MONTH as RET_COL_MONTH,
    FIRST_DATA_ROW as RET_FIRST_DATA_ROW,
    SHEET_NAME as RET_SHEET,
)
from ..utils import define_name_cell, month_date

SHEET_NAME = "Waterfall"
TOTAL_MONTHS = 120

COL_MONTH = 0
COL_DATE = 1
COL_LEVERED = 2
COL_GP_PCT = 3
COL_LP_PCT = 4
COL_GP_CF = 5
COL_LP_CF = 6

HEADERS = [
    "Month", "Date", "Levered CF", "GP %", "LP %", "GP CF", "LP CF",
]

NOTE_ROW = 3
METRIC_HEADER_ROW = 5
METRIC_VALUE_ROW = 6
TABLE_HEADER_ROW = 9
FIRST_DATA_ROW = 10


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 7)
    sheet.set_column("B:B", 12)
    sheet.set_column("C:G", 14)

    # ─── Header ──────────────────────────────────────────────────────────
    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, len(HEADERS) - 1, "Waterfall — GP / LP Cash Flow Split",
                      formats["title"])
    sheet.merge_range(1, 0, 1, len(HEADERS) - 1,
                      "Each month's Levered CF is split GP / LP by the equity percentages on the Assumptions tab.",
                      formats["subtitle"])

    # Phase 1 limitation note
    sheet.set_row(NOTE_ROW, 22)
    sheet.merge_range(
        NOTE_ROW, 0, NOTE_ROW, len(HEADERS) - 1,
        "Phase 1: straight equity-pct split. Multi-tier IRR hurdles deferred — "
        "if your deal has active hurdles, GP/LP IRR shown here will not reflect the promote.",
        formats["warning_banner"],
    )

    # ─── Headline metric block ───────────────────────────────────────────
    metric_labels = ["GP IRR", "LP IRR", "GP Equity Multiple", "LP Equity Multiple"]
    sheet.set_row(METRIC_HEADER_ROW, 16)
    sheet.set_row(METRIC_VALUE_ROW, 24)
    for i, label in enumerate(metric_labels):
        col = i  # one cell each, columns 0..3 (A..D)
        sheet.write(METRIC_HEADER_ROW, col, label, formats["frozen_label"])

    # ─── Table header ────────────────────────────────────────────────────
    sheet.set_row(TABLE_HEADER_ROW, 22)
    for col, header in enumerate(HEADERS):
        sheet.write(TABLE_HEADER_ROW, col, header, formats["table_header"])
    sheet.freeze_panes(FIRST_DATA_ROW, 0)

    acq_date = model.dashboard.acquisition_date

    for m in range(1, TOTAL_MONTHS + 1):
        row = FIRST_DATA_ROW + (m - 1)

        sheet.write_number(row, COL_MONTH, m, formats["calc_number"])
        if acq_date is not None:
            d = month_date(acq_date, m)
            if d is not None:
                sheet.write_datetime(row, COL_DATE, d, formats["input_date"])

        # Levered CF — pull from Returns tab
        ret_levered_row = RET_FIRST_DATA_ROW + (m - 1)
        levered_ref = f"'{RET_SHEET}'!{xl_rowcol_to_cell(ret_levered_row, RET_COL_LEVERED)}"
        sheet.write_formula(row, COL_LEVERED, f"={levered_ref}", formats["calc_currency"])
        levered_cell = xl_rowcol_to_cell(row, COL_LEVERED)

        # GP / LP percentages (constant per row, references Assumptions named range)
        sheet.write_formula(row, COL_GP_PCT, f"={NR_GP_EQUITY_PCT}", formats["calc_percent"])
        sheet.write_formula(row, COL_LP_PCT, f"={NR_LP_EQUITY_PCT}", formats["calc_percent"])
        gp_pct_cell = xl_rowcol_to_cell(row, COL_GP_PCT)
        lp_pct_cell = xl_rowcol_to_cell(row, COL_LP_PCT)

        # GP CF / LP CF = Levered CF * pct
        sheet.write_formula(row, COL_GP_CF, f"={levered_cell}*{gp_pct_cell}", formats["calc_currency"])
        sheet.write_formula(row, COL_LP_CF, f"={levered_cell}*{lp_pct_cell}", formats["calc_currency"])

    # ─── Build cell-range refs for IRR / EM formulas ─────────────────────
    gp_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_GP_CF, row_abs=True, col_abs=True)
    gp_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_GP_CF, row_abs=True, col_abs=True)
    lp_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_LP_CF, row_abs=True, col_abs=True)
    lp_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_LP_CF, row_abs=True, col_abs=True)
    dates_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_DATE, row_abs=True, col_abs=True)
    dates_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_DATE, row_abs=True, col_abs=True)

    gp_range = f"'{SHEET_NAME}'!{gp_first}:{gp_last}"
    lp_range = f"'{SHEET_NAME}'!{lp_first}:{lp_last}"
    dates_range = f"'{SHEET_NAME}'!{dates_first}:{dates_last}"

    # ─── Headline metric values ──────────────────────────────────────────
    # GP IRR = XIRR(GP CF, dates) — straight split means GP_IRR == Project_IRR
    sheet.write_formula(
        METRIC_VALUE_ROW, 0,
        f"=IFERROR(XIRR({gp_range},{dates_range}),0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_GP_IRR, SHEET_NAME, METRIC_VALUE_ROW, 0)

    # LP IRR
    sheet.write_formula(
        METRIC_VALUE_ROW, 1,
        f"=IFERROR(XIRR({lp_range},{dates_range}),0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_LP_IRR, SHEET_NAME, METRIC_VALUE_ROW, 1)

    # GP EM = sum(positive GP CF) / -sum(negative GP CF)
    sheet.write_formula(
        METRIC_VALUE_ROW, 2,
        f'=IFERROR(SUMIF({gp_range},">0")/'
        f'IF(SUMIF({gp_range},"<0")=0,1,-SUMIF({gp_range},"<0")),0)',
        formats["calc_number"],
    )
    define_name_cell(workbook, NR_GP_EM, SHEET_NAME, METRIC_VALUE_ROW, 2)

    # LP EM
    sheet.write_formula(
        METRIC_VALUE_ROW, 3,
        f'=IFERROR(SUMIF({lp_range},">0")/'
        f'IF(SUMIF({lp_range},"<0")=0,1,-SUMIF({lp_range},"<0")),0)',
        formats["calc_number"],
    )
    define_name_cell(workbook, NR_LP_EM, SHEET_NAME, METRIC_VALUE_ROW, 3)

    # ─── Footer totals ───────────────────────────────────────────────────
    footer_row = FIRST_DATA_ROW + TOTAL_MONTHS + 1
    sheet.write(footer_row, COL_MONTH, "Totals", formats["label"])
    sheet.write_formula(
        footer_row, COL_GP_CF,
        f'=SUMIF({gp_range},">0")+SUMIF({gp_range},"<0")',
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_GP_TOTAL, SHEET_NAME, footer_row, COL_GP_CF)
    sheet.write_formula(
        footer_row, COL_LP_CF,
        f'=SUMIF({lp_range},">0")+SUMIF({lp_range},"<0")',
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_LP_TOTAL, SHEET_NAME, footer_row, COL_LP_CF)
