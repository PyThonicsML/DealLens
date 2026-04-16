"""Refinance P&L Summary tab — formula-driven from Rent Roll + Assumptions."""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_REFI_COM_GPR,
    NR_REFI_EXP_INSURANCE,
    NR_REFI_EXP_REPAIRS,
    NR_REFI_EXP_RESERVES,
    NR_REFI_EXP_TAXES,
    NR_REFI_EXP_UTILITIES,
    NR_REFI_MGMT_FEE_PCT,
    NR_REFI_NOI,
    NR_REFI_OI_CLEANING,
    NR_REFI_OI_GROSS,
    NR_REFI_OI_INTERNET,
    NR_REFI_OI_LATE_FEES,
    NR_REFI_OI_OTHER,
    NR_REFI_OI_PET_FEES,
    NR_REFI_OI_RUBS,
    NR_REFI_OI_STORAGE,
    NR_REFI_RES_GPR,
    NR_REFI_TOTAL_EGI,
    NR_REFI_TOTAL_OPEX,
    NR_REFI_UNIT_FEES_ANNUAL,
    NR_REFI_VACANCY_COM,
    NR_REFI_VACANCY_OTHER,
    NR_REFI_VACANCY_RES,
)
from ..utils import define_name_cell

SHEET_NAME = "P&L Summary"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 28)
    sheet.set_column("B:B", 16)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 1, "P&L Summary — Stabilized Year 1", formats["title"])
    sheet.merge_range(1, 0, 1, 1,
                      "All values computed from Rent Roll and Assumptions. "
                      "Edit inputs and this tab recalculates.",
                      formats["subtitle"])

    row = 3

    def _section(label):
        nonlocal row
        sheet.merge_range(row, 0, row, 1, label, formats["section"])
        row += 1

    def _formula_row(label, formula, fmt="calc_currency", nr=None):
        nonlocal row
        sheet.write(row, 0, label, formats["label"])
        sheet.write_formula(row, 1, formula, formats[fmt])
        if nr:
            define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    def _blank():
        nonlocal row
        row += 1

    # ─── Revenue ─────────────────────────────────────────────────────────
    _section("Revenue")
    _formula_row("Residential GPR", f"={NR_REFI_RES_GPR}")
    _formula_row("  Vacancy", f"=-{NR_REFI_RES_GPR}*{NR_REFI_VACANCY_RES}")
    _formula_row("Residential EGI", f"={NR_REFI_RES_GPR}*(1-{NR_REFI_VACANCY_RES})")
    _blank()

    _formula_row("Commercial GPR", f"={NR_REFI_COM_GPR}")
    _formula_row("  Vacancy", f"=-{NR_REFI_COM_GPR}*{NR_REFI_VACANCY_COM}")
    _formula_row("Commercial EGI", f"={NR_REFI_COM_GPR}*(1-{NR_REFI_VACANCY_COM})")
    _blank()

    # Other income: unit fees + standalone items
    oi_standalone = (
        f"{NR_REFI_OI_INTERNET}+{NR_REFI_OI_LATE_FEES}+{NR_REFI_OI_PET_FEES}"
        f"+{NR_REFI_OI_RUBS}+{NR_REFI_OI_CLEANING}+{NR_REFI_OI_STORAGE}+{NR_REFI_OI_OTHER}"
    )
    oi_gross_formula = f"={NR_REFI_UNIT_FEES_ANNUAL}+{oi_standalone}"
    _formula_row("Other Income (Gross)", oi_gross_formula, nr=NR_REFI_OI_GROSS)
    _formula_row("  Vacancy", f"=-{NR_REFI_OI_GROSS}*{NR_REFI_VACANCY_OTHER}")
    _formula_row("Other Income (Net)", f"={NR_REFI_OI_GROSS}*(1-{NR_REFI_VACANCY_OTHER})")
    _blank()

    # Total EGI
    total_egi_formula = (
        f"={NR_REFI_RES_GPR}*(1-{NR_REFI_VACANCY_RES})"
        f"+{NR_REFI_COM_GPR}*(1-{NR_REFI_VACANCY_COM})"
        f"+{NR_REFI_OI_GROSS}*(1-{NR_REFI_VACANCY_OTHER})"
    )
    sheet.write(row, 0, "Total EGI", formats["label"])
    sheet.write_formula(row, 1, total_egi_formula, formats["total_currency"])
    define_name_cell(workbook, NR_REFI_TOTAL_EGI, SHEET_NAME, row, 1)
    row += 2

    # ─── Operating Expenses ──────────────────────────────────────────────
    _section("Operating Expenses")
    _formula_row("Real Estate Taxes", f"={NR_REFI_EXP_TAXES}")
    _formula_row("Insurance", f"={NR_REFI_EXP_INSURANCE}")
    _formula_row("Utilities", f"={NR_REFI_EXP_UTILITIES}")
    _formula_row("Repairs & Maintenance", f"={NR_REFI_EXP_REPAIRS}")
    # Mgmt fee = (Res GPR + Com GPR) × mgmt %
    _formula_row("Management Fee",
                 f"=({NR_REFI_RES_GPR}+{NR_REFI_COM_GPR})*{NR_REFI_MGMT_FEE_PCT}")
    _formula_row("Reserves", f"={NR_REFI_EXP_RESERVES}")

    # Total OpEx
    total_opex_formula = (
        f"={NR_REFI_EXP_TAXES}+{NR_REFI_EXP_INSURANCE}+{NR_REFI_EXP_UTILITIES}"
        f"+{NR_REFI_EXP_REPAIRS}"
        f"+({NR_REFI_RES_GPR}+{NR_REFI_COM_GPR})*{NR_REFI_MGMT_FEE_PCT}"
        f"+{NR_REFI_EXP_RESERVES}"
    )
    sheet.write(row, 0, "Total OpEx", formats["label"])
    sheet.write_formula(row, 1, total_opex_formula, formats["subtotal_currency"])
    define_name_cell(workbook, NR_REFI_TOTAL_OPEX, SHEET_NAME, row, 1)
    row += 2

    # ─── NOI ─────────────────────────────────────────────────────────────
    sheet.write(row, 0, "Net Operating Income", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_REFI_TOTAL_EGI}-{NR_REFI_TOTAL_OPEX}",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_REFI_NOI, SHEET_NAME, row, 1)
