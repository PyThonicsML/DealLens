"""Budget tab — full development budget with live formula chain.

Every line item is an editable named range. Subtotals, contingencies, and
grand total are formulas that reference those named ranges. Editing any line
item propagates through to Total_Budget — and from there into Sources & Uses,
Construction Schedule, and Returns in later tabs.

Formula chain matches `app/services/budget.py` exactly:

    land_total = sum(6 land items)

    hard_subtotal = sum(6 hard items: demo, env, site_clearing, off_site,
                        construction_base, TI)
    hard_contingency_amount = hard_subtotal * Budget_Hard_Contingency_Pct
    hard_total = hard_subtotal + hard_contingency_amount

    developer_fee_amount = hard_total * Budget_Dev_Fee_Pct  (POST-contingency)

    soft_subtotal = sum(13 soft items) + developer_fee_amount
    soft_contingency_amount = soft_subtotal * Budget_Soft_Contingency_Pct
    soft_total = soft_subtotal + soft_contingency_amount

    financing_subtotal_base = sum(4 financing items)
    financing_total = financing_subtotal_base
                    + IF(Mezz_Toggle, Budget_Mezz_Interest_Reserve, 0)

    Total_Budget = Land_Total + Hard_Total + Soft_Total + Financing_Total
"""
from __future__ import annotations

from typing import Dict, Optional

import xlsxwriter

from app.models.proforma import ProformaModel

from ..named_ranges import (
    NR_BUDGET_ACCOUNTING,
    NR_BUDGET_ACQUISITION_FEE,
    NR_BUDGET_ARCHITECTURE,
    NR_BUDGET_BROKER_COMMISSION,
    NR_BUDGET_CARRY_COSTS,
    NR_BUDGET_CONST_INSURANCE,
    NR_BUDGET_CONSTRUCTION_BASE,
    NR_BUDGET_DD_FEES,
    NR_BUDGET_DEMOLITION,
    NR_BUDGET_DEV_FEE_PCT,
    NR_BUDGET_DEV_OVERHEAD,
    NR_BUDGET_ENGINEERING,
    NR_BUDGET_ENVIRONMENTAL,
    NR_BUDGET_FINANCING_UPFRONT_RATIO,
    NR_BUDGET_GUARANTOR_FEE,
    NR_BUDGET_HARD_CONTINGENCY_PCT,
    NR_BUDGET_IMPACT_FEES,
    NR_BUDGET_INTEREST_RESERVE,
    NR_BUDGET_LAND_CLOSING,
    NR_BUDGET_LAND_PURCHASE,
    NR_BUDGET_LEASEUP,
    NR_BUDGET_LEGAL,
    NR_BUDGET_LENDER_LEGAL,
    NR_BUDGET_LOAN_BROKER_FEE,
    NR_BUDGET_LOAN_ORIGINATION,
    NR_BUDGET_MARKETING,
    NR_BUDGET_MEZZ_INTEREST_RESERVE,
    NR_BUDGET_OFF_SITE_IMPROVEMENTS,
    NR_BUDGET_PERMITS,
    NR_BUDGET_RE_TAXES_CONST,
    NR_BUDGET_SITE_CLEARING,
    NR_BUDGET_SOFT_CONTINGENCY_PCT,
    NR_BUDGET_TI,
    NR_BUDGET_UTILITIES,
    NR_DEVELOPER_FEE_AMOUNT,
    NR_FINANCING_SUBTOTAL_BASE,
    NR_FINANCING_TOTAL,
    NR_HARD_CONTINGENCY_AMOUNT,
    NR_HARD_SUBTOTAL,
    NR_HARD_TOTAL,
    NR_LAND_TOTAL,
    NR_MEZZ_TOGGLE,
    NR_SOFT_CONTINGENCY_AMOUNT,
    NR_SOFT_SUBTOTAL,
    NR_SOFT_TOTAL,
    NR_TOTAL_BUDGET,
)
from ..utils import define_name_cell, safe_number

