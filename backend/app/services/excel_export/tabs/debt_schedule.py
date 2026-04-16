"""Debt Schedule tab — Perm loan sizing + 120-month amortization.

Encoding mirrors `loans.py::calculate_permanent_loan` for sizing and the engine's
monthly perm service logic (orchestrator.py lines 388-399) for amortization.

Sizing formula (matches loans.py lines 63-112):
  IF(Perm_Lender_Quoted > 0,
     Perm_Lender_Quoted,
     MROUND(MIN(LTV_max, DSCR_max, DY_max), 10000))

Where:
  LTV_max  = Projected_Value * Perm_Max_LTV
  DSCR_max = (Stabilized_NOI / Perm_Min_DSCR) / Perm_Annual_PMT_Per_Dollar
  DY_max   = Stabilized_NOI / Perm_Min_DY

Per-month amortization:
  - For months < perm_funding_month:        all zeros
  - For months in IO period:                 interest = balance * rate; principal = 0
  - For months after IO:                     fixed PMT; interest = balance * rate; principal = PMT - interest
  - At sale month:                           balloon payoff of remaining balance

Construction Schedule's Const_Loan_Amount formula is also UPDATED here (in
generator.py wiring) once Stabilized_NOI exists. See note in construction.py.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_ACQUISITION_DATE,
    NR_ANNUAL_DEBT_SERVICE_Y1,
    NR_DSCR_YEAR1_STABILIZED,
    NR_PERM_AMORT_YEARS,
    NR_PERM_ANNUAL_PMT_PER_DOLLAR,
    NR_PERM_DEBT_START_MONTH,
    NR_PERM_INTEREST_RATE,
    NR_PERM_IO_MONTHS,
    NR_PERM_LENDER_QUOTED,
    NR_PERM_LOAN_AMOUNT,
    NR_PERM_MAX_LTV,
    NR_PERM_MIN_DSCR,
    NR_PERM_MIN_DY,
    NR_PERM_MONTHLY_PMT,
    NR_PROJECTED_VALUE,
    NR_SALE_MONTH,
    NR_STABILIZED_NOI,
)
from ..utils import define_name_cell, month_date

SHEET_NAME = "Debt Schedule"
TOTAL_MONTHS = 120

# Column layout — IMPORTANT: column F (index 5) holds Total Debt Service.
# Operating Annual sums Debt Schedule's column F per year — that contract is
# load-bearing. Don't reorder columns without updating operating.py.
COL_MONTH = 0          # A
COL_DATE = 1           # B
COL_BEGIN_BAL = 2      # C
COL_INTEREST = 3       # D
COL_PRINCIPAL = 4      # E
COL_TOTAL_DS = 5       # F  ← read by Operating Annual
COL_END_BAL = 6        # G
COL_BALLOON = 7        # H

HEADERS = [
    "Month",
    "Date",
    "Beg. Balance",
    "Interest",
    "Principal",
    "Total DS",
    "End. Balance",
    "Balloon",
]

# The data rows must align with Operating Monthly's M_FIRST_DATA_ROW so the
# annual rollup sums match by row index.
FIRST_DATA_ROW = 17
SIZING_HEADER_ROW = 3
SIZING_FIRST_ROW = 4
TABLE_HEADER_ROW = 16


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
    sheet.set_column("C:H", 14)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, len(HEADERS) - 1, "Debt Schedule — Permanent Loan",
                      formats["title"])
    sheet.merge_range(1, 0, 1, len(HEADERS) - 1,
                      "Sizing block at top, then 120-row P&I amortization. Edit Stabilized_NOI "
                      "or Perm_Lender_Quoted to resize the loan.",
                      formats["subtitle"])

    # ─── Sizing block ────────────────────────────────────────────────────
    sheet.set_row(SIZING_HEADER_ROW, 20)
    sheet.merge_range(SIZING_HEADER_ROW, 0, SIZING_HEADER_ROW, 4,
                      "Permanent Loan Sizing (matches loans.py::calculate_permanent_loan)",
                      formats["section"])

    r = SIZING_FIRST_ROW

    # Annual PMT per $1 of loan (used in DSCR-driven sizing)
    # =-PMT(Perm_Interest_Rate/12, Perm_Amort_Years*12, 1) * 12
    # Excel PMT returns negative for outflows; negate to get positive annual debt service per $1.
    sheet.write(r, 0, "Annual PMT per $1 of loan", formats["label"])
    sheet.write_formula(
        r, 1,
        f"=-PMT({NR_PERM_INTEREST_RATE}/12,{NR_PERM_AMORT_YEARS}*12,1)*12",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_PERM_ANNUAL_PMT_PER_DOLLAR, SHEET_NAME, r, 1)
    r += 1

    # LTV cap = Projected_Value * Perm_Max_LTV
    sheet.write(r, 0, "LTV Cap", formats["label"])
    sheet.write_formula(
        r, 1, f"={NR_PROJECTED_VALUE}*{NR_PERM_MAX_LTV}",
        formats["calc_currency"],
    )
    ltv_cell = xl_rowcol_to_cell(r, 1)
    r += 1

    # DSCR cap = (Stabilized_NOI / Perm_Min_DSCR) / Annual PMT per $1
    sheet.write(r, 0, "DSCR Cap", formats["label"])
    sheet.write_formula(
        r, 1,
        f"=IF(AND({NR_PERM_MIN_DSCR}>0,{NR_PERM_ANNUAL_PMT_PER_DOLLAR}>0),"
        f"({NR_STABILIZED_NOI}/{NR_PERM_MIN_DSCR})/{NR_PERM_ANNUAL_PMT_PER_DOLLAR},9999999999)",
        formats["calc_currency"],
    )
    dscr_cell = xl_rowcol_to_cell(r, 1)
    r += 1

    # Debt Yield cap = Stabilized_NOI / Perm_Min_DY
    sheet.write(r, 0, "Debt Yield Cap", formats["label"])
    sheet.write_formula(
        r, 1,
        f"=IF({NR_PERM_MIN_DY}>0,{NR_STABILIZED_NOI}/{NR_PERM_MIN_DY},9999999999)",
        formats["calc_currency"],
    )
    dy_cell = xl_rowcol_to_cell(r, 1)
    r += 1

    # Perm Loan Amount = lender_quoted override OR MROUND(MIN(caps), 10000)
    sheet.write(r, 0, "Perm Loan Amount", formats["label"])
    sheet.write_formula(
        r, 1,
        f"=IF({NR_PERM_LENDER_QUOTED}>0,{NR_PERM_LENDER_QUOTED},"
        f"MROUND(MIN({ltv_cell},{dscr_cell},{dy_cell}),10000))",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_PERM_LOAN_AMOUNT, SHEET_NAME, r, 1)
    r += 1

    # Monthly PMT (used in amortization rows)
    sheet.write(r, 0, "Monthly P&I PMT", formats["label"])
    sheet.write_formula(
        r, 1,
        f"=-PMT({NR_PERM_INTEREST_RATE}/12,{NR_PERM_AMORT_YEARS}*12,{NR_PERM_LOAN_AMOUNT})",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_PERM_MONTHLY_PMT, SHEET_NAME, r, 1)
    r += 1

    # Annual Debt Service Year 1 (post-stabilization year 1)
    # = Monthly PMT * 12  (assuming fully amortizing; IO years would be lower)
    # For DSCR Y1, we use this as the denominator
    sheet.write(r, 0, "Annual Debt Service (post-IO Y1)", formats["label"])
    sheet.write_formula(
        r, 1,
        f"={NR_PERM_MONTHLY_PMT}*12",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_ANNUAL_DEBT_SERVICE_Y1, SHEET_NAME, r, 1)
    r += 1

    # DSCR Year 1 = Stabilized_NOI / Annual Debt Service
    sheet.write(r, 0, "DSCR (Year 1 stabilized)", formats["label"])
    sheet.write_formula(
        r, 1,
        f"=IF({NR_ANNUAL_DEBT_SERVICE_Y1}>0,{NR_STABILIZED_NOI}/{NR_ANNUAL_DEBT_SERVICE_Y1},0)",
        formats["calc_number"],
    )
    define_name_cell(workbook, NR_DSCR_YEAR1_STABILIZED, SHEET_NAME, r, 1)

    # ─── Amortization table ──────────────────────────────────────────────
    sheet.set_row(TABLE_HEADER_ROW, 22)
    for col, header in enumerate(HEADERS):
        sheet.write(TABLE_HEADER_ROW, col, header, formats["table_header"])
    sheet.freeze_panes(FIRST_DATA_ROW, 0)

    acq_date = model.dashboard.acquisition_date

    for m in range(1, TOTAL_MONTHS + 1):
        row = FIRST_DATA_ROW + (m - 1)
        m_cell = xl_rowcol_to_cell(row, COL_MONTH)

        # A — Month
        sheet.write_number(row, COL_MONTH, m, formats["calc_number"])

        # B — Date
        if acq_date is not None:
            cell_date = month_date(acq_date, m)
            if cell_date is not None:
                sheet.write_datetime(row, COL_DATE, cell_date, formats["input_date"])

        # C — Beginning Balance
        # M = perm_funding_month: balance = Perm_Loan_Amount (loan funded)
        # M < perm_funding_month: balance = 0 (no loan yet)
        # M > perm_funding_month: balance = previous row's ending balance
        if m == 1:
            sheet.write_formula(
                row, COL_BEGIN_BAL,
                f"=IF({m_cell}={NR_PERM_DEBT_START_MONTH},{NR_PERM_LOAN_AMOUNT},0)",
                formats["calc_currency"],
            )
        else:
            prev_end = xl_rowcol_to_cell(row - 1, COL_END_BAL)
            sheet.write_formula(
                row, COL_BEGIN_BAL,
                f"=IF({m_cell}<{NR_PERM_DEBT_START_MONTH},0,"
                f"IF({m_cell}={NR_PERM_DEBT_START_MONTH},{NR_PERM_LOAN_AMOUNT},{prev_end}))",
                formats["calc_currency"],
            )
        begin_cell = xl_rowcol_to_cell(row, COL_BEGIN_BAL)

        # D — Interest = balance * monthly rate (only when balance > 0)
        sheet.write_formula(
            row, COL_INTEREST,
            f"=IF({begin_cell}>0,{begin_cell}*{NR_PERM_INTEREST_RATE}/12,0)",
            formats["calc_currency"],
        )
        int_cell = xl_rowcol_to_cell(row, COL_INTEREST)

        # E — Principal
        # During IO period (M >= perm_start AND M < perm_start + io_months): principal = 0
        # After IO: principal = Perm_Monthly_PMT - interest
        # Pre-funding: 0
        # At/after sale month: 0 (balloon handled separately)
        sheet.write_formula(
            row, COL_PRINCIPAL,
            f"=IF(OR({begin_cell}=0,{m_cell}>={NR_SALE_MONTH}),0,"
            f"IF({m_cell}<{NR_PERM_DEBT_START_MONTH}+{NR_PERM_IO_MONTHS},0,"
            f"{NR_PERM_MONTHLY_PMT}-{int_cell}))",
            formats["calc_currency"],
        )
        prin_cell = xl_rowcol_to_cell(row, COL_PRINCIPAL)

        # F — Total Debt Service (negative for cash flow display)
        # Engine sets m_perm_service[m_idx] = -interest (IO) or -PMT (amortizing)
        # At sale month, the perm payoff lands separately. Debt service is just interest at sale month.
        sheet.write_formula(
            row, COL_TOTAL_DS,
            f"=-({int_cell}+{prin_cell})",
            formats["calc_currency"],
        )

        # G — Ending Balance = Beginning - Principal
        sheet.write_formula(
            row, COL_END_BAL,
            f"={begin_cell}-{prin_cell}",
            formats["calc_currency"],
        )
        end_cell = xl_rowcol_to_cell(row, COL_END_BAL)

        # H — Balloon Payoff (only at sale month, = ending balance at sale-1, paid off here)
        sheet.write_formula(
            row, COL_BALLOON,
            f"=IF({m_cell}={NR_SALE_MONTH},-{end_cell},0)",
            formats["calc_currency"],
        )
