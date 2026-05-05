"""Refinance Disposition tab — exit/sale analysis (only when mode=disposition).

Every cell is live: disposition inputs (broker fee %, lender fee %, current loan
balance, etc.) are editable named ranges, and Net Proceeds derives as a live
subtraction chain against those inputs. Default rates (7% selling cost, 1%
prepay penalty) come from the reference Excel model standard but are user-editable.
"""
from __future__ import annotations

from typing import Any, Dict

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_REFI_BROKER_FEE,
    NR_REFI_BROKER_FEE_PCT,
    NR_REFI_CURRENT_LOAN_BAL,
    NR_REFI_GROSS_SALE_PRICE,
    NR_REFI_LENDER_FEE,
    NR_REFI_LENDER_FEE_PCT,
    NR_REFI_LOAN_CLOSING_FEES,
    NR_REFI_NET_PROCEEDS,
    NR_REFI_NET_SALE_PRICE,
    NR_REFI_PREPAY_PENALTY,
    NR_REFI_PREPAY_PENALTY_PCT,
    NR_REFI_PROPERTY_VALUE,
    NR_REFI_SELLING_COST_PCT,
    NR_REFI_SELLING_COSTS,
    NR_REFI_TITLE_FEES,
    NR_REFI_UNRETURNED_CAPITAL,
)
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Disposition"

# Defaults from the reference Excel model (editable once exported)
DEFAULT_SELLING_COST_PCT = 0.07
DEFAULT_PREPAY_PENALTY_PCT = 0.01


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
    engine_result: Dict[str, Any],
) -> None:
    refi = model.refinance
    disp = refi.disposition if refi else None

    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 28)
    sheet.set_column("B:B", 16)

    sheet.set_row(0, 28)
    sheet.merge_range(0, 0, 0, 1, "Disposition Analysis", formats["title"])
    sheet.merge_range(
        1, 0, 1, 1,
        "Exit scenario — live formulas against editable inputs. Edit any value and Net Proceeds recalculates.",
        formats["subtitle"],
    )

    row = 3

    def _input_currency(label, value, nr):
        nonlocal row
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, safe_number(value), formats["input_currency"])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    def _input_percent(label, value, nr):
        nonlocal row
        sheet.write(row, 0, label, formats["label"])
        sheet.write_number(row, 1, safe_number(value), formats["input_percent"])
        define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    def _formula(label, formula, fmt="calc_currency", nr=None):
        nonlocal row
        sheet.write(row, 0, label, formats["label"])
        sheet.write_formula(row, 1, formula, formats[fmt])
        if nr:
            define_name_cell(workbook, nr, SHEET_NAME, row, 1)
        row += 1

    def _section(label):
        nonlocal row
        sheet.merge_range(row, 0, row, 1, label, formats["section"])
        row += 1

    # ─── Sale Proceeds ───────────────────────────────────────────────────
    _section("Sale Proceeds")
    _formula("Gross Sale Price", f"={NR_REFI_PROPERTY_VALUE}", nr=NR_REFI_GROSS_SALE_PRICE)
    _input_percent("Selling Cost %", DEFAULT_SELLING_COST_PCT, NR_REFI_SELLING_COST_PCT)
    _formula(
        "Selling Costs",
        f"={NR_REFI_GROSS_SALE_PRICE}*{NR_REFI_SELLING_COST_PCT}",
        nr=NR_REFI_SELLING_COSTS,
    )
    _formula(
        "Net Sale Price",
        f"={NR_REFI_GROSS_SALE_PRICE}-{NR_REFI_SELLING_COSTS}",
        nr=NR_REFI_NET_SALE_PRICE,
    )
    row += 1

    # ─── Costs & Payoffs ─────────────────────────────────────────────────
    _section("Costs & Payoffs")
    _input_currency(
        "Current Loan Balance",
        disp.current_loan_balance if disp else 0.0,
        NR_REFI_CURRENT_LOAN_BAL,
    )
    _input_percent(
        "Broker Fee %",
        disp.broker_fee_percent if disp else 0.0,
        NR_REFI_BROKER_FEE_PCT,
    )
    _formula(
        "Broker Fee",
        f"={NR_REFI_GROSS_SALE_PRICE}*{NR_REFI_BROKER_FEE_PCT}",
        nr=NR_REFI_BROKER_FEE,
    )
    _input_percent(
        "Lender Fee %",
        disp.lender_fee_percent if disp else 0.0,
        NR_REFI_LENDER_FEE_PCT,
    )
    _formula(
        "Lender Fee",
        f"={NR_REFI_CURRENT_LOAN_BAL}*{NR_REFI_LENDER_FEE_PCT}",
        nr=NR_REFI_LENDER_FEE,
    )
    _input_currency(
        "Loan Closing Fees",
        disp.loan_closing_fees if disp else 0.0,
        NR_REFI_LOAN_CLOSING_FEES,
    )
    _input_currency(
        "Title Fees",
        disp.title_fees if disp else 0.0,
        NR_REFI_TITLE_FEES,
    )
    _input_percent(
        "Prepay Penalty %",
        DEFAULT_PREPAY_PENALTY_PCT,
        NR_REFI_PREPAY_PENALTY_PCT,
    )
    _formula(
        "Prepay Penalty",
        f"={NR_REFI_CURRENT_LOAN_BAL}*{NR_REFI_PREPAY_PENALTY_PCT}",
        nr=NR_REFI_PREPAY_PENALTY,
    )
    _formula(
        "Loan Payoff",
        f"={NR_REFI_CURRENT_LOAN_BAL}",
    )
    _input_currency(
        "Unreturned Capital",
        disp.unreturned_capital if disp else 0.0,
        NR_REFI_UNRETURNED_CAPITAL,
    )
    row += 1

    # ─── Net Proceeds (live subtraction chain) ───────────────────────────
    sheet.write(row, 0, "Net Proceeds", formats["label"])
    sheet.write_formula(
        row, 1,
        f"={NR_REFI_NET_SALE_PRICE}-{NR_REFI_BROKER_FEE}-{NR_REFI_LENDER_FEE}"
        f"-{NR_REFI_LOAN_CLOSING_FEES}-{NR_REFI_TITLE_FEES}-{NR_REFI_PREPAY_PENALTY}"
        f"-{NR_REFI_CURRENT_LOAN_BAL}-{NR_REFI_UNRETURNED_CAPITAL}",
        formats["total_currency"],
    )
    define_name_cell(workbook, NR_REFI_NET_PROCEEDS, SHEET_NAME, row, 1)
