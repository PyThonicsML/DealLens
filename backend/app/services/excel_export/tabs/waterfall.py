"""Waterfall tab — GP / LP cash flow split + IRRs.

Two modes:
  - **simple** (default): straight equity-pct split. GP CF = Levered × GP_Equity_Pct.
  - **multi_tier**: European-style IRR-based waterfall. Tier boundaries computed via
    closed-form XNPV (no binary search, no circular refs). Analyst can edit cap rate
    or rent and the tier allocations recalculate natively in Excel.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import DEFAULT_WATERFALL_TIERS, ProformaModel

from ..named_ranges import (
    NR_DATES_RANGE,
    NR_GP_CATCHUP,
    NR_GP_EM,
    NR_GP_EQUITY_PCT,
    NR_GP_IRR,
    NR_GP_TOTAL,
    NR_LEVERED_CF_RANGE,
    NR_LP_EM,
    NR_LP_EQUITY_PCT,
    NR_LP_IRR,
    NR_LP_TOTAL,
    NR_SALE_MONTH,
    NR_WF_EFF_GP_RATIO,
    NR_WF_EFF_LP_RATIO,
    NR_WF_GP_TOTAL_DIST,
    NR_WF_LP_TOTAL_DIST,
    NR_WF_RESIDUAL_PROMOTE,
    NR_WF_TOTAL_DISTRIBUTABLE,
)
from ..tabs.returns import (
    COL_DATE as RET_COL_DATE,
    COL_LEVERED as RET_COL_LEVERED,
    COL_MONTH as RET_COL_MONTH,
    FIRST_DATA_ROW as RET_FIRST_DATA_ROW,
    SHEET_NAME as RET_SHEET,
)
from ..utils import catchup_formula, define_name_cell, month_date

SHEET_NAME = "Waterfall"
TOTAL_MONTHS = 120

# ─── Simple-mode column layout (unchanged from Phase 1) ─────────────────────
COL_MONTH = 0
COL_DATE = 1
COL_LEVERED = 2
COL_LP_CONTRIB = 3
COL_GP_PCT = 4
COL_LP_PCT = 5
COL_GP_CF = 6
COL_LP_CF = 7
# European CF columns (multi_tier only) — lump-sum at exit for XIRR alignment
COL_GP_EURO = 8
COL_LP_EURO = 9

HEADERS_SIMPLE = [
    "Month", "Date", "Levered CF", "LP Contrib", "GP %", "LP %", "GP CF", "LP CF",
]

HEADERS_MULTI = [
    "Month", "Date", "Levered CF", "LP Contrib", "GP %", "LP %", "GP CF", "LP CF",
    "GP Euro", "LP Euro",
]

NOTE_ROW = 3
METRIC_HEADER_ROW = 5
METRIC_VALUE_ROW = 6
TABLE_HEADER_ROW = 9
FIRST_DATA_ROW = 10

# Tier allocation block — to the right of the monthly table
TIER_BLOCK_COL = 11   # column L (after GP Euro / LP Euro columns)
TIER_BLOCK_ROW = 3    # starting row


def _is_multi_tier(model: ProformaModel) -> bool:
    ms = model.model_settings
    if ms is None:
        return False
    # waterfall_mode is the string the engine checks (orchestrator line 570).
    # Only enable multi_tier if the mode is explicitly set AND tiers exist.
    # This prevents stale waterfall_mode from triggering the tier block when
    # the user switched back to a simple structure but the DB wasn't fully cleaned.
    if ms.waterfall_mode != "multi_tier":
        return False
    tiers = ms.waterfall_tiers
    return tiers is not None and len(tiers) > 0


def _get_tier_configs(model: ProformaModel):
    ms = model.model_settings
    tiers = (ms.waterfall_tiers if ms and ms.waterfall_tiers else DEFAULT_WATERFALL_TIERS)
    residual_promote = ms.residual_gp_promote_pct if ms else 0.50
    gp_eq = (ms.gp_equity_share if ms and ms.gp_equity_share is not None
             else model.dashboard.gp_equity_percent)
    lp_eq = (ms.lp_equity_share if ms and ms.lp_equity_share is not None
             else model.dashboard.lp_equity_percent)
    return tiers, residual_promote, gp_eq, lp_eq


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any] | None = None,
) -> None:
    multi = _is_multi_tier(model)
    headers = HEADERS_MULTI if multi else HEADERS_SIMPLE

    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 7)
    sheet.set_column("B:B", 12)
    sheet.set_column("C:J", 14)

    # ─── Header ──────────────────────────────────────────────────────────
    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, len(headers) - 1, "Waterfall — GP / LP Cash Flow Split",
                      formats["title"])

    if multi:
        sheet.merge_range(1, 0, 1, len(headers) - 1,
                          "European-style IRR-based waterfall. Tier boundaries computed live via XNPV. "
                          "Edit assumptions and all allocations recalculate.",
                          formats["subtitle"])
    else:
        sheet.merge_range(1, 0, 1, len(headers) - 1,
                          "Each month's Levered CF is split GP / LP by the equity percentages "
                          "on the Assumptions tab.",
                          formats["subtitle"])

        sheet.set_row(NOTE_ROW, 22)
        sheet.merge_range(
            NOTE_ROW, 0, NOTE_ROW, len(headers) - 1,
            "Straight equity-pct split. To enable multi-tier IRR waterfall, "
            "set Waterfall Mode to 'multi_tier' in Model Settings and re-export.",
            formats["warning_banner"],
        )

    # ─── Headline metric block ───────────────────────────────────────────
    metric_labels = ["GP IRR", "LP IRR", "GP Equity Multiple", "LP Equity Multiple"]
    sheet.set_row(METRIC_HEADER_ROW, 16)
    sheet.set_row(METRIC_VALUE_ROW, 24)
    for i, label in enumerate(metric_labels):
        sheet.write(METRIC_HEADER_ROW, i, label, formats["frozen_label"])

    # ─── Table header ────────────────────────────────────────────────────
    sheet.set_row(TABLE_HEADER_ROW, 22)
    for col, header in enumerate(headers):
        sheet.write(TABLE_HEADER_ROW, col, header, formats["table_header"])
    sheet.freeze_panes(FIRST_DATA_ROW, 0)

    # ─── Multi-tier: build tier allocation block FIRST (so named ranges
    #     exist before the monthly rows reference them) ───────────────────
    if multi:
        _build_tier_block(workbook, sheet, model, formats)

    # ─── Monthly rows ────────────────────────────────────────────────────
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

        # LP Contribution helper (for XNPV input)
        sheet.write_formula(
            row, COL_LP_CONTRIB,
            f"=IF({levered_cell}<0,{levered_cell}*{NR_LP_EQUITY_PCT},0)",
            formats["calc_currency"],
        )

        if multi:
            # Multi-tier: contributions split by equity %, distributions by effective ratio
            eff_gp = NR_WF_EFF_GP_RATIO
            eff_lp = NR_WF_EFF_LP_RATIO

            sheet.write_formula(
                row, COL_GP_PCT,
                f"=IF({levered_cell}<0,{NR_GP_EQUITY_PCT},{eff_gp})",
                formats["calc_percent"],
            )
            sheet.write_formula(
                row, COL_LP_PCT,
                f"=IF({levered_cell}<0,{NR_LP_EQUITY_PCT},{eff_lp})",
                formats["calc_percent"],
            )
        else:
            # Simple mode: constant equity split
            sheet.write_formula(row, COL_GP_PCT, f"={NR_GP_EQUITY_PCT}", formats["calc_percent"])
            sheet.write_formula(row, COL_LP_PCT, f"={NR_LP_EQUITY_PCT}", formats["calc_percent"])

        gp_pct_cell = xl_rowcol_to_cell(row, COL_GP_PCT)
        lp_pct_cell = xl_rowcol_to_cell(row, COL_LP_PCT)
        sheet.write_formula(row, COL_GP_CF, f"={levered_cell}*{gp_pct_cell}", formats["calc_currency"])
        sheet.write_formula(row, COL_LP_CF, f"={levered_cell}*{lp_pct_cell}", formats["calc_currency"])

        if multi:
            # European CF: contributions at their dates, total dist at sale month only.
            # Engine's calculate_waterfall pools all positive CFs and distributes at exit.
            m_cell = xl_rowcol_to_cell(row, COL_MONTH)
            sheet.write_formula(
                row, COL_GP_EURO,
                f"=IF({levered_cell}<0,{levered_cell}*{NR_GP_EQUITY_PCT},"
                f"IF({m_cell}={NR_SALE_MONTH},{NR_WF_GP_TOTAL_DIST},0))",
                formats["calc_currency"],
            )
            sheet.write_formula(
                row, COL_LP_EURO,
                f"=IF({levered_cell}<0,{levered_cell}*{NR_LP_EQUITY_PCT},"
                f"IF({m_cell}={NR_SALE_MONTH},{NR_WF_LP_TOTAL_DIST},0))",
                formats["calc_currency"],
            )

    # ─── Range refs for IRR / EM ─────────────────────────────────────────
    gp_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_GP_CF, row_abs=True, col_abs=True)
    gp_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_GP_CF, row_abs=True, col_abs=True)
    lp_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_LP_CF, row_abs=True, col_abs=True)
    lp_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_LP_CF, row_abs=True, col_abs=True)
    dates_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_DATE, row_abs=True, col_abs=True)
    dates_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_DATE, row_abs=True, col_abs=True)

    gp_range = f"'{SHEET_NAME}'!{gp_first}:{gp_last}"
    lp_range = f"'{SHEET_NAME}'!{lp_first}:{lp_last}"
    dates_range = f"'{SHEET_NAME}'!{dates_first}:{dates_last}"

    if multi:
        # Use European CF columns for headline IRR — matches engine's calculate_waterfall
        gp_euro_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_GP_EURO, row_abs=True, col_abs=True)
        gp_euro_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_GP_EURO, row_abs=True, col_abs=True)
        lp_euro_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_LP_EURO, row_abs=True, col_abs=True)
        lp_euro_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_LP_EURO, row_abs=True, col_abs=True)
        irr_gp_range = f"'{SHEET_NAME}'!{gp_euro_first}:{gp_euro_last}"
        irr_lp_range = f"'{SHEET_NAME}'!{lp_euro_first}:{lp_euro_last}"
    else:
        irr_gp_range = gp_range
        irr_lp_range = lp_range

    # ─── Headline metric formulas ────────────────────────────────────────
    sheet.write_formula(METRIC_VALUE_ROW, 0,
                        f"=IFERROR(XIRR({irr_gp_range},{dates_range}),0)",
                        formats["calc_percent"])
    define_name_cell(workbook, NR_GP_IRR, SHEET_NAME, METRIC_VALUE_ROW, 0)

    sheet.write_formula(METRIC_VALUE_ROW, 1,
                        f"=IFERROR(XIRR({irr_lp_range},{dates_range}),0)",
                        formats["calc_percent"])
    define_name_cell(workbook, NR_LP_IRR, SHEET_NAME, METRIC_VALUE_ROW, 1)

    # EM uses European CF in multi_tier (lump-sum dist / lump-sum contrib)
    em_gp_range = irr_gp_range if multi else gp_range
    em_lp_range = irr_lp_range if multi else lp_range

    sheet.write_formula(
        METRIC_VALUE_ROW, 2,
        f'=IFERROR(SUMIF({em_gp_range},">0")/'
        f'IF(SUMIF({em_gp_range},"<0")=0,1,-SUMIF({em_gp_range},"<0")),0)',
        formats["calc_number"],
    )
    define_name_cell(workbook, NR_GP_EM, SHEET_NAME, METRIC_VALUE_ROW, 2)

    sheet.write_formula(
        METRIC_VALUE_ROW, 3,
        f'=IFERROR(SUMIF({em_lp_range},">0")/'
        f'IF(SUMIF({em_lp_range},"<0")=0,1,-SUMIF({em_lp_range},"<0")),0)',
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


# ═══════════════════════════════════════════════════════════════════════════════
# Multi-tier allocation block (right-hand side of the Waterfall tab)
# ═══════════════════════════════════════════════════════════════════════════════

def _build_tier_block(
    workbook: xlsxwriter.Workbook,
    sheet: xlsxwriter.Workbook.worksheet_class,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    """Write the European-waterfall tier allocation block in columns J–P."""
    tiers, residual_promote, gp_eq, lp_eq = _get_tier_configs(model)
    n_tiers = len(tiers)

    C = TIER_BLOCK_COL  # column J = 9
    R = TIER_BLOCK_ROW  # row 3

    sheet.set_column(C, C + 6, 14)

    # ─── LP Contrib range ref (column D, rows FIRST_DATA_ROW..+119) ──────
    lpc_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_LP_CONTRIB, row_abs=True, col_abs=True)
    lpc_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_LP_CONTRIB, row_abs=True, col_abs=True)
    lpc_range = f"{lpc_first}:{lpc_last}"

    dates_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_DATE, row_abs=True, col_abs=True)
    dates_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_DATE, row_abs=True, col_abs=True)
    dates_range = f"{dates_first}:{dates_last}"

    levered_first = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_LEVERED, row_abs=True, col_abs=True)
    levered_last = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_LEVERED, row_abs=True, col_abs=True)
    levered_range = f"{levered_first}:{levered_last}"

    first_date_cell = xl_rowcol_to_cell(FIRST_DATA_ROW, COL_DATE, row_abs=True, col_abs=True)
    last_date_cell = xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_DATE, row_abs=True, col_abs=True)

    # ─── Title + Total Distributable ─────────────────────────────────────
    sheet.merge_range(R, C, R, C + 6,
                      "TIER ALLOCATION — EUROPEAN WATERFALL",
                      formats["section"])
    R += 1  # row 4

    sheet.write(R, C, "Total Distributable", formats["label"])
    sheet.write_formula(R, C + 1,
                        f'=SUMIF({levered_range},">0")',
                        formats["calc_currency"])
    td_cell = xl_rowcol_to_cell(R, C + 1, row_abs=True, col_abs=True)
    define_name_cell(workbook, NR_WF_TOTAL_DISTRIBUTABLE, SHEET_NAME, R, C + 1)

    sheet.write(R, C + 3, "Exit Date", formats["label"])
    sheet.write_formula(R, C + 4, f"={last_date_cell}", formats["input_date"])
    exit_date_cell = xl_rowcol_to_cell(R, C + 4, row_abs=True, col_abs=True)

    sheet.write(R, C + 5, "First Date", formats["label"])
    sheet.write_formula(R, C + 6, f"={first_date_cell}", formats["input_date"])
    first_date_ref = xl_rowcol_to_cell(R, C + 6, row_abs=True, col_abs=True)

    R += 1  # row 5 — column headers for tier table
    tier_headers = ["Tier", "Hurdle", "Promote", "LP Eff %", "Fill", "LP $", "GP $"]
    for i, h in enumerate(tier_headers):
        sheet.write(R, C + i, h, formats["table_header"])

    # ─── Per-tier rows ───────────────────────────────────────────────────
    ms = model.model_settings
    gp_catchup_enabled = bool(ms and ms.gp_catchup)
    prev_T_cell: Optional[str] = None
    prev_remaining_cell: Optional[str] = None
    remaining_col = C + 8  # T_col + 1; constant across tiers, lift out of loop
    # Collect GP $ / LP $ cells inline — used later for the GP Total / LP Total
    # subtotals. Avoids the brittle row-index reconstruction that breaks when an
    # optional catchup row is inserted.
    gp_amount_cells: List[str] = []
    lp_amount_cells: List[str] = []

    for k, tier_cfg in enumerate(tiers):
        R += 1
        hurdle = tier_cfg.irr_hurdle
        promote = tier_cfg.gp_promote_pct

        # Effective GP/LP pcts: GP_eff = promote + gp_equity * (1 - promote)
        gp_eff = promote + gp_eq * (1.0 - promote)
        lp_eff = 1.0 - gp_eff

        # Col 0: label
        sheet.write(R, C, f"Tier {k + 1}", formats["label"])

        # Col 1: Hurdle rate (input)
        sheet.write_number(R, C + 1, hurdle, formats["input_percent"])
        hurdle_cell = xl_rowcol_to_cell(R, C + 1, row_abs=True, col_abs=True)
        workbook.define_name(
            f"WF_Tier_{k+1}_Hurdle",
            f"='{SHEET_NAME}'!{hurdle_cell}",
        )

        # Col 2: Promote pct (input)
        sheet.write_number(R, C + 2, promote, formats["input_percent"])
        promote_cell = xl_rowcol_to_cell(R, C + 2, row_abs=True, col_abs=True)
        workbook.define_name(
            f"WF_Tier_{k+1}_Promote",
            f"='{SHEET_NAME}'!{promote_cell}",
        )

        # Col 3: LP Effective % (formula)
        # LP_Eff = 1 - (Promote + GP_Equity * (1 - Promote))
        sheet.write_formula(
            R, C + 3,
            f"=1-({promote_cell}+{NR_GP_EQUITY_PCT}*(1-{promote_cell}))",
            formats["calc_percent"],
        )
        lp_eff_cell = xl_rowcol_to_cell(R, C + 3, row_abs=True, col_abs=True)

        # T(r): LP terminal value threshold
        # T = -XNPV(hurdle, LP_Contrib, Dates) * (1+hurdle)^((exit-first)/365)
        # We put T in a hidden helper cell to the right
        T_col = C + 7  # column Q area — helper
        sheet.write_formula(
            R, T_col,
            f"=-XNPV({hurdle_cell},{lpc_range},{dates_range})"
            f"*(1+{hurdle_cell})^(({exit_date_cell}-{first_date_ref})/365)",
            formats["calc_currency"],
        )
        T_cell = xl_rowcol_to_cell(R, T_col, row_abs=True, col_abs=True)

        # Col 4: Fill
        if k == 0:
            # Fill_1 = MIN(T_1 / LP_Eff_1, Total_Distributable)
            sheet.write_formula(
                R, C + 4,
                f"=MIN({T_cell}/{lp_eff_cell},{td_cell})",
                formats["calc_currency"],
            )
        else:
            # Marginal LP = T_k - T_{k-1}; Fill_k = MIN(Marginal / LP_Eff, Remaining)
            sheet.write_formula(
                R, C + 4,
                f"=MIN(MAX(0,{T_cell}-{prev_T_cell})/{lp_eff_cell},{prev_remaining_cell})",
                formats["calc_currency"],
            )
        fill_cell = xl_rowcol_to_cell(R, C + 4, row_abs=True, col_abs=True)

        # Col 5: LP $ = Fill * LP_Eff
        sheet.write_formula(R, C + 5, f"={fill_cell}*{lp_eff_cell}", formats["calc_currency"])
        lp_amt_cell = xl_rowcol_to_cell(R, C + 5, row_abs=True, col_abs=True)

        # Col 6: GP $ = Fill * (1 - LP_Eff)
        sheet.write_formula(R, C + 6, f"={fill_cell}*(1-{lp_eff_cell})", formats["calc_currency"])
        gp_amt_cell = xl_rowcol_to_cell(R, C + 6, row_abs=True, col_abs=True)

        # Remaining (helper, col T_col+1)
        if k == 0:
            sheet.write_formula(R, remaining_col,
                                f"={td_cell}-{fill_cell}",
                                formats["calc_currency"])
        else:
            sheet.write_formula(R, remaining_col,
                                f"={prev_remaining_cell}-{fill_cell}",
                                formats["calc_currency"])

        prev_T_cell = T_cell
        prev_remaining_cell = xl_rowcol_to_cell(R, remaining_col, row_abs=True, col_abs=True)
        gp_amount_cells.append(gp_amt_cell)
        lp_amount_cells.append(lp_amt_cell)

        # Insert GP Catch-Up row after Tier 1 when catchup is enabled and
        # Tier 2 exists to source the promote pct. Catchup math mirrors
        # waterfall.py::_calculate_catchup:
        #   MIN(tier1_LP / (1 - tier2_promote) * tier2_promote, remaining)
        if k == 0 and gp_catchup_enabled and n_tiers > 1:
            R += 1  # catchup row
            # Tier 2 gets written in the next loop iteration at R+1 (one row
            # past the catchup row). Predict that cell now so the catchup
            # formula can forward-reference Tier 2's promote.
            tier2_promote_cell = xl_rowcol_to_cell(R + 1, C + 2, row_abs=True, col_abs=True)
            sheet.write(R, C, "GP Catch-Up", formats["label"])
            sheet.write(R, C + 1, "—", formats["frozen_value"])
            # Promote = 100% (definitional — catchup always goes to GP). Writing
            # as a value in calc format keeps the column arithmetic uniform
            # (LP_Eff resolves to 0, LP $ to 0, GP $ to Fill).
            sheet.write_number(R, C + 2, 1.0, formats["calc_percent"])
            cu_promote_cell = xl_rowcol_to_cell(R, C + 2, row_abs=True, col_abs=True)
            sheet.write_formula(
                R, C + 3,
                f"=1-({cu_promote_cell}+{NR_GP_EQUITY_PCT}*(1-{cu_promote_cell}))",
                formats["calc_percent"],
            )
            cu_lp_eff_cell = xl_rowcol_to_cell(R, C + 3, row_abs=True, col_abs=True)
            # Fill = catchup amount, clamped at remaining. Engine uses LP's
            # Tier-1 *profit* (distribution − contributions), not the full
            # distribution — otherwise on a pari-passu pref tier where LP gets
            # capital back + pref, catchup would overshoot by the capital
            # amount. LP contributions live in column D as negative values,
            # so total contributions = -SUM(lpc_range).
            tier1_lp_profit_expr = f"MAX(0,{lp_amt_cell}-(-SUM({lpc_range})))"
            sheet.write_formula(
                R, C + 4,
                catchup_formula(tier1_lp_profit_expr, tier2_promote_cell, prev_remaining_cell),
                formats["calc_currency"],
            )
            cu_fill_cell = xl_rowcol_to_cell(R, C + 4, row_abs=True, col_abs=True)
            sheet.write_formula(
                R, C + 5, f"={cu_fill_cell}*{cu_lp_eff_cell}", formats["calc_currency"]
            )
            cu_lp_amt_cell = xl_rowcol_to_cell(R, C + 5, row_abs=True, col_abs=True)
            sheet.write_formula(
                R, C + 6, f"={cu_fill_cell}*(1-{cu_lp_eff_cell})", formats["calc_currency"]
            )
            cu_gp_amt_cell = xl_rowcol_to_cell(R, C + 6, row_abs=True, col_abs=True)
            define_name_cell(workbook, NR_GP_CATCHUP, SHEET_NAME, R, C + 6)
            # Remaining after catchup — Tier 2 reads this as its prev_remaining_cell.
            sheet.write_formula(
                R, remaining_col,
                f"={prev_remaining_cell}-{cu_fill_cell}",
                formats["calc_currency"],
            )
            prev_remaining_cell = xl_rowcol_to_cell(R, remaining_col, row_abs=True, col_abs=True)
            # prev_T_cell intentionally unchanged — catchup has no IRR threshold.
            gp_amount_cells.append(cu_gp_amt_cell)
            lp_amount_cells.append(cu_lp_amt_cell)

    # ─── Residual tier ───────────────────────────────────────────────────
    R += 1
    sheet.write(R, C, "Residual", formats["label"])
    sheet.write(R, C + 1, "", formats["frozen_value"])  # no hurdle
    sheet.write_number(R, C + 2, residual_promote, formats["input_percent"])
    res_promote_cell = xl_rowcol_to_cell(R, C + 2, row_abs=True, col_abs=True)
    define_name_cell(workbook, NR_WF_RESIDUAL_PROMOTE, SHEET_NAME, R, C + 2)

    # LP_Eff for residual
    sheet.write_formula(
        R, C + 3,
        f"=1-({res_promote_cell}+{NR_GP_EQUITY_PCT}*(1-{res_promote_cell}))",
        formats["calc_percent"],
    )
    res_lp_eff_cell = xl_rowcol_to_cell(R, C + 3, row_abs=True, col_abs=True)

    # Fill = remaining after last tier
    sheet.write_formula(R, C + 4, f"=MAX(0,{prev_remaining_cell})", formats["calc_currency"])
    res_fill_cell = xl_rowcol_to_cell(R, C + 4, row_abs=True, col_abs=True)

    # LP $ and GP $
    sheet.write_formula(R, C + 5, f"={res_fill_cell}*{res_lp_eff_cell}", formats["calc_currency"])
    res_lp_amt_cell = xl_rowcol_to_cell(R, C + 5, row_abs=True, col_abs=True)
    sheet.write_formula(R, C + 6, f"={res_fill_cell}*(1-{res_lp_eff_cell})", formats["calc_currency"])
    res_gp_amt_cell = xl_rowcol_to_cell(R, C + 6, row_abs=True, col_abs=True)
    gp_amount_cells.append(res_gp_amt_cell)
    lp_amount_cells.append(res_lp_amt_cell)

    # ─── Summary: GP Total, LP Total, Effective Ratios ───────────────────
    R += 1
    sheet.write(R, C, "", formats["label"])
    R += 1

    gp_sum_formula = "+".join(gp_amount_cells)
    lp_sum_formula = "+".join(lp_amount_cells)

    sheet.write(R, C, "GP Total", formats["label"])
    sheet.write_formula(R, C + 1, f"={gp_sum_formula}", formats["subtotal_currency"])
    gp_total_cell = xl_rowcol_to_cell(R, C + 1, row_abs=True, col_abs=True)
    define_name_cell(workbook, NR_WF_GP_TOTAL_DIST, SHEET_NAME, R, C + 1)

    sheet.write(R, C + 3, "LP Total", formats["label"])
    sheet.write_formula(R, C + 4, f"={lp_sum_formula}", formats["subtotal_currency"])
    lp_total_cell = xl_rowcol_to_cell(R, C + 4, row_abs=True, col_abs=True)
    define_name_cell(workbook, NR_WF_LP_TOTAL_DIST, SHEET_NAME, R, C + 4)

    R += 1
    # Effective GP Ratio = GP_Total / Total_Distributable
    sheet.write(R, C, "Eff GP Ratio", formats["label"])
    sheet.write_formula(
        R, C + 1,
        f"=IFERROR({gp_total_cell}/{td_cell},0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_WF_EFF_GP_RATIO, SHEET_NAME, R, C + 1)

    sheet.write(R, C + 3, "Eff LP Ratio", formats["label"])
    sheet.write_formula(
        R, C + 4,
        f"=IFERROR({lp_total_cell}/{td_cell},0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_WF_EFF_LP_RATIO, SHEET_NAME, R, C + 4)