SHEET_NAME = "Budget"

LABEL_COL = 0
VALUE_COL = 1


class _Builder:
    """Stateful row cursor for the Budget tab."""

    def __init__(
        self,
        workbook: xlsxwriter.Workbook,
        sheet: xlsxwriter.worksheet.Worksheet,
        formats: Dict[str, object],
    ) -> None:
        self.wb = workbook
        self.sheet = sheet
        self.fmt = formats
        self.row = 0

    def title(self, text: str) -> None:
        self.sheet.set_row(self.row, 28)
        self.sheet.merge_range(self.row, 0, self.row, 1, text, self.fmt["title"])
        self.row += 1

    def subtitle(self, text: str) -> None:
        self.sheet.merge_range(self.row, 0, self.row, 1, text, self.fmt["subtitle"])
        self.row += 1

    def gap(self, n: int = 1) -> None:
        self.row += n

    def section(self, text: str) -> None:
        self.sheet.set_row(self.row, 20)
        self.sheet.merge_range(self.row, 0, self.row, 1, text, self.fmt["section"])
        self.row += 1

    def input_currency(self, label: str, value, named_range: str) -> None:
        self.sheet.write(self.row, LABEL_COL, label, self.fmt["label"])
        self.sheet.write(self.row, VALUE_COL, safe_number(value), self.fmt["input_currency"])
        define_name_cell(self.wb, named_range, SHEET_NAME, self.row, VALUE_COL)
        self.row += 1

    def input_percent(self, label: str, value, named_range: str) -> None:
        self.sheet.write(self.row, LABEL_COL, label, self.fmt["label"])
        self.sheet.write(self.row, VALUE_COL, safe_number(value), self.fmt["input_percent"])
        define_name_cell(self.wb, named_range, SHEET_NAME, self.row, VALUE_COL)
        self.row += 1

    def formula_currency(
        self,
        label: str,
        formula: str,
        named_range: Optional[str] = None,
        style: str = "calc_currency",
    ) -> None:
        self.sheet.write(self.row, LABEL_COL, label, self.fmt["label"])
        self.sheet.write_formula(self.row, VALUE_COL, formula, self.fmt[style])
        if named_range:
            define_name_cell(self.wb, named_range, SHEET_NAME, self.row, VALUE_COL)
        self.row += 1


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)
    sheet.set_column("A:A", 38)
    sheet.set_column("B:B", 22)

    b = _Builder(workbook, sheet, formats)
    bud = model.dashboard.budget

    b.title("Development Budget")
    b.subtitle(
        "Edit any line item. Subtotals, contingencies, and Total Budget recalculate automatically."
    )
    b.gap(2)

    # ─── 1. Land Costs ───────────────────────────────────────────────────
    b.section("1. Land Costs")
    b.input_currency("Land Purchase", bud.land_purchase, NR_BUDGET_LAND_PURCHASE)
    b.input_currency("Carry Costs", bud.carry_costs, NR_BUDGET_CARRY_COSTS)
    b.input_currency("Broker Commission", bud.broker_commission, NR_BUDGET_BROKER_COMMISSION)
    b.input_currency("Acquisition Fee", bud.acquisition_fee, NR_BUDGET_ACQUISITION_FEE)
    b.input_currency("Land Closing Costs", bud.land_closing_costs, NR_BUDGET_LAND_CLOSING)
    b.input_currency("Loan Broker Fee", bud.loan_broker_fee, NR_BUDGET_LOAN_BROKER_FEE)
    b.formula_currency(
        "Land Subtotal",
        f"={NR_BUDGET_LAND_PURCHASE}+{NR_BUDGET_CARRY_COSTS}+{NR_BUDGET_BROKER_COMMISSION}"
        f"+{NR_BUDGET_ACQUISITION_FEE}+{NR_BUDGET_LAND_CLOSING}+{NR_BUDGET_LOAN_BROKER_FEE}",
        named_range=NR_LAND_TOTAL,
        style="subtotal_currency",
    )
    b.gap()

    # ─── 2. Hard Costs ───────────────────────────────────────────────────
    b.section("2. Hard Costs")
    b.input_currency("Demolition", bud.demolition, NR_BUDGET_DEMOLITION)
    b.input_currency("Environmental", bud.environmental, NR_BUDGET_ENVIRONMENTAL)
    b.input_currency("Site Clearing", bud.site_clearing, NR_BUDGET_SITE_CLEARING)
    b.input_currency("Off-Site Improvements", bud.off_site_improvements, NR_BUDGET_OFF_SITE_IMPROVEMENTS)
    b.input_currency("Construction Base", bud.construction_base, NR_BUDGET_CONSTRUCTION_BASE)
    b.input_currency("Tenant Improvements", bud.tenant_improvements, NR_BUDGET_TI)
    b.formula_currency(
        "Hard Cost Subtotal",
        f"={NR_BUDGET_DEMOLITION}+{NR_BUDGET_ENVIRONMENTAL}+{NR_BUDGET_SITE_CLEARING}"
        f"+{NR_BUDGET_OFF_SITE_IMPROVEMENTS}+{NR_BUDGET_CONSTRUCTION_BASE}+{NR_BUDGET_TI}",
        named_range=NR_HARD_SUBTOTAL,
        style="subtotal_currency",
    )
    b.input_percent("Hard Cost Contingency %", bud.hard_cost_contingency_percent, NR_BUDGET_HARD_CONTINGENCY_PCT)
    b.formula_currency(
        "Hard Cost Contingency",
        f"={NR_HARD_SUBTOTAL}*{NR_BUDGET_HARD_CONTINGENCY_PCT}",
        named_range=NR_HARD_CONTINGENCY_AMOUNT,
        style="calc_currency",
    )
    b.formula_currency(
        "Hard Cost Total",
        f"={NR_HARD_SUBTOTAL}+{NR_HARD_CONTINGENCY_AMOUNT}",
        named_range=NR_HARD_TOTAL,
        style="subtotal_currency",
    )
    b.gap()

    # ─── 3. Soft Costs ───────────────────────────────────────────────────
    b.section("3. Soft Costs")
    b.input_currency("Architecture", bud.architecture, NR_BUDGET_ARCHITECTURE)
    b.input_currency("Engineering", bud.engineering, NR_BUDGET_ENGINEERING)
    b.input_currency("Permits", bud.permits, NR_BUDGET_PERMITS)
    b.input_currency("Due Diligence Fees", bud.dd_fees, NR_BUDGET_DD_FEES)
    b.input_currency("Impact Fees", bud.impact_fees, NR_BUDGET_IMPACT_FEES)
    b.input_currency("Legal", bud.legal, NR_BUDGET_LEGAL)
    b.input_currency("Accounting", bud.accounting, NR_BUDGET_ACCOUNTING)
    b.input_currency("Construction Insurance", bud.construction_insurance, NR_BUDGET_CONST_INSURANCE)
    b.input_currency("RE Taxes (Construction)", bud.re_taxes_during_construction, NR_BUDGET_RE_TAXES_CONST)
    b.input_currency("Developer Overhead", bud.developer_overhead, NR_BUDGET_DEV_OVERHEAD)
    b.input_currency("Utilities", bud.utilities, NR_BUDGET_UTILITIES)
    b.input_currency("Marketing", bud.marketing, NR_BUDGET_MARKETING)
    b.input_currency("Lease-Up Costs", bud.lease_up_costs, NR_BUDGET_LEASEUP)
    b.input_percent("Developer Fee %", bud.developer_fee_percent, NR_BUDGET_DEV_FEE_PCT)
    # Developer fee uses POST-contingency hard total — matches engine line 35
    b.formula_currency(
        "Developer Fee",
        f"={NR_HARD_TOTAL}*{NR_BUDGET_DEV_FEE_PCT}",
        named_range=NR_DEVELOPER_FEE_AMOUNT,
        style="calc_currency",
    )
    # Soft subtotal = 13 line items + developer fee (engine includes dev fee in the sum)
    b.formula_currency(
        "Soft Cost Subtotal",
        f"={NR_BUDGET_ARCHITECTURE}+{NR_BUDGET_ENGINEERING}+{NR_BUDGET_PERMITS}"
        f"+{NR_BUDGET_DD_FEES}+{NR_BUDGET_IMPACT_FEES}+{NR_BUDGET_LEGAL}+{NR_BUDGET_ACCOUNTING}"
        f"+{NR_BUDGET_CONST_INSURANCE}+{NR_BUDGET_RE_TAXES_CONST}+{NR_DEVELOPER_FEE_AMOUNT}"
        f"+{NR_BUDGET_DEV_OVERHEAD}+{NR_BUDGET_UTILITIES}+{NR_BUDGET_MARKETING}+{NR_BUDGET_LEASEUP}",
        named_range=NR_SOFT_SUBTOTAL,
        style="subtotal_currency",
    )
    b.input_percent("Soft Cost Contingency %", bud.soft_cost_contingency_percent, NR_BUDGET_SOFT_CONTINGENCY_PCT)
    b.formula_currency(
        "Soft Cost Contingency",
        f"={NR_SOFT_SUBTOTAL}*{NR_BUDGET_SOFT_CONTINGENCY_PCT}",
        named_range=NR_SOFT_CONTINGENCY_AMOUNT,
        style="calc_currency",
    )
    b.formula_currency(
        "Soft Cost Total",
        f"={NR_SOFT_SUBTOTAL}+{NR_SOFT_CONTINGENCY_AMOUNT}",
        named_range=NR_SOFT_TOTAL,
        style="subtotal_currency",
    )
    b.gap()

    # ─── 4. Financing Costs ──────────────────────────────────────────────
    b.section("4. Financing Costs")
    b.input_currency("Loan Origination Fees", bud.loan_origination_fees, NR_BUDGET_LOAN_ORIGINATION)
    b.input_currency("Lender Legal", bud.lender_legal, NR_BUDGET_LENDER_LEGAL)
    b.input_currency("Interest Reserve", bud.interest_reserve, NR_BUDGET_INTEREST_RESERVE)
    b.input_currency("Guarantor Fee", bud.guarantor_fee, NR_BUDGET_GUARANTOR_FEE)
    b.input_currency("Mezzanine Interest Reserve", bud.mezz_interest_reserve, NR_BUDGET_MEZZ_INTEREST_RESERVE)
    b.formula_currency(
        "Financing Subtotal (excl. mezz)",
        f"={NR_BUDGET_LOAN_ORIGINATION}+{NR_BUDGET_LENDER_LEGAL}"
        f"+{NR_BUDGET_INTEREST_RESERVE}+{NR_BUDGET_GUARANTOR_FEE}",
        named_range=NR_FINANCING_SUBTOTAL_BASE,
        style="calc_currency",
    )
    # Mezz reserve only included when Mezz_Toggle is TRUE — matches engine line 64
    b.formula_currency(
        "Financing Total",
        f"={NR_FINANCING_SUBTOTAL_BASE}"
        f"+IF({NR_MEZZ_TOGGLE},{NR_BUDGET_MEZZ_INTEREST_RESERVE},0)",
        named_range=NR_FINANCING_TOTAL,
        style="subtotal_currency",
    )
    b.input_percent(
        "Financing Cost Upfront Ratio",
        bud.financing_cost_upfront_ratio,
        NR_BUDGET_FINANCING_UPFRONT_RATIO,
    )
    b.gap()

    # ─── Grand Total ─────────────────────────────────────────────────────
    b.section("Total Development Budget")
    b.formula_currency(
        "Total Budget",
        f"={NR_LAND_TOTAL}+{NR_HARD_TOTAL}+{NR_SOFT_TOTAL}+{NR_FINANCING_TOTAL}",
        named_range=NR_TOTAL_BUDGET,
        style="total_currency",
    )
