"""Rent Roll tab — unit mix detail.

One row per UnitTypeInput. Per-unit cells are editable inputs (no individual
named ranges — variable count makes naming impractical). Footer aggregates ARE
named ranges so downstream Operating tab can reference Stabilized_PGI_Annual.

Edit a per-unit rent cell → SUM updates → Stabilized_PGI_Annual updates →
downstream NOI / IRR all recalc.
"""
from __future__ import annotations

from typing import Dict, List

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from app.models.proforma import ProformaModel, UnitTypeInput

from ..named_ranges import (
    NR_COM_PGI_ANNUAL,
    NR_RES_PGI_ANNUAL,
    NR_STABILIZED_PGI_ANNUAL,
    NR_TOTAL_MONTHLY_RENT,
    NR_TOTAL_RENTABLE_SF,
    NR_TOTAL_RESIDENTIAL_UNITS,
)
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Rent Roll"

# Column layout (0-indexed)
COL_TYPE = 0
COL_UNITS = 1
COL_SF_PER_UNIT = 2
COL_TOTAL_SF = 3  # formula
COL_RENT_PER_MONTH = 4
COL_TOTAL_MONTHLY_RENT = 5  # formula
COL_ANNUAL_RENT_PER_UNIT = 6  # formula
COL_RENT_GROWTH = 7
COL_RES_ANNUAL = 8  # helper formula: =IF(commercial,0,units*rent*12)
COL_COM_ANNUAL = 9  # helper formula: =IF(commercial,units*rent*12,0)

