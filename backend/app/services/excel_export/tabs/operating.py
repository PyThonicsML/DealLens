"""Operating Proforma — two tabs (Monthly + Annual).

This file builds two worksheets:
  - "Operating Monthly" — 120-row monthly EGI / OpEx / NOI table
  - "Operating Annual"  — 10-year rollup + sale proceeds + levered CF

Encoding mirrors the engine:
  - calculate_egi (calculations.py lines 22-40)
  - calculate_opex (calculations.py lines 42-61) — management fee uses RESIDENTIAL EGI only
  - Monthly loop in orchestrator.py lines 217-263 (ramp + growth + opex_ramp)
  - Sale proceeds at orchestrator.py lines 401-431

The Operating Monthly tab also creates the stabilized-baseline named ranges
(Stabilized_NOI, NOI_Year1_Stabilized, Projected_Value, Total_OpEx_Stabilized)
which Debt Schedule and Construction Schedule use for loan sizing.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Dict

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_ACQUISITION_DATE,
    NR_AM_FEE_PCT,
    NR_ANNUAL_DEBT_SERVICE_Y1,
    NR_CAPEX_RESERVE_PER_UNIT_MONTH,
    NR_CLOSING_COSTS_PCT,
    NR_COM_PGI_ANNUAL,
    NR_EGI_STABILIZED,
    NR_EXIT_CAP_RATE,
    NR_EXIT_NOI,
    NR_EXIT_VALUE,
    NR_MGMT_FEE_AMOUNT,
    NR_MGMT_FEE_PCT,
    NR_NOI_YEAR1_STABILIZED,
    NR_OPEX_GROWTH_RATE,
    NR_OTHER_INCOME_ANNUAL,
    NR_PHASE_LEASEUP_END,
    NR_PHASE_LEASEUP_START,
    NR_PHASE_STABILIZATION_START,
    NR_PROJECTED_VALUE,
    NR_RENT_GROWTH_RATE,
    NR_RES_EGI_FOR_MGMT,
    NR_RES_PGI_ANNUAL,
    NR_RESIDENTIAL_OPEX_ANNUAL,
    NR_COMMERCIAL_OPEX_ANNUAL,
    NR_SALE_MONTH,
    NR_SALES_COMMISSION_PCT,
    NR_STABILIZED_NOI,
    NR_TOTAL_OPEX_STABILIZED,
    NR_TOTAL_PGI_STABILIZED,
    NR_TOTAL_RESIDENTIAL_UNITS,
    NR_VACANCY_LOSS_STABILIZED,
    NR_VACANCY_RATE,
)
from ..utils import define_name_cell, month_date

MONTHLY_SHEET = "Operating Monthly"
ANNUAL_SHEET = "Operating Annual"
TOTAL_MONTHS = 120

# Operating Monthly column layout
M_COL_MONTH = 0          # A
M_COL_DATE = 1           # B
M_COL_YEAR = 2           # C
M_COL_INC_RAMP = 3       # D
M_COL_OPEX_RAMP = 4      # E
M_COL_RES_INC = 5        # F (annual rate × growth × ramp)
M_COL_COM_INC = 6        # G
M_COL_OTH_INC = 7        # H
M_COL_PGI = 8            # I (monthly = annual / 12)
M_COL_VAC = 9            # J
M_COL_EGI = 10           # K
M_COL_OPEX = 11          # L (negative)
M_COL_NOI = 12           # M

M_HEADERS = [
    "Month",
    "Date",
    "Year",
    "Inc Ramp",
    "OpEx Ramp",
    "Res Inc",
    "Com Inc",
    "Other Inc",
    "PGI",
    "Vacancy",
    "EGI",
    "OpEx",
    "NOI",
]

# Helper block layout on Operating Monthly
HELPER_HEADER_ROW = 3
HELPER_FIRST_ROW = 4
TABLE_HEADER_ROW = 16
M_FIRST_DATA_ROW = 17


def build_monthly(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(MONTHLY_SHEET)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 7)
    sheet.set_column("B:B", 12)
    sheet.set_column("C:C", 7)
    sheet.set_column("D:E", 9)
    sheet.set_column("F:M", 14)

    # Title
    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, len(M_HEADERS) - 1, "Operating Proforma — Monthly", formats["title"])
    sheet.merge_range(1, 0, 1, len(M_HEADERS) - 1,
                      "120-month grid. Stabilized baseline at top recalculates whenever you edit "
                      "rent, vacancy, or opex assumptions.",
                      formats["subtitle"])

    # ─── Helper block: Stabilized year-0 baseline ────────────────────────
    sheet.set_row(HELPER_HEADER_ROW, 20)
    sheet.merge_range(HELPER_HEADER_ROW, 0, HELPER_HEADER_ROW, 4,
                      "Stabilized Year 0 Baseline (matches engine egi_base + opex_base)",
                      formats["section"])

    def _helper_row(row: int, label: str, formula: str, named_range: str, fmt_key: str = "calc_currency") -> None:
        sheet.write(row, 0, label, formats["label"])
        sheet.write_formula(row, 1, formula, formats[fmt_key])
        define_name_cell(workbook, named_range, MONTHLY_SHEET, row, 1)

    r = HELPER_FIRST_ROW
    _helper_row(r, "Total PGI (Res + Com + Other)",
                f"={NR_RES_PGI_ANNUAL}+{NR_COM_PGI_ANNUAL}+{NR_OTHER_INCOME_ANNUAL}",
                NR_TOTAL_PGI_STABILIZED)
    r += 1
    _helper_row(r, "Vacancy Loss",
                f"={NR_TOTAL_PGI_STABILIZED}*{NR_VACANCY_RATE}",
                NR_VACANCY_LOSS_STABILIZED)
    r += 1
    _helper_row(r, "EGI",
                f"={NR_TOTAL_PGI_STABILIZED}-{NR_VACANCY_LOSS_STABILIZED}",
                NR_EGI_STABILIZED)
    r += 1
    # Residential EGI for management fee — engine line 48-52
    # res_total = res_pgi + other_income; res_egi = res_total * (1 - vacancy)
    _helper_row(r, "Residential EGI (for Mgmt Fee)",
                f"=({NR_RES_PGI_ANNUAL}+{NR_OTHER_INCOME_ANNUAL})*(1-{NR_VACANCY_RATE})",
                NR_RES_EGI_FOR_MGMT)
    r += 1
    _helper_row(r, "Management Fee",
                f"={NR_RES_EGI_FOR_MGMT}*{NR_MGMT_FEE_PCT}",
                NR_MGMT_FEE_AMOUNT)
    r += 1
    _helper_row(r, "Total OpEx (stabilized)",
                f"={NR_RESIDENTIAL_OPEX_ANNUAL}+{NR_COMMERCIAL_OPEX_ANNUAL}+{NR_MGMT_FEE_AMOUNT}",
                NR_TOTAL_OPEX_STABILIZED)
    r += 1
    # Stabilized NOI = EGI - OpEx — engine line 596: base_noi = egi - opex
    sheet.write(r, 0, "Stabilized NOI (= base_noi)", formats["label"])
    sheet.write_formula(r, 1,
                        f"={NR_EGI_STABILIZED}-{NR_TOTAL_OPEX_STABILIZED}",
                        formats["total_currency"])
    define_name_cell(workbook, NR_STABILIZED_NOI, MONTHLY_SHEET, r, 1)
    define_name_cell(workbook, NR_NOI_YEAR1_STABILIZED, MONTHLY_SHEET, r, 1)
    r += 1
    # Projected value = NOI / cap rate — used for both LTV calcs
    _helper_row(r, "Projected Value (NOI / Exit Cap)",
                f"={NR_STABILIZED_NOI}/{NR_EXIT_CAP_RATE}",
                NR_PROJECTED_VALUE)

    # ─── Monthly table ───────────────────────────────────────────────────
    sheet.set_row(TABLE_HEADER_ROW, 22)
    for col, header in enumerate(M_HEADERS):
        sheet.write(TABLE_HEADER_ROW, col, header, formats["table_header"])
    sheet.freeze_panes(M_FIRST_DATA_ROW, 0)

    acq_date = model.dashboard.acquisition_date

    for m in range(1, TOTAL_MONTHS + 1):
        row = M_FIRST_DATA_ROW + (m - 1)
        m_cell = xl_rowcol_to_cell(row, M_COL_MONTH)

        # A — Month #
        sheet.write_number(row, M_COL_MONTH, m, formats["calc_number"])

        # B — Date
        if acq_date is not None:
            cell_date = month_date(acq_date, m)
            if cell_date is not None:
                sheet.write_datetime(row, M_COL_DATE, cell_date, formats["input_date"])

        # C — Year # (1-indexed) = INT((M-1)/12) + 1
        sheet.write_formula(row, M_COL_YEAR,
                            f"=INT(({m_cell}-1)/12)+1",
                            formats["calc_number"])
        year_cell = xl_rowcol_to_cell(row, M_COL_YEAR)

        # D — Income Ramp
        # Engine logic: ramp = 1 if M >= stab_start
        #               ramp = (M - lease_start + 1) / (lease_end - lease_start + 1) if in lease-up
        #               ramp = 0 otherwise
        sheet.write_formula(
            row, M_COL_INC_RAMP,
            f"=IF({m_cell}>={NR_PHASE_STABILIZATION_START},1,"
            f"IF(AND({m_cell}>={NR_PHASE_LEASEUP_START},{m_cell}<={NR_PHASE_LEASEUP_END}),"
            f"({m_cell}-{NR_PHASE_LEASEUP_START}+1)/({NR_PHASE_LEASEUP_END}-{NR_PHASE_LEASEUP_START}+1),0))",
            formats["calc_percent"],
        )
        ramp_cell = xl_rowcol_to_cell(row, M_COL_INC_RAMP)

        # E — OpEx Ramp = 1 if in lease-up or stabilized, else 0
        sheet.write_formula(
            row, M_COL_OPEX_RAMP,
            f"=IF(OR({m_cell}>={NR_PHASE_STABILIZATION_START},"
            f"AND({m_cell}>={NR_PHASE_LEASEUP_START},{m_cell}<={NR_PHASE_LEASEUP_END})),1,0)",
            formats["calc_number"],
        )
        opex_ramp_cell = xl_rowcol_to_cell(row, M_COL_OPEX_RAMP)

        # F — Res Income (annualized base × growth × ramp), monthly = / 12
        # Engine: cur_res = res_pgi * growth * ramp
        # We compute the ANNUAL value here for clarity (matches engine intermediate),
        # then divide by 12 in the PGI column.
        sheet.write_formula(
            row, M_COL_RES_INC,
            f"={NR_RES_PGI_ANNUAL}*POWER(1+{NR_RENT_GROWTH_RATE},{year_cell}-1)*{ramp_cell}",
            formats["calc_currency"],
        )
        res_cell = xl_rowcol_to_cell(row, M_COL_RES_INC)

        # G — Com Income
        sheet.write_formula(
            row, M_COL_COM_INC,
            f"={NR_COM_PGI_ANNUAL}*POWER(1+{NR_RENT_GROWTH_RATE},{year_cell}-1)*{ramp_cell}",
            formats["calc_currency"],
        )
        com_cell = xl_rowcol_to_cell(row, M_COL_COM_INC)

        # H — Other Income (NO ramp — engine line 252: cur_oth = other * growth, gated only by opex_ramp > 0)
        sheet.write_formula(
            row, M_COL_OTH_INC,
            f"=IF({opex_ramp_cell}>0,{NR_OTHER_INCOME_ANNUAL}*POWER(1+{NR_RENT_GROWTH_RATE},{year_cell}-1),0)",
            formats["calc_currency"],
        )
        oth_cell = xl_rowcol_to_cell(row, M_COL_OTH_INC)

        # I — PGI (monthly) = (Res + Com + Other) / 12
        sheet.write_formula(
            row, M_COL_PGI,
            f"=({res_cell}+{com_cell}+{oth_cell})/12",
            formats["calc_currency"],
        )
        pgi_cell = xl_rowcol_to_cell(row, M_COL_PGI)

        # J — Vacancy (monthly, negative for display)
        sheet.write_formula(
            row, M_COL_VAC,
            f"=-{pgi_cell}*{NR_VACANCY_RATE}",
            formats["calc_currency"],
        )
        vac_cell = xl_rowcol_to_cell(row, M_COL_VAC)

        # K — EGI (monthly) = PGI + Vacancy = PGI * (1 - vacancy)
        sheet.write_formula(
            row, M_COL_EGI,
            f"={pgi_cell}+{vac_cell}",
            formats["calc_currency"],
        )
        egi_cell = xl_rowcol_to_cell(row, M_COL_EGI)

        # L — OpEx (monthly, negative) = -(Total_OpEx_Stabilized * growth * opex_ramp) / 12
        sheet.write_formula(
            row, M_COL_OPEX,
            f"=-{NR_TOTAL_OPEX_STABILIZED}*POWER(1+{NR_OPEX_GROWTH_RATE},{year_cell}-1)*{opex_ramp_cell}/12",
            formats["calc_currency"],
        )
        opex_cell = xl_rowcol_to_cell(row, M_COL_OPEX)

        # M — NOI (monthly) = EGI + OpEx (opex already negative)
        sheet.write_formula(
            row, M_COL_NOI,
            f"={egi_cell}+{opex_cell}",
            formats["calc_currency"],
        )


# ─── Operating Annual ────────────────────────────────────────────────────────

A_COL_YEAR = 0
A_COL_PGI = 1
A_COL_VAC = 2
A_COL_EGI = 3
A_COL_OPEX = 4
A_COL_NOI = 5
A_COL_DEBT_SERVICE = 6
A_COL_NOI_AFTER_DS = 7
A_COL_SALE = 8
A_COL_LEVERED = 9

A_HEADERS = [
    "Year",
    "PGI",
    "Vacancy",
    "EGI",
    "OpEx",
    "NOI",
    "Debt Service",
    "NOI − DS",
    "Sale Proceeds",
    "Levered CF",
]

A_FIRST_DATA_ROW = 4
ANNUAL_YEARS = 10


def build_annual(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(ANNUAL_SHEET)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 8)
    sheet.set_column("B:J", 16)

    # Title
    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, len(A_HEADERS) - 1, "Operating Proforma — Annual", formats["title"])
    sheet.merge_range(1, 0, 1, len(A_HEADERS) - 1,
                      "10-year rollup. Sale proceeds land in the year of sale (per Sale_Month).",
                      formats["subtitle"])

    # Table header
    sheet.set_row(A_FIRST_DATA_ROW - 1, 22)
    for col, header in enumerate(A_HEADERS):
        sheet.write(A_FIRST_DATA_ROW - 1, col, header, formats["table_header"])

    # Pre-compute exit NOI + exit value — engine lines 408, 425
    # Sale year_idx = (sale_month - 1) // 12
    # exit_noi = EGI_stab * (1+rent_g)^year_idx − OpEx_stab * (1+opex_g)^year_idx
    # Engine line 408 uses BASE EGI (no vacancy) — wait, let me re-check
    # Actually engine line 408: egi_base["egi"] which IS post-vacancy (calculations.py line 31)
    #  current_yr_noi = egi_base["egi"] * (1 + rent_g)^year_idx - opex_base["total_opex"] * (1 + opex_g)^year_idx
    # So Exit_NOI = EGI_Stabilized * growth - Total_OpEx_Stabilized * opex_growth
    sheet.set_row(2, 20)
    sheet.merge_range(2, 0, 2, 1, "Exit Value Helper", formats["section"])

    # Exit NOI
    exit_noi_row = 2
    sheet.write(exit_noi_row, 3, "Exit NOI", formats["label"])
    sheet.write_formula(
        exit_noi_row, 4,
        f"={NR_EGI_STABILIZED}*POWER(1+{NR_RENT_GROWTH_RATE},INT(({NR_SALE_MONTH}-1)/12))"
        f"-{NR_TOTAL_OPEX_STABILIZED}*POWER(1+{NR_OPEX_GROWTH_RATE},INT(({NR_SALE_MONTH}-1)/12))",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_EXIT_NOI, ANNUAL_SHEET, exit_noi_row, 4)

    sheet.write(exit_noi_row, 6, "Exit Value (NOI/Cap)", formats["label"])
    sheet.write_formula(
        exit_noi_row, 7,
        f"={NR_EXIT_NOI}/{NR_EXIT_CAP_RATE}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_EXIT_VALUE, ANNUAL_SHEET, exit_noi_row, 7)

    # ─── Annual rollup rows ──────────────────────────────────────────────
    # Each year reads from Operating Monthly's data range via direct sums
    for y in range(1, ANNUAL_YEARS + 1):
        row = A_FIRST_DATA_ROW + (y - 1)
        # Monthly rows for this year: Y1 = M1..M12 → rows M_FIRST_DATA_ROW+0..+11
        first_m_row = M_FIRST_DATA_ROW + (y - 1) * 12
        last_m_row = M_FIRST_DATA_ROW + y * 12 - 1

        def m_range(col_idx: int) -> str:
            return (
                f"'{MONTHLY_SHEET}'!"
                f"{xl_rowcol_to_cell(first_m_row, col_idx)}:"
                f"{xl_rowcol_to_cell(last_m_row, col_idx)}"
            )

        sheet.write_number(row, A_COL_YEAR, y, formats["calc_number"])
        sheet.write_formula(row, A_COL_PGI, f"=SUM({m_range(M_COL_PGI)})", formats["calc_currency"])
        sheet.write_formula(row, A_COL_VAC, f"=SUM({m_range(M_COL_VAC)})", formats["calc_currency"])
        sheet.write_formula(row, A_COL_EGI, f"=SUM({m_range(M_COL_EGI)})", formats["calc_currency"])
        sheet.write_formula(row, A_COL_OPEX, f"=SUM({m_range(M_COL_OPEX)})", formats["calc_currency"])
        sheet.write_formula(row, A_COL_NOI, f"=SUM({m_range(M_COL_NOI)})", formats["calc_currency"])

        # Debt Service column references Debt Schedule (Debt Schedule lives on its own tab,
        # uses a parallel monthly table). We sum the same row range over there.
        # The Debt Schedule's monthly debt service is in column F (we defined it that way).
        # For Phase 1 we use the named range Annual_Debt_Service_Y1 only at Year 3+ (post-stab).
        # Years 1-2 typically have no debt service (construction period).
        # Cleaner: sum Debt Schedule's monthly debt service column per year.
        ds_first = M_FIRST_DATA_ROW + (y - 1) * 12  # we'll align the Debt Schedule layout
        ds_last = M_FIRST_DATA_ROW + y * 12 - 1
        sheet.write_formula(
            row, A_COL_DEBT_SERVICE,
            f"=SUM('Debt Schedule'!"
            f"{xl_rowcol_to_cell(ds_first, 5)}:"  # col 5 = F = Total Debt Service on Debt Schedule
            f"{xl_rowcol_to_cell(ds_last, 5)})",
            formats["calc_currency"],
        )
        ds_cell = xl_rowcol_to_cell(row, A_COL_DEBT_SERVICE)
        noi_cell = xl_rowcol_to_cell(row, A_COL_NOI)

        # NOI − DS
        sheet.write_formula(row, A_COL_NOI_AFTER_DS,
                            f"={noi_cell}+{ds_cell}", formats["calc_currency"])

        # Sale Proceeds — only in the year of sale
        # sale_year = INT((Sale_Month-1)/12) + 1
        # We hardcode whether THIS year is the sale year via Python (not formula)
        # to keep the cell formula simple. For Phase 1 we assume sale at end of year 10.
        sheet.write_formula(
            row, A_COL_SALE,
            f"=IF(INT(({NR_SALE_MONTH}-1)/12)+1={y},"
            f"{NR_EXIT_VALUE}*(1-{NR_SALES_COMMISSION_PCT}-{NR_CLOSING_COSTS_PCT}),0)",
            formats["calc_currency"],
        )
        sale_cell = xl_rowcol_to_cell(row, A_COL_SALE)

        # Levered CF (annual) = NOI - DS + Sale (this is approximate; doesn't include dev costs)
        # The full levered CF lives on the Returns tab in Step 6
        sheet.write_formula(
            row, A_COL_LEVERED,
            f"={noi_cell}+{ds_cell}+{sale_cell}",
            formats["calc_currency"],
        )

    # ─── Totals row ──────────────────────────────────────────────────────
    total_row = A_FIRST_DATA_ROW + ANNUAL_YEARS + 1
    sheet.write(total_row, A_COL_YEAR, "Total", formats["label"])
    for col in (A_COL_PGI, A_COL_VAC, A_COL_EGI, A_COL_OPEX, A_COL_NOI,
                A_COL_DEBT_SERVICE, A_COL_NOI_AFTER_DS, A_COL_SALE, A_COL_LEVERED):
        first = xl_rowcol_to_cell(A_FIRST_DATA_ROW, col)
        last = xl_rowcol_to_cell(A_FIRST_DATA_ROW + ANNUAL_YEARS - 1, col)
        sheet.write_formula(total_row, col, f"=SUM({first}:{last})", formats["subtotal_currency"])
