"""Fix-and-Flip Sources & Uses tab — loan sizing + ARV + sources/uses tables."""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter

from app.models.proforma import DebtSizingMethod, ProformaModel

from ..named_ranges import (
    NR_FF_ACQ_FEE,
    NR_FF_ARV,
    NR_FF_ARV_PSF,
    NR_FF_BASE_PROJECT_COSTS,
    NR_FF_FEE_PCT,
    NR_FF_INTEREST_RESERVE,
    NR_FF_LOAN_AMOUNT,
    NR_FF_LOAN_FEES,
    NR_FF_LP_CONTRIB,
    NR_FF_LP_EQUITY,
    NR_FF_LTC_LOAN,
    NR_FF_LTC_PCT,
    NR_FF_LTV_LOAN,
    NR_FF_LTV_PCT,
    NR_FF_NET_SALE_PROCEEDS,
    NR_FF_PURCHASE,
    NR_FF_PURCHASE_CLOSING,
    NR_FF_SELLING_COSTS,
    NR_FF_SELLING_PCT,
    NR_FF_SF,
    NR_FF_SPONSOR_CONTRIB,
    NR_FF_SPONSOR_EQUITY,
    NR_FF_TOTAL_EQUITY,
    NR_FF_TOTAL_PROJECT_COSTS,
    NR_FF_USER_BUDGET_TOTAL,
)
from ..utils import define_name_cell

SHEET_NAME = "Sources & Uses"


def _loan_amount_formula(model: ProformaModel) -> str:
    """Engine sizes to LTV only when debt_sizing_method==ltv; otherwise MIN(LTC, LTV)."""
    ms = model.model_settings or (
        model.fix_and_flip.model_settings if model.fix_and_flip else None
    )
    if ms is not None and ms.debt_sizing_method == DebtSizingMethod.ltv:
        return f"={NR_FF_LTV_LOAN}"
    return f"=MIN({NR_FF_LTC_LOAN},{NR_FF_LTV_LOAN})"


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 28)
    sheet.set_column("B:B", 18)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 1, "Sources & Uses — Fix & Flip", formats["title"])
    sheet.merge_range(
        1, 0, 1, 1,
        "Live loan sizing, ARV, and reconciliation of sources against uses.",
        formats["subtitle"],
    )

    row = 3

    # ─── ARV & Sale ──────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "ARV & Sale", formats["section"])
    row += 1
    sheet.write(row, 0, "ARV", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_ARV_PSF}*{NR_FF_SF}", formats["calc_currency"])
    define_name_cell(workbook, NR_FF_ARV, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Selling Costs", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_ARV}*{NR_FF_SELLING_PCT}", formats["calc_currency"])
    define_name_cell(workbook, NR_FF_SELLING_COSTS, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Net Sale Proceeds", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_ARV}-{NR_FF_SELLING_COSTS}", formats["total_currency"])
    define_name_cell(workbook, NR_FF_NET_SALE_PROCEEDS, SHEET_NAME, row, 1)
    row += 2

    # ─── Loan Sizing ─────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Loan Sizing", formats["section"])
    row += 1
    sheet.write(row, 0, "LTC Loan", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_BASE_PROJECT_COSTS}*{NR_FF_LTC_PCT}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_LTC_LOAN, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "LTV Loan", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_ARV}*{NR_FF_LTV_PCT}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_LTV_LOAN, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Loan Amount", formats["label"])
    sheet.write_formula(row, 1, _loan_amount_formula(model), formats["total_currency"])
    define_name_cell(workbook, NR_FF_LOAN_AMOUNT, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Loan Fees", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_LOAN_AMOUNT}*{NR_FF_FEE_PCT}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_LOAN_FEES, SHEET_NAME, row, 1)
    row += 2

    # ─── Total Project Costs ─────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Total Project Costs", formats["section"])
    row += 1
    sheet.write(row, 0, "Total Project Costs", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_BASE_PROJECT_COSTS}+{NR_FF_INTEREST_RESERVE}+{NR_FF_LOAN_FEES}",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_FF_TOTAL_PROJECT_COSTS, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Total Equity", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_TOTAL_PROJECT_COSTS}-{NR_FF_LOAN_AMOUNT}",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_FF_TOTAL_EQUITY, SHEET_NAME, row, 1)
    row += 2

    # ─── Sources ─────────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Sources", formats["section"])
    row += 1
    sheet.write(row, 0, "Senior Loan", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_LOAN_AMOUNT}", formats["calc_currency"])
    row += 1
    sheet.write(row, 0, "Sponsor Equity", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_TOTAL_EQUITY}*{NR_FF_SPONSOR_CONTRIB}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_SPONSOR_EQUITY, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "LP Equity", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_TOTAL_EQUITY}*{NR_FF_LP_CONTRIB}",
        formats["calc_currency"],
    )
    define_name_cell(workbook, NR_FF_LP_EQUITY, SHEET_NAME, row, 1)
    row += 1
    sheet.write(row, 0, "Total Sources", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_LOAN_AMOUNT}+{NR_FF_SPONSOR_EQUITY}+{NR_FF_LP_EQUITY}",
        formats["subtotal_currency"],
    )
    row += 2

    # ─── Uses ────────────────────────────────────────────────────────────
    sheet.merge_range(row, 0, row, 1, "Uses", formats["section"])
    row += 1
    sheet.write(row, 0, "Purchase + Closing", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_PURCHASE}+{NR_FF_PURCHASE_CLOSING}",
        formats["calc_currency"],
    )
    row += 1
    sheet.write(row, 0, "Loan Fees", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_LOAN_FEES}", formats["calc_currency"])
    row += 1
    sheet.write(row, 0, "Interest Reserve", formats["label"])
    sheet.write_formula(row, 1, f"={NR_FF_INTEREST_RESERVE}", formats["calc_currency"])
    row += 1
    sheet.write(row, 0, "Construction + Soft Costs", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_USER_BUDGET_TOTAL}+{NR_FF_ACQ_FEE}",
        formats["calc_currency"],
    )
    row += 1
    sheet.write(row, 0, "Total Uses", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_FF_PURCHASE}+{NR_FF_PURCHASE_CLOSING}+{NR_FF_LOAN_FEES}"
        f"+{NR_FF_INTEREST_RESERVE}+{NR_FF_USER_BUDGET_TOTAL}+{NR_FF_ACQ_FEE}",
        formats["subtotal_currency"],
    )
