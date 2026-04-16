"""Returns tab — assembles per-month levered cash flow + computes Project IRR/EM.

This is THE keystone tab. It pulls cash flow components from Operating Monthly,
Construction Schedule, and Debt Schedule by row index, applies the engine's
sign conventions, and sums them into a Levered CF column. Project_IRR and
Project_EM are then computed via Excel's native XIRR / SUMIF.

Sign conventions (matches engine line 440-444 in orchestrator.py):
  levered = m_noi - m_dev_costs - am_fee - capex
          + m_const_draws - m_const_interest - m_const_payoff
          + m_perm_fund + m_perm_service + m_perm_payoff
          + sale_net_proceeds

Note: m_const_interest / m_perm_service / m_const_payoff / m_perm_payoff are
already stored as NEGATIVE in the engine's arrays (line 343 explicit). My
Excel storage of construction interest is POSITIVE magnitude (Construction
Schedule col N), so I negate when adding to Levered CF. Debt Schedule col F
is already negative, so I add it directly.

The metric block at the top exposes Project_IRR + Project_EM — the parity
test reads these named ranges.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_AM_FEE_PCT,
    NR_CAPEX_RESERVE_PER_UNIT_MONTH,
    NR_CLOSING_COSTS_PCT,
    NR_CONST_LOAN_AMOUNT,
    NR_DATES_RANGE,
    NR_DSCR_YEAR1_STABILIZED,
    NR_EXIT_VALUE,
    NR_LEVERED_CF_RANGE,
    NR_PERM_DEBT_START_MONTH,
    NR_PERM_LOAN_AMOUNT,
    NR_PHASE_STABILIZATION_START,
    NR_PROJECT_EM,
    NR_PROJECT_IRR,
    NR_SALE_MONTH,
    NR_SALES_COMMISSION_PCT,
    NR_STABILIZED_NOI,
    NR_TOTAL_BUDGET,
    NR_TOTAL_DISTRIBUTIONS,
    NR_TOTAL_EQUITY_CONTRIBUTIONS,
    NR_TOTAL_RESIDENTIAL_UNITS,
    NR_YIELD_ON_COST,
)
from ..tabs.construction import (
    COL_END_BAL as CONST_COL_END_BAL,
    COL_INTEREST as CONST_COL_INTEREST,
    COL_LOAN_DRAW as CONST_COL_LOAN_DRAW,
    COL_TOTAL_DEV as CONST_COL_TOTAL_DEV,
    FIRST_DATA_ROW as CONST_FIRST_DATA_ROW,
    SHEET_NAME as CONST_SHEET,
)
from ..tabs.debt_schedule import (
    COL_BALLOON as DS_COL_BALLOON,
    COL_TOTAL_DS as DS_COL_TOTAL_DS,
    FIRST_DATA_ROW as DS_FIRST_DATA_ROW,
    SHEET_NAME as DS_SHEET,
)
from ..tabs.operating import (
    M_COL_NOI,
    M_FIRST_DATA_ROW,
    MONTHLY_SHEET,
)
from ..utils import define_name_cell, month_date

SHEET_NAME = "Returns"
TOTAL_MONTHS = 120

# Returns tab column layout
COL_MONTH = 0
COL_DATE = 1
COL_NOI = 2
COL_DEV = 3
COL_AM_FEE = 4
COL_CAPEX = 5
COL_CONST_DRAW = 6
COL_CONST_INT = 7
COL_CONST_PAYOFF = 8
COL_PERM_FUND = 9
COL_PERM_SERVICE = 10
COL_PERM_PAYOFF = 11
COL_MEZZ_FUND = 12
COL_MEZZ_PAYOFF = 13
COL_SALE = 14
COL_LEVERED = 15

HEADERS = [
    "Month", "Date", "NOI", "Dev Costs", "AM Fee", "CapEx",
    "Const Draw", "Const Interest", "Const Payoff",
    "Perm Fund", "Perm Service", "Perm Payoff",
    "Mezz Fund", "Mezz Payoff",
    "Sale Net", "Levered CF",
]

METRIC_BLOCK_ROW = 3  # 0-indexed
TABLE_HEADER_ROW = 9
FIRST_DATA_ROW = 10


def _src_cell(sheet: str, source_first_row: int, m: int, col: int) -> str:
    """Build a cross-sheet cell reference for month m on a source tab."""
    src_row = source_first_row + (m - 1)
    quoted_sheet = f"'{sheet}'" if " " in sheet else sheet
    return f"{quoted_sheet}!{xl_rowcol_to_cell(src_row, col)}"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, object] | None = None,
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 7)
    sheet.set_column("B:B", 12)
    sheet.set_column("C:N", 14)

    # ─── Header ──────────────────────────────────────────────────────────
    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, len(HEADERS) - 1, "Returns — Levered Cash Flow & IRR",
                      formats["title"])
    sheet.merge_range(1, 0, 1, len(HEADERS) - 1,
                      "Per-month components pulled from Operating Monthly, Construction Schedule, "
                      "and Debt Schedule. Project IRR uses Excel's native XIRR().",
                      formats["subtitle"])

    # ─── Headline metric block (top of tab) ──────────────────────────────
    # 4 cells in a row, label above value
    sheet.set_row(METRIC_BLOCK_ROW, 16)
    sheet.set_row(METRIC_BLOCK_ROW + 1, 28)
    metric_labels = ["Project IRR", "Project EM", "DSCR Year 1", "Yield on Cost"]
    for i, label in enumerate(metric_labels):
        col_left = i * 3
        col_right = col_left + 2
        if col_right >= len(HEADERS):
            break
        sheet.merge_range(METRIC_BLOCK_ROW, col_left, METRIC_BLOCK_ROW, col_right,
                          label, formats["frozen_label"])

    # Build the data rows first so we know the cell ranges to feed XIRR
    # ─── Table header ────────────────────────────────────────────────────
    sheet.set_row(TABLE_HEADER_ROW, 22)
    for col, header in enumerate(HEADERS):
        sheet.write(TABLE_HEADER_ROW, col, header, formats["table_header"])
    sheet.freeze_panes(FIRST_DATA_ROW, 0)

    acq_date = model.dashboard.acquisition_date

    for m in range(1, TOTAL_MONTHS + 1):
        row = FIRST_DATA_ROW + (m - 1)
        m_cell = xl_rowcol_to_cell(row, COL_MONTH)
        date_cell = xl_rowcol_to_cell(row, COL_DATE)

        # A — Month
        sheet.write_number(row, COL_MONTH, m, formats["calc_number"])
        # B — Date
        if acq_date is not None:
            d = month_date(acq_date, m)
            if d is not None:
                sheet.write_datetime(row, COL_DATE, d, formats["input_date"])

        # C — NOI (positive when income > opex)
        noi_src = _src_cell(MONTHLY_SHEET, M_FIRST_DATA_ROW, m, M_COL_NOI)
        sheet.write_formula(row, COL_NOI, f"={noi_src}", formats["calc_currency"])
        noi_ref = xl_rowcol_to_cell(row, COL_NOI)

        # D — Dev Costs (negate Construction Schedule's positive magnitude)
        dev_src = _src_cell(CONST_SHEET, CONST_FIRST_DATA_ROW, m, CONST_COL_TOTAL_DEV)
        sheet.write_formula(row, COL_DEV, f"=-{dev_src}", formats["calc_currency"])

        # E — AM Fee deduction (only during stabilization)
        # Engine line 314: am_fee_amount = m_noi[m_idx] * db.am_fee
        sheet.write_formula(
            row, COL_AM_FEE,
            f"=IF({m_cell}>={NR_PHASE_STABILIZATION_START},-{noi_ref}*{NR_AM_FEE_PCT},0)",
            formats["calc_currency"],
        )

        # F — CapEx Reserve (only during stabilization)
        # Engine line 315: capex_amount = total_units * capex_per_unit_per_month
        # We use Total_Residential_Units (matches engine's count for residential-heavy deals)
        sheet.write_formula(
            row, COL_CAPEX,
            f"=IF({m_cell}>={NR_PHASE_STABILIZATION_START},"
            f"-{NR_TOTAL_RESIDENTIAL_UNITS}*{NR_CAPEX_RESERVE_PER_UNIT_MONTH},0)",
            formats["calc_currency"],
        )

        # G — Construction Loan Draw (positive in source, no flip)
        draw_src = _src_cell(CONST_SHEET, CONST_FIRST_DATA_ROW, m, CONST_COL_LOAN_DRAW)
        sheet.write_formula(row, COL_CONST_DRAW, f"={draw_src}", formats["calc_currency"])

        # H — Construction Interest (negate — source stores positive magnitude)
        # Engine line 343: m_const_interest[m_idx] = -interest_due
        int_src = _src_cell(CONST_SHEET, CONST_FIRST_DATA_ROW, m, CONST_COL_INTEREST)
        sheet.write_formula(row, COL_CONST_INT, f"=-{int_src}", formats["calc_currency"])

        # I — Construction Loan Payoff (only at perm funding month, negative)
        # Engine line 371: m_const_payoff[m_idx] = -const_loan_balance (ACTUAL running
        # balance, not the sized loan). Interest reserves and under-utilization mean
        # balance < Const_Loan_Amount. Pull Construction Schedule's end balance from
        # the row corresponding to (perm_funding_month - 1) — frozen at export time.
        perm_funding_month = model.dashboard.perm_debt_start_month or 25
        const_payoff_src_row = CONST_FIRST_DATA_ROW + (perm_funding_month - 2)
        _qs = f"'{CONST_SHEET}'" if " " in CONST_SHEET else CONST_SHEET
        const_payoff_src = (
            f"{_qs}!{xl_rowcol_to_cell(const_payoff_src_row, CONST_COL_END_BAL, row_abs=True, col_abs=True)}"
        )
        sheet.write_formula(
            row, COL_CONST_PAYOFF,
            f"=IF({m_cell}={NR_PERM_DEBT_START_MONTH},-{const_payoff_src},0)",
            formats["calc_currency"],
        )

        # J — Perm Loan Funding (only at perm funding month, positive)
        sheet.write_formula(
            row, COL_PERM_FUND,
            f"=IF({m_cell}={NR_PERM_DEBT_START_MONTH},{NR_PERM_LOAN_AMOUNT},0)",
            formats["calc_currency"],
        )

        # K — Perm Debt Service (Debt Schedule col F is already negative)
        ds_src = _src_cell(DS_SHEET, DS_FIRST_DATA_ROW, m, DS_COL_TOTAL_DS)
        sheet.write_formula(row, COL_PERM_SERVICE, f"={ds_src}", formats["calc_currency"])

        # L — Perm Payoff (Debt Schedule col H is already negative at sale month)
        balloon_src = _src_cell(DS_SHEET, DS_FIRST_DATA_ROW, m, DS_COL_BALLOON)
        sheet.write_formula(row, COL_PERM_PAYOFF, f"={balloon_src}", formats["calc_currency"])

        # M — Mezz Fund / N — Mezz Payoff
        # Mezz amounts come from db.budget.mezz_draws and calculate_mezzanine_loan() —
        # no closed-form Excel expression. Freeze to engine values when mezz toggle is on.
        mezz_fund_val = 0.0
        mezz_payoff_val = 0.0
        if engine_result is not None and model.dashboard.mezz_toggle:
            mf = engine_result.get("m_mezz_fund") or []
            mp = engine_result.get("m_mezz_payoff") or []
            if m - 1 < len(mf):
                mezz_fund_val = float(mf[m - 1])
            if m - 1 < len(mp):
                mezz_payoff_val = float(mp[m - 1])
        sheet.write_number(row, COL_MEZZ_FUND, mezz_fund_val, formats["calc_currency"])
        sheet.write_number(row, COL_MEZZ_PAYOFF, mezz_payoff_val, formats["calc_currency"])

        # O — Sale Net Proceeds (only at sale month)
        # = Exit_Value * (1 - sales_commission - closing_costs)
        # Engine: sale_res = calculate_sale_proceeds → net_proceeds = gross - commission - closing
        sheet.write_formula(
            row, COL_SALE,
            f"=IF({m_cell}={NR_SALE_MONTH},"
            f"{NR_EXIT_VALUE}*(1-{NR_SALES_COMMISSION_PCT}-{NR_CLOSING_COSTS_PCT}),0)",
            formats["calc_currency"],
        )

        # N — Levered CF = sum of components C..M
        first_comp = xl_rowcol_to_cell(row, COL_NOI)
        last_comp = xl_rowcol_to_cell(row, COL_SALE)
        sheet.write_formula(
            row, COL_LEVERED,
            f"=SUM({first_comp}:{last_comp})",
            formats["calc_currency"],
        )

    # ─── Build the named-range pointers for headline metrics ──────────────
    levered_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_LEVERED, row_abs=True, col_abs=True)
    levered_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_LEVERED, row_abs=True, col_abs=True)
    dates_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_DATE, row_abs=True, col_abs=True)
    dates_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_DATE, row_abs=True, col_abs=True)

    levered_range = f"'{SHEET_NAME}'!{levered_first}:{levered_last}"
    dates_range = f"'{SHEET_NAME}'!{dates_first}:{dates_last}"

    # Register the ranges as workbook-scoped names for use elsewhere (Waterfall tab)
    workbook.define_name(NR_LEVERED_CF_RANGE, f"={levered_range}")
    workbook.define_name(NR_DATES_RANGE, f"={dates_range}")

    # ─── Headline metric values (under the labels in METRIC_BLOCK_ROW) ───
    # Row METRIC_BLOCK_ROW + 1 holds the values. 4 cells, one per metric.
    # We use merged cells matching the labels above.

    # Project IRR
    sheet.merge_range(
        METRIC_BLOCK_ROW + 1, 0, METRIC_BLOCK_ROW + 1, 2,
        "",
        formats["calc_percent"],
    )
    sheet.write_formula(
        METRIC_BLOCK_ROW + 1, 0,
        f"=IFERROR(XIRR({NR_LEVERED_CF_RANGE},{NR_DATES_RANGE}),0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_PROJECT_IRR, SHEET_NAME, METRIC_BLOCK_ROW + 1, 0)

    # Project EM = SUMIF positive / -SUMIF negative
    sheet.merge_range(
        METRIC_BLOCK_ROW + 1, 3, METRIC_BLOCK_ROW + 1, 5,
        "",
        formats["calc_number"],
    )
    sheet.write_formula(
        METRIC_BLOCK_ROW + 1, 3,
        f'=IFERROR(SUMIF({NR_LEVERED_CF_RANGE},">0")/'
        f'IF(SUMIF({NR_LEVERED_CF_RANGE},"<0")=0,1,-SUMIF({NR_LEVERED_CF_RANGE},"<0")),0)',
        formats["calc_number"],
    )
    define_name_cell(workbook, NR_PROJECT_EM, SHEET_NAME, METRIC_BLOCK_ROW + 1, 3)

    # DSCR Year 1 (already a named range from Debt Schedule)
    sheet.merge_range(
        METRIC_BLOCK_ROW + 1, 6, METRIC_BLOCK_ROW + 1, 8,
        "",
        formats["calc_number"],
    )
    sheet.write_formula(
        METRIC_BLOCK_ROW + 1, 6,
        f"={NR_DSCR_YEAR1_STABILIZED}",
        formats["calc_number"],
    )

    # Yield on Cost = Stabilized_NOI / Total_Budget
    sheet.merge_range(
        METRIC_BLOCK_ROW + 1, 9, METRIC_BLOCK_ROW + 1, 11,
        "",
        formats["calc_percent"],
    )
    sheet.write_formula(
        METRIC_BLOCK_ROW + 1, 9,
        f"={NR_STABILIZED_NOI}/{NR_TOTAL_BUDGET}",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_YIELD_ON_COST, SHEET_NAME, METRIC_BLOCK_ROW + 1, 9)

    # ─── Footer totals ───────────────────────────────────────────────────
    footer_row = FIRST_DATA_ROW + TOTAL_MONTHS + 1

    sheet.write(footer_row, COL_MONTH, "Totals", formats["label"])
    sheet.write(footer_row, COL_NOI - 1 if False else COL_DEV, "Total Equity (out)", formats["label"])
    sheet.write_formula(
        footer_row, COL_LEVERED - 1,
        f'=-SUMIF({NR_LEVERED_CF_RANGE},"<0")',
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_TOTAL_EQUITY_CONTRIBUTIONS,
                     SHEET_NAME, footer_row, COL_LEVERED - 1)

    sheet.write_formula(
        footer_row, COL_LEVERED,
        f'=SUMIF({NR_LEVERED_CF_RANGE},">0")',
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_TOTAL_DISTRIBUTIONS,
                     SHEET_NAME, footer_row, COL_LEVERED)