HEADERS = [
    "Unit Type",
    "# Units",
    "SF / Unit",
    "Total SF",
    "Rent / Month",
    "Total Monthly Rent",
    "Annual Rent / Unit",
    "Rent Growth",
    "Annual Res Rent",
    "Annual Com Rent",
]


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 22)
    sheet.set_column("B:B", 10)
    sheet.set_column("C:C", 12)
    sheet.set_column("D:D", 14)
    sheet.set_column("E:E", 14)
    sheet.set_column("F:F", 18)
    sheet.set_column("G:G", 18)
    sheet.set_column("H:H", 14)
    sheet.set_column("I:I", 16)
    sheet.set_column("J:J", 16)

    units: List[UnitTypeInput] = (
        model.rent_roll.units if model.rent_roll and model.rent_roll.units else []
    )

    # ─── Header ──────────────────────────────────────────────────────────
    row = 0
    sheet.set_row(row, 28)
    sheet.merge_range(row, 0, row, len(HEADERS) - 1, "Rent Roll", formats["title"])
    row += 1
    sheet.merge_range(
        row, 0, row, len(HEADERS) - 1,
        "One row per unit type. Edit any cell to update Stabilized PGI downstream.",
        formats["subtitle"],
    )
    row += 2

    # ─── Column headers ──────────────────────────────────────────────────
    sheet.set_row(row, 22)
    for col, header in enumerate(HEADERS):
        sheet.write(row, col, header, formats["table_header"])
    row += 1

    # ─── Data rows ───────────────────────────────────────────────────────
    first_data_row = row
    for unit in units:
        sheet.write(row, COL_TYPE, unit.type_name, formats["label"])
        sheet.write(row, COL_UNITS, int(unit.units), formats["input_number"])
        sheet.write(row, COL_SF_PER_UNIT, safe_number(unit.sf_per_unit), formats["input_number"])

        # Total SF (formula): =B*C
        units_cell = xl_rowcol_to_cell(row, COL_UNITS)
        sf_cell = xl_rowcol_to_cell(row, COL_SF_PER_UNIT)
        sheet.write_formula(
            row, COL_TOTAL_SF,
            f"={units_cell}*{sf_cell}",
            formats["calc_number"],
        )

        sheet.write(row, COL_RENT_PER_MONTH, safe_number(unit.rent_per_month), formats["input_currency"])

        # Total Monthly Rent (formula): =B*E
        rent_cell = xl_rowcol_to_cell(row, COL_RENT_PER_MONTH)
        sheet.write_formula(
            row, COL_TOTAL_MONTHLY_RENT,
            f"={units_cell}*{rent_cell}",
            formats["calc_currency"],
        )

        # Annual Rent per Unit (formula): =E*12
        sheet.write_formula(
            row, COL_ANNUAL_RENT_PER_UNIT,
            f"={rent_cell}*12",
            formats["calc_currency"],
        )

        sheet.write(row, COL_RENT_GROWTH, safe_number(unit.rent_growth_rate), formats["input_percent"])

        # Helper columns: residential / commercial classification by type name match
        # SEARCH returns position if found, #VALUE if not. ISNUMBER converts to TRUE/FALSE.
        # Matches engine line 15: 'commercial' in unit.type_name.lower()
        type_cell = xl_rowcol_to_cell(row, COL_TYPE)
        annual_unit_rent = f"{units_cell}*{rent_cell}*12"
        sheet.write_formula(
            row, COL_RES_ANNUAL,
            f'=IF(ISNUMBER(SEARCH("commercial",{type_cell})),0,{annual_unit_rent})',
            formats["calc_currency"],
        )
        sheet.write_formula(
            row, COL_COM_ANNUAL,
            f'=IF(ISNUMBER(SEARCH("commercial",{type_cell})),{annual_unit_rent},0)',
            formats["calc_currency"],
        )
        row += 1

    last_data_row = row - 1
    # Defensive: even with zero units, skip footer to a safe range
    if last_data_row < first_data_row:
        last_data_row = first_data_row
        # Write a placeholder row of zeros so SUM ranges resolve cleanly
        for col in (COL_UNITS, COL_SF_PER_UNIT, COL_TOTAL_SF, COL_RENT_PER_MONTH,
                    COL_TOTAL_MONTHLY_RENT, COL_RES_ANNUAL, COL_COM_ANNUAL):
            sheet.write_number(first_data_row, col, 0, formats["calc_number"])
        row += 1

    # ─── Footer (totals) ─────────────────────────────────────────────────
    row += 1  # blank row before totals
    units_range = f"{xl_rowcol_to_cell(first_data_row, COL_UNITS)}:{xl_rowcol_to_cell(last_data_row, COL_UNITS)}"
    sf_range = f"{xl_rowcol_to_cell(first_data_row, COL_TOTAL_SF)}:{xl_rowcol_to_cell(last_data_row, COL_TOTAL_SF)}"
    monthly_range = f"{xl_rowcol_to_cell(first_data_row, COL_TOTAL_MONTHLY_RENT)}:{xl_rowcol_to_cell(last_data_row, COL_TOTAL_MONTHLY_RENT)}"

    # Total Units
    sheet.write(row, COL_TYPE, "Total Units", formats["label"])
    sheet.write_formula(row, COL_UNITS, f"=SUM({units_range})", formats["subtotal_number"])
    define_name_cell(workbook, NR_TOTAL_RESIDENTIAL_UNITS, SHEET_NAME, row, COL_UNITS)
    row += 1

    # Total Rentable SF
    sheet.write(row, COL_TYPE, "Total Rentable SF", formats["label"])
    sheet.write_formula(row, COL_TOTAL_SF, f"=SUM({sf_range})", formats["subtotal_number"])
    define_name_cell(workbook, NR_TOTAL_RENTABLE_SF, SHEET_NAME, row, COL_TOTAL_SF)
    row += 1

    # Total Monthly Rent
    sheet.write(row, COL_TYPE, "Total Monthly Rent", formats["label"])
    sheet.write_formula(
        row, COL_TOTAL_MONTHLY_RENT,
        f"=SUM({monthly_range})",
        formats["subtotal_currency"],
    )
    define_name_cell(workbook, NR_TOTAL_MONTHLY_RENT, SHEET_NAME, row, COL_TOTAL_MONTHLY_RENT)
    row += 1

    # Stabilized PGI Annual = Total Monthly Rent * 12 — THE critical output
    sheet.write(row, COL_TYPE, "Stabilized PGI (Annual)", formats["label"])
    sheet.write_formula(
        row, COL_TOTAL_MONTHLY_RENT,
        f"={NR_TOTAL_MONTHLY_RENT}*12",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_STABILIZED_PGI_ANNUAL, SHEET_NAME, row, COL_TOTAL_MONTHLY_RENT)
    row += 1

    # Residential / Commercial PGI splits — needed by Operating tab for ramp-aware income
    res_range = f"{xl_rowcol_to_cell(first_data_row, COL_RES_ANNUAL)}:{xl_rowcol_to_cell(last_data_row, COL_RES_ANNUAL)}"
    com_range = f"{xl_rowcol_to_cell(first_data_row, COL_COM_ANNUAL)}:{xl_rowcol_to_cell(last_data_row, COL_COM_ANNUAL)}"

    sheet.write(row, COL_TYPE, "Residential PGI (Annual)", formats["label"])
    sheet.write_formula(row, COL_RES_ANNUAL, f"=SUM({res_range})", formats["subtotal_currency"])
    define_name_cell(workbook, NR_RES_PGI_ANNUAL, SHEET_NAME, row, COL_RES_ANNUAL)
    row += 1

    sheet.write(row, COL_TYPE, "Commercial PGI (Annual)", formats["label"])
    sheet.write_formula(row, COL_COM_ANNUAL, f"=SUM({com_range})", formats["subtotal_currency"])
    define_name_cell(workbook, NR_COM_PGI_ANNUAL, SHEET_NAME, row, COL_COM_ANNUAL)
