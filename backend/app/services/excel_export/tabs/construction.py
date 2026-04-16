"""Construction Schedule tab — month-by-month dev cost & loan draw schedule.

Mirrors the engine's logic in `orchestrator.py` lines 270–343 exactly.

Key encoding decisions (all match the engine, comments cite line numbers):

1. CONSTRUCTION INTEREST IS NOT CAPITALIZED. Loan balance grows only from draws.
   Interest is paid out-of-pocket from equity. Engine line 346 explicitly states
   this. Excel mirrors: ending_balance = beginning + draw  (no + interest).

2. Interest is computed on the ENDING balance after the draw lands. Engine line
   341–342: `const_loan_balance += loan_draw; interest_due = const_loan_balance
   * (const_rate / 12.0)`.

3. Soft cost spreading has TWO special-case months:
     M = acq:     +Land + Fin*upfront_ratio + Soft*0.05
     M = acq+1:   +Soft*0.05
   Then for all construction months, +Soft*0.90 * weight + Fin*(1-upfront)*weight.
   Engine lines 272–306.

4. `total_fin_costs` for soft cost spreading is DIFFERENT from `Financing_Total`
   on the Budget tab — it unconditionally includes mezz_interest_reserve. Engine
   line 264–270. We compute this as `Total_Fin_Costs_Sched` here.

5. Hard cost weight per month: raw_weights[c_idx] / sum(raw_weights). Engine
   line 294–298. We write the raw weights into a hidden helper column and
   normalize via SUM().

6. Loan draw cap: target_draw = hard_cost * Draw_Ratio_HardToTotal. At final
   construction month, drain remaining capacity instead. Engine lines 327–335.

7. Const_Loan_Amount for Phase 1: uses Const_Lender_Quoted unconditionally.
   Both reference deals (Maple Avenue, Riverside Crossing) provide a quoted amount.
   Constraint-based sizing (LTC/LTV/DSCR/DY MIN) is deferred until the Operating
   tab exists to provide Stabilized_NOI.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_ACQUISITION_DATE,
    NR_BUDGET_GUARANTOR_FEE,
    NR_BUDGET_INTEREST_RESERVE,
    NR_BUDGET_LENDER_LEGAL,
    NR_BUDGET_LOAN_ORIGINATION,
    NR_BUDGET_MEZZ_INTEREST_RESERVE,
    NR_BUDGET_FINANCING_UPFRONT_RATIO,
    NR_CONST_INTEREST_RATE,
    NR_CONST_LENDER_QUOTED,
    NR_CONST_LOAN_AMOUNT,
    NR_CONST_MAX_LTC,
    NR_CONST_MAX_LTV,
    NR_CONST_MIN_DSCR,
    NR_CONST_MIN_DY,
    NR_DRAW_RATIO_HARD_TO_TOTAL,
    NR_HARD_TOTAL,
    NR_LAND_TOTAL,
    NR_PERM_DEBT_START_MONTH,
    NR_PHASE_ACQUISITION_START,
    NR_PHASE_CONSTRUCTION_END,
    NR_PHASE_CONSTRUCTION_START,
    NR_PROJECTED_VALUE,
    NR_SOFT_TOTAL,
    NR_STABILIZED_NOI,
    NR_TOTAL_BUDGET,
    NR_TOTAL_CONST_DRAWS,
    NR_TOTAL_CONST_INTEREST_PAID,
    NR_TOTAL_FIN_COSTS_SCHED,
)
from ..utils import define_name_cell, month_date, safe_number

SHEET_NAME = "Construction Schedule"
TOTAL_MONTHS = 120

# Column layout (0-indexed)
COL_MONTH = 0          # A — Month #
COL_DATE = 1           # B — Date
COL_PHASE = 2          # C — Construction phase flag (1/0)
COL_RAW_WEIGHT = 3     # D — Raw S-curve weight (hidden)
COL_NORM_WEIGHT = 4    # E — Normalized weight
COL_HARD_DRAW = 5      # F — Hard cost draw $
COL_SOFT_DRAW = 6      # G — Soft cost draw $
COL_TOTAL_DEV = 7      # H — Total dev cost (F + G)
COL_BEGIN_BAL = 8      # I — Beginning loan balance
COL_LOAN_AVAIL = 9     # J — Loan available
COL_TARGET = 10        # K — Target loan draw
COL_LOAN_DRAW = 11     # L — Actual loan draw
COL_END_BAL = 12       # M — Ending loan balance
COL_INTEREST = 13      # N — Interest accrued (paid from equity)

HEADERS = [
    "Month",
    "Date",
    "In Const",
    "Raw Weight",
    "Norm Weight",
    "Hard Draw",
    "Soft Draw",
    "Total Dev Cost",
    "Beg. Balance",
    "Loan Avail.",
    "Target Draw",
    "Loan Draw",
    "End. Balance",
    "Interest",
]

# Row layout
HEADER_ROW = 0
SUBTITLE_ROW = 1
HELPER_LABEL_ROW = 3
HELPER_VALUE_ROW = 4
TABLE_HEADER_ROW = 7
FIRST_DATA_ROW = 8


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)

    # Column widths
    sheet.set_column("A:A", 7)
    sheet.set_column("B:B", 12)
    sheet.set_column("C:C", 9)
    sheet.set_column("D:D", 11, None, {"hidden": False})  # leave visible for transparency
    sheet.set_column("E:E", 11)
    sheet.set_column("F:N", 14)

    # ─── Header ──────────────────────────────────────────────────────────
    sheet.set_row(HEADER_ROW, 28)
    sheet.merge_range(HEADER_ROW, 0, HEADER_ROW, len(HEADERS) - 1,
                      "Construction Schedule", formats["title"])
    sheet.merge_range(SUBTITLE_ROW, 0, SUBTITLE_ROW, len(HEADERS) - 1,
                      "Month-by-month draws, balance, and interest. Edit hard cost weights below to reshape the S-curve.",
                      formats["subtitle"])

    # ─── Helper named ranges block ───────────────────────────────────────
    # Const_Loan_Amount, Total_Fin_Costs_Sched, Draw_Ratio_HardToTotal
    sheet.write(HELPER_LABEL_ROW, 0, "Const Loan Sized", formats["label"])
    # Constraint-based sizing per loans.py::calculate_construction_loan.
    # IF(lender_quoted > 0, lender_quoted, FLOOR(MIN(LTV, LTC, DSCR-derived, DY-derived), 10000))
    #
    # LTC = Total_Budget * Const_Max_LTC
    # LTV = Projected_Value * Const_Max_LTV          (NOT total_budget for LTV)
    # DSCR-derived (IO during construction): (NOI / DSCR) / interest_rate
    # DY-derived: NOI / debt_yield
    # Round DOWN to nearest 10,000 (FLOOR), engine line 59
    #
    # Constraints with 0 inputs are skipped via IF guards (return huge sentinel
    # so MIN ignores them — engine line 52 filters via `if v > 0`).
    sheet.write_formula(
        HELPER_VALUE_ROW, 0,
        f"=IF({NR_CONST_LENDER_QUOTED}>0,{NR_CONST_LENDER_QUOTED},"
        f"FLOOR(MIN("
        f"IF({NR_CONST_MAX_LTV}>0,{NR_PROJECTED_VALUE}*{NR_CONST_MAX_LTV},9999999999),"
        f"IF({NR_CONST_MAX_LTC}>0,{NR_TOTAL_BUDGET}*{NR_CONST_MAX_LTC},9999999999),"
        f"IF(AND({NR_CONST_MIN_DSCR}>0,{NR_CONST_INTEREST_RATE}>0),"
        f"({NR_STABILIZED_NOI}/{NR_CONST_MIN_DSCR})/{NR_CONST_INTEREST_RATE},9999999999),"
        f"IF({NR_CONST_MIN_DY}>0,{NR_STABILIZED_NOI}/{NR_CONST_MIN_DY},9999999999)"
        f"),10000))",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_CONST_LOAN_AMOUNT, SHEET_NAME,
                     HELPER_VALUE_ROW, 0)

    sheet.write(HELPER_LABEL_ROW, 2, "Total Fin Costs (sched basis)", formats["label"])
    sheet.write_formula(
        HELPER_VALUE_ROW, 2,
        # Engine line 264–270: unconditional sum, includes mezz reserve
        f"={NR_BUDGET_LOAN_ORIGINATION}+{NR_BUDGET_LENDER_LEGAL}"
        f"+{NR_BUDGET_GUARANTOR_FEE}+{NR_BUDGET_INTEREST_RESERVE}"
        f"+{NR_BUDGET_MEZZ_INTEREST_RESERVE}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_TOTAL_FIN_COSTS_SCHED, SHEET_NAME,
                     HELPER_VALUE_ROW, 2)

    sheet.write(HELPER_LABEL_ROW, 4, "Draw Ratio (Hard / (Hard+Soft))", formats["label"])
    sheet.write_formula(
        HELPER_VALUE_ROW, 4,
        f"=IF(({NR_HARD_TOTAL}+{NR_SOFT_TOTAL})>0,{NR_HARD_TOTAL}/({NR_HARD_TOTAL}+{NR_SOFT_TOTAL}),0)",
        formats["calc_percent"],
    )
    define_name_cell(workbook, NR_DRAW_RATIO_HARD_TO_TOTAL, SHEET_NAME,
                     HELPER_VALUE_ROW, 4)

    # ─── Table header ────────────────────────────────────────────────────
    sheet.set_row(TABLE_HEADER_ROW, 22)
    for col, header in enumerate(HEADERS):
        sheet.write(TABLE_HEADER_ROW, col, header, formats["table_header"])
    sheet.freeze_panes(FIRST_DATA_ROW, 0)

    # ─── Pre-compute per-month raw weights array ─────────────────────────
    # Engine line 294: raw_weights = db.budget.hard_cost_draws (a List[float]).
    # The engine indexes by c_idx = m - const_m_start. We write the raw weight
    # into the row that corresponds to that month, leaving 0 elsewhere.
    raw_weights = list(model.dashboard.budget.hard_cost_draws or [])
    # Phase 1 always assumes s_curve construction draws (engine default).
    # straight_line / custom modes deferred.

    # Phase month bounds (used as Python defaults — formulas use named ranges
    # so the cell can recalculate when an analyst edits the Phase rows).
    phase_dict = {p.phase_name.lower(): p for p in model.dashboard.phases}
    const_phase = phase_dict.get("construction")
    const_m_start = int(const_phase.start_month) if const_phase else 3
    const_m_end = int(const_phase.end_month) if const_phase else 20

    acq_phase = phase_dict.get("acquisition")
    acq_m = int(acq_phase.start_month) if acq_phase else 1

    # Compute the date for each month based on acquisition_date + (m-1) months.
    # acq date may be a datetime; we use 30-day month approximation for display.
    acq_date = model.dashboard.acquisition_date

    # ─── Data rows ───────────────────────────────────────────────────────
    for m in range(1, TOTAL_MONTHS + 1):
        row = FIRST_DATA_ROW + (m - 1)
        c_idx = m - const_m_start  # construction-relative index

        # A — Month #
        sheet.write_number(row, COL_MONTH, m, formats["calc_number"])

        # B — Date (real calendar months — matches engine get_next_month)
        if acq_date is not None:
            cell_date = month_date(acq_date, m)
            if cell_date is not None:
                sheet.write_datetime(row, COL_DATE, cell_date, formats["input_date"])

        # C — In construction phase? (1 if yes)
        sheet.write_formula(
            row, COL_PHASE,
            f"=IF(AND({xl_rowcol_to_cell(row, COL_MONTH)}>={NR_PHASE_CONSTRUCTION_START},"
            f"{xl_rowcol_to_cell(row, COL_MONTH)}<={NR_PHASE_CONSTRUCTION_END}),1,0)",
            formats["calc_number"],
        )

        # D — Raw S-curve weight (hardcoded by month index)
        if 0 <= c_idx < len(raw_weights):
            raw_w = float(raw_weights[c_idx])
        else:
            raw_w = 0.0
        sheet.write_number(row, COL_RAW_WEIGHT, raw_w, formats["calc_number"])

    # Now compute the SUM range for raw weights (used in normalized weight)
    raw_range = (
        f"{xl_rowcol_to_cell(FIRST_DATA_ROW, COL_RAW_WEIGHT, row_abs=True, col_abs=True)}:"
        f"{xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_RAW_WEIGHT, row_abs=True, col_abs=True)}"
    )

    # ─── Second pass: write the formula columns now that raw_range is known ─
    for m in range(1, TOTAL_MONTHS + 1):
        row = FIRST_DATA_ROW + (m - 1)
        raw_cell = xl_rowcol_to_cell(row, COL_RAW_WEIGHT)
        phase_cell = xl_rowcol_to_cell(row, COL_PHASE)
        month_cell = xl_rowcol_to_cell(row, COL_MONTH)

        # E — Normalized weight = raw / SUM(raw_range), only during construction
        sheet.write_formula(
            row, COL_NORM_WEIGHT,
            f"=IF(SUM({raw_range})>0,{raw_cell}/SUM({raw_range}),0)",
            formats["calc_percent"],
        )
        norm_cell = xl_rowcol_to_cell(row, COL_NORM_WEIGHT)

        # F — Hard cost draw $ = Hard_Total * normalized_weight
        # Engine line 304: hc_draw = hard_costs * weight
        sheet.write_formula(
            row, COL_HARD_DRAW,
            f"={phase_cell}*{NR_HARD_TOTAL}*{norm_cell}",
            formats["calc_currency"],
        )
        hard_draw_cell = xl_rowcol_to_cell(row, COL_HARD_DRAW)

        # G — Soft cost draw $
        # Engine logic combined into one formula:
        #   soft = (M==acq)*[Land + Fin*upfront + Soft*0.05]
        #        + (M==acq+1)*[Soft*0.05]
        #        + (M in const)*[Soft*0.90*weight + Fin*(1-upfront)*weight]
        soft_formula = (
            f"=IF({month_cell}={NR_PHASE_ACQUISITION_START},"
            f"{NR_LAND_TOTAL}+{NR_TOTAL_FIN_COSTS_SCHED}*{NR_BUDGET_FINANCING_UPFRONT_RATIO}+{NR_SOFT_TOTAL}*0.05,0)"
            f"+IF({month_cell}={NR_PHASE_ACQUISITION_START}+1,{NR_SOFT_TOTAL}*0.05,0)"
            f"+{phase_cell}*({NR_SOFT_TOTAL}*0.9*{norm_cell}+{NR_TOTAL_FIN_COSTS_SCHED}*(1-{NR_BUDGET_FINANCING_UPFRONT_RATIO})*{norm_cell})"
        )
        sheet.write_formula(row, COL_SOFT_DRAW, soft_formula, formats["calc_currency"])
        soft_draw_cell = xl_rowcol_to_cell(row, COL_SOFT_DRAW)

        # H — Total dev cost
        sheet.write_formula(
            row, COL_TOTAL_DEV,
            f"={hard_draw_cell}+{soft_draw_cell}",
            formats["calc_currency"],
        )

        # I — Beginning balance = previous row's ending balance (0 at first row)
        if m == 1:
            sheet.write_number(row, COL_BEGIN_BAL, 0, formats["calc_currency"])
        else:
            prev_end = xl_rowcol_to_cell(row - 1, COL_END_BAL)
            sheet.write_formula(
                row, COL_BEGIN_BAL,
                f"={prev_end}",
                formats["calc_currency"],
            )
        begin_cell = xl_rowcol_to_cell(row, COL_BEGIN_BAL)

        # J — Loan available = Const_Loan_Amount - begin_balance - Interest_Reserve
        # Engine line 324
        sheet.write_formula(
            row, COL_LOAN_AVAIL,
            f"={NR_CONST_LOAN_AMOUNT}-{begin_cell}-{NR_BUDGET_INTEREST_RESERVE}",
            formats["calc_currency"],
        )
        avail_cell = xl_rowcol_to_cell(row, COL_LOAN_AVAIL)

        # K — Target draw = hard_draw * Draw_Ratio_HardToTotal
        # Engine line 334
        sheet.write_formula(
            row, COL_TARGET,
            f"={hard_draw_cell}*{NR_DRAW_RATIO_HARD_TO_TOTAL}",
            formats["calc_currency"],
        )
        target_cell = xl_rowcol_to_cell(row, COL_TARGET)

        # L — Loan draw — gated by phase, with end-of-construction drain rule
        # Engine lines 330–335
        sheet.write_formula(
            row, COL_LOAN_DRAW,
            f"=IF({phase_cell}=0,0,"
            f"IF({month_cell}={NR_PHASE_CONSTRUCTION_END},MAX(0,{avail_cell}),"
            f"MIN({target_cell},MAX(0,{avail_cell}))))",
            formats["calc_currency"],
        )
        draw_cell = xl_rowcol_to_cell(row, COL_LOAN_DRAW)

        # M — Ending balance = beginning + draw  (interest NOT capitalized)
        # Engine line 338 (and explicit comment on line 346)
        sheet.write_formula(
            row, COL_END_BAL,
            f"={begin_cell}+{draw_cell}",
            formats["calc_currency"],
        )
        end_cell = xl_rowcol_to_cell(row, COL_END_BAL)

        # N — Interest accrued = ending_balance * rate / 12 (only during construction)
        # Engine lines 341–342: interest only accrues while m < perm_funding_month.
        # After perm funding, the const loan is paid off (engine line 372:
        # const_loan_balance = 0.0) so no more interest. Without the M<funding
        # gate, my End Balance stays at full loan amount forever and accrues
        # phantom interest (Hadddonfield: $15,800/month × 96 months = $1.5M drift).
        sheet.write_formula(
            row, COL_INTEREST,
            f"=IF(AND({month_cell}<{NR_PERM_DEBT_START_MONTH},{end_cell}>0),"
            f"{end_cell}*{NR_CONST_INTEREST_RATE}/12,0)",
            formats["calc_currency"],
        )

    # ─── Footer totals ───────────────────────────────────────────────────
    footer_row = FIRST_DATA_ROW + TOTAL_MONTHS + 1
    draws_range = (
        f"{xl_rowcol_to_cell(FIRST_DATA_ROW, COL_LOAN_DRAW)}:"
        f"{xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_LOAN_DRAW)}"
    )
    interest_range = (
        f"{xl_rowcol_to_cell(FIRST_DATA_ROW, COL_INTEREST)}:"
        f"{xl_rowcol_to_cell(FIRST_DATA_ROW + TOTAL_MONTHS - 1, COL_INTEREST)}"
    )

    sheet.write(footer_row, COL_MONTH, "Totals", formats["label"])

    sheet.write(footer_row, COL_LOAN_DRAW - 1, "Total Draws →", formats["label"])
    sheet.write_formula(
        footer_row, COL_LOAN_DRAW,
        f"=SUM({draws_range})",
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_TOTAL_CONST_DRAWS, SHEET_NAME,
                     footer_row, COL_LOAN_DRAW)

    sheet.write(footer_row, COL_INTEREST - 1, "Total Interest →", formats["label"])
    sheet.write_formula(
        footer_row, COL_INTEREST,
        f"=SUM({interest_range})",
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_TOTAL_CONST_INTEREST_PAID, SHEET_NAME,
                     footer_row, COL_INTEREST)
