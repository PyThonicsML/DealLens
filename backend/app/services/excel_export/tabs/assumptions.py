"""Assumptions tab — editable control panel.

Holds every scalar input from a Ground-Up ProformaModel as a named range. Edits
to any cell here propagate to every downstream tab that references the same
named range.

Methodology toggles (model_settings) are written as read-only frozen labels at
the bottom of the tab — the workbook is a snapshot of the chosen methodology.
"""
from __future__ import annotations

from typing import Dict, Optional

import xlsxwriter

from app.models.proforma import (
    DashboardInputs,
    DebtAssumptions,
    ModelSettings,
    PhaseTimeline,
    ProformaModel,
)

from ..named_ranges import (
    NR_ACQUISITION_DATE,
    NR_AM_FEE_PCT,
    NR_CAPEX_RESERVE_PER_UNIT_MONTH,
    NR_CLOSING_COSTS_PCT,
    NR_COMMERCIAL_OPEX_ANNUAL,
    NR_CONST_AMORT_YEARS,
    NR_CONST_INTEREST_RATE,
    NR_CONST_IO_MONTHS,
    NR_CONST_LENDER_QUOTED,
    NR_CONST_LOAN_FEES,
    NR_CONST_MAX_LTC,
    NR_CONST_MAX_LTV,
    NR_CONST_MIN_DSCR,
    NR_CONST_MIN_DY,
    NR_EXIT_CAP_RATE,
    NR_GP_EQUITY_PCT,
    NR_GP_REFI_PCT,
    NR_GROSS_BUILDING_AREA_SF,
    NR_HOLD_PERIOD_YEARS,
    NR_LP_EQUITY_PCT,
    NR_LP_REFI_PCT,
    NR_MEZZ_AMORT_YEARS,
    NR_MEZZ_INTEREST_RATE,
    NR_MEZZ_IO_MONTHS,
    NR_MEZZ_LENDER_QUOTED,
    NR_MEZZ_LOAN_FEES,
    NR_MEZZ_MAX_LTC,
    NR_MEZZ_MAX_LTV,
    NR_MEZZ_MIN_DSCR,
    NR_MEZZ_MIN_DY,
    NR_MEZZ_TOGGLE,
    NR_MGMT_FEE_PCT,
    NR_OPEX_GROWTH_RATE,
    NR_OTHER_INCOME_ANNUAL,
    NR_PERM_AMORT_YEARS,
    NR_PERM_DEBT_START_MONTH,
    NR_PERM_INTEREST_RATE,
    NR_PERM_IO_MONTHS,
    NR_PERM_LENDER_QUOTED,
    NR_PERM_LOAN_FEES,
    NR_PERM_MAX_LTC,
    NR_PERM_MAX_LTV,
    NR_PERM_MIN_DSCR,
    NR_PERM_MIN_DY,
    NR_PROJECT_ADDRESS,
    NR_PROJECT_CITY_STATE_ZIP,
    NR_PROJECT_TITLE,
    NR_RENT_GROWTH_RATE,
    NR_RESIDENTIAL_OPEX_ANNUAL,
    NR_SALE_MONTH,
    NR_SALES_COMMISSION_PCT,
    NR_SITE_AREA_SF,
    NR_SPONSOR_NAME,
    NR_VACANCY_RATE,
    PHASE_NAME_TO_RANGES,
)
from ..utils import define_name_cell, safe_number, safe_text

SHEET_NAME = "Assumptions"


class _Builder:
    """Stateful row cursor — appends labeled input cells and registers names."""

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

    def warning(self, text: str) -> None:
        self.sheet.set_row(self.row, 22)
        self.sheet.merge_range(self.row, 0, self.row, 1, text, self.fmt["warning_banner"])
        self.row += 1

    def gap(self, n: int = 1) -> None:
        self.row += n

    def section(self, text: str) -> None:
        self.sheet.set_row(self.row, 20)
        self.sheet.merge_range(self.row, 0, self.row, 1, text, self.fmt["section"])
        self.row += 1

    def input(
        self,
        label: str,
        value,
        fmt_key: str,
        named_range: Optional[str] = None,
    ) -> None:
        self.sheet.write(self.row, 0, label, self.fmt["label"])
        self.sheet.write(self.row, 1, value, self.fmt[fmt_key])
        if named_range:
            define_name_cell(self.wb, named_range, SHEET_NAME, self.row, 1)
        self.row += 1

    def frozen(self, label: str, value: str) -> None:
        self.sheet.write(self.row, 0, label, self.fmt["frozen_label"])
        self.sheet.write(self.row, 1, value, self.fmt["frozen_value"])
        self.row += 1


def build(
    workbook: xlsxwriter.Workbook,
    model: ProformaModel,
    formats: Dict[str, object],
) -> None:
    """Write the Assumptions tab into the workbook."""
    sheet = workbook.add_worksheet(SHEET_NAME)
    sheet.set_column("A:A", 38)
    sheet.set_column("B:B", 26)
    sheet.set_tab_color("#C8A960")
    sheet.hide_gridlines(2)

    b = _Builder(workbook, sheet, formats)
    dashboard: DashboardInputs = model.dashboard
    settings: ModelSettings = model.model_settings or ModelSettings()

    # ─── Header ──────────────────────────────────────────────────────────
    b.title("DealLens — Underwriting Assumptions")
    b.subtitle("Edit any input cell below. All downstream tabs recalculate automatically.")
    b.gap()
    b.warning(
        "Methodology toggles are FROZEN at export time. Change toggles in DealLens and re-export."
    )
    b.gap(2)

    # ─── Project Information ─────────────────────────────────────────────
    b.section("Project Information")
    b.input("Project Title", safe_text(dashboard.project_title), "input_text", NR_PROJECT_TITLE)
    b.input("Address", safe_text(dashboard.address), "input_text", NR_PROJECT_ADDRESS)
    b.input("City / State / Zip", safe_text(dashboard.city_state_zip), "input_text", NR_PROJECT_CITY_STATE_ZIP)
    b.input("Site Area (SF)", safe_number(dashboard.site_area_sf), "input_number", NR_SITE_AREA_SF)
    b.input("Gross Building Area (SF)", safe_number(dashboard.gross_building_area_sf), "input_number", NR_GROSS_BUILDING_AREA_SF)
    b.input("Sponsor", safe_text(dashboard.sponsor_name), "input_text", NR_SPONSOR_NAME)
    b.gap()

    # ─── Hold / Timing ───────────────────────────────────────────────────
    b.section("Hold & Timing")
    b.input("Acquisition Date", dashboard.acquisition_date, "input_date", NR_ACQUISITION_DATE)
    b.input("Hold Period (Years)", safe_number(dashboard.hold_period_years), "input_number", NR_HOLD_PERIOD_YEARS)
    b.input("Sale Month", safe_number(dashboard.sale_month), "input_number", NR_SALE_MONTH)
    b.input(
        "Perm Debt Start Month",
        safe_number(dashboard.perm_debt_start_month, default=25),
        "input_number",
        NR_PERM_DEBT_START_MONTH,
    )
    b.gap()

    # ─── Phase Timeline ──────────────────────────────────────────────────
    _write_phases(b, dashboard.phases)
    b.gap()

    # ─── Return / Exit Assumptions ───────────────────────────────────────
    b.section("Exit & Return Assumptions")
    b.input("Exit Cap Rate", safe_number(dashboard.exit_cap_rate), "input_percent", NR_EXIT_CAP_RATE)
    b.input("Vacancy Rate (Stabilized)", safe_number(dashboard.vacancy_rate), "input_percent", NR_VACANCY_RATE)
    b.input("Sales Commission %", safe_number(dashboard.sales_commission_base), "input_percent", NR_SALES_COMMISSION_PCT)
    b.input("Closing Costs %", safe_number(dashboard.closing_costs), "input_percent", NR_CLOSING_COSTS_PCT)
    b.input("AM Fee", safe_number(dashboard.am_fee), "input_percent", NR_AM_FEE_PCT)
    b.gap()

    # ─── Operating Assumptions ───────────────────────────────────────────
    b.section("Operating Assumptions")
    b.input("Rent Growth Rate", safe_number(dashboard.rent_growth_rate), "input_percent", NR_RENT_GROWTH_RATE)
    b.input("OpEx Growth Rate", safe_number(dashboard.opex_growth_rate), "input_percent", NR_OPEX_GROWTH_RATE)
    b.input("Management Fee %", safe_number(dashboard.management_fee_percent), "input_percent", NR_MGMT_FEE_PCT)
    b.input("CapEx Reserve (per unit / month)", safe_number(dashboard.capex_reserve_per_unit_per_month), "input_currency", NR_CAPEX_RESERVE_PER_UNIT_MONTH)
    b.input("Other Income (Annual)", safe_number(dashboard.other_income_annual), "input_currency", NR_OTHER_INCOME_ANNUAL)
    b.input("Residential OpEx (Annual)", safe_number(dashboard.residential_opex_annual), "input_currency", NR_RESIDENTIAL_OPEX_ANNUAL)
    b.input("Commercial OpEx (Annual)", safe_number(dashboard.commercial_opex_annual), "input_currency", NR_COMMERCIAL_OPEX_ANNUAL)
    b.gap()

    # ─── Construction Debt ───────────────────────────────────────────────
    _write_debt_block(
        b,
        title="Construction Debt",
        debt=dashboard.construction_debt,
        names={
            "max_ltv": NR_CONST_MAX_LTV,
            "max_ltc": NR_CONST_MAX_LTC,
            "min_dscr": NR_CONST_MIN_DSCR,
            "min_dy": NR_CONST_MIN_DY,
            "interest_rate": NR_CONST_INTEREST_RATE,
            "amort_years": NR_CONST_AMORT_YEARS,
            "io_months": NR_CONST_IO_MONTHS,
            "loan_fees": NR_CONST_LOAN_FEES,
            "lender_quoted": NR_CONST_LENDER_QUOTED,
        },
    )
    b.gap()

    # ─── Permanent Debt ──────────────────────────────────────────────────
    _write_debt_block(
        b,
        title="Permanent Debt",
        debt=dashboard.permanent_debt,
        names={
            "max_ltv": NR_PERM_MAX_LTV,
            "max_ltc": NR_PERM_MAX_LTC,
            "min_dscr": NR_PERM_MIN_DSCR,
            "min_dy": NR_PERM_MIN_DY,
            "interest_rate": NR_PERM_INTEREST_RATE,
            "amort_years": NR_PERM_AMORT_YEARS,
            "io_months": NR_PERM_IO_MONTHS,
            "loan_fees": NR_PERM_LOAN_FEES,
            "lender_quoted": NR_PERM_LENDER_QUOTED,
        },
    )
    b.gap()

    # ─── Mezzanine Debt ──────────────────────────────────────────────────
    b.section("Mezzanine Debt")
    b.input("Mezz Active", bool(dashboard.mezz_toggle), "input_bool", NR_MEZZ_TOGGLE)
    _write_debt_block(
        b,
        title=None,  # section header already written
        debt=dashboard.mezzanine_debt,
        names={
            "max_ltv": NR_MEZZ_MAX_LTV,
            "max_ltc": NR_MEZZ_MAX_LTC,
            "min_dscr": NR_MEZZ_MIN_DSCR,
            "min_dy": NR_MEZZ_MIN_DY,
            "interest_rate": NR_MEZZ_INTEREST_RATE,
            "amort_years": NR_MEZZ_AMORT_YEARS,
            "io_months": NR_MEZZ_IO_MONTHS,
            "loan_fees": NR_MEZZ_LOAN_FEES,
            "lender_quoted": NR_MEZZ_LENDER_QUOTED,
        },
    )
    b.gap()

    # ─── Equity Splits ───────────────────────────────────────────────────
    b.section("Equity Splits")
    b.input("GP Equity %", safe_number(dashboard.gp_equity_percent), "input_percent", NR_GP_EQUITY_PCT)
    b.input("LP Equity %", safe_number(dashboard.lp_equity_percent), "input_percent", NR_LP_EQUITY_PCT)
    b.input("GP Refi %", safe_number(dashboard.gp_refi_percent), "input_percent", NR_GP_REFI_PCT)
    b.input("LP Refi %", safe_number(dashboard.lp_refi_percent), "input_percent", NR_LP_REFI_PCT)
    b.gap()

    # ─── Frozen Methodology Toggles ──────────────────────────────────────
    b.section("Methodology (Frozen at Export)")
    b.frozen("Debt Sizing Method", _enum_value(settings.debt_sizing_method))
    b.frozen("Waterfall Structure", _enum_value(settings.waterfall_structure))
    b.frozen("Waterfall Mode", _enum_value(settings.waterfall_mode))
    b.frozen("Construction Draws", _enum_value(settings.construction_draws))
    b.frozen("Exit Valuation", _enum_value(settings.exit_valuation))
    b.frozen("Rent Growth Model", _enum_value(settings.rent_growth_model))
    b.frozen("GP Catch-Up", "TRUE" if settings.gp_catchup else "FALSE")
    b.frozen("Hold Period (Months)", str(settings.hold_period_months))


def _write_debt_block(
    b: _Builder,
    title: Optional[str],
    debt: DebtAssumptions,
    names: Dict[str, str],
) -> None:
    if title:
        b.section(title)
    b.input("Max LTV", safe_number(debt.max_ltv), "input_percent", names["max_ltv"])
    b.input("Max LTC", safe_number(debt.max_ltc), "input_percent", names["max_ltc"])
    b.input("Min DSCR", safe_number(debt.min_dscr), "input_number", names["min_dscr"])
    b.input("Min Debt Yield", safe_number(debt.min_debt_yield), "input_percent", names["min_dy"])
    b.input("Interest Rate", safe_number(debt.interest_rate), "input_percent", names["interest_rate"])
    b.input("Amortization (Years)", safe_number(debt.amortization_years), "input_number", names["amort_years"])
    b.input("IO Period (Months)", safe_number(debt.io_period_months), "input_number", names["io_months"])
    b.input("Loan Fees", safe_number(debt.loan_fees), "input_percent", names["loan_fees"])
    b.input("Lender Quoted Amount", safe_number(debt.lender_quoted_amount), "input_currency", names["lender_quoted"])


def _write_phases(b: _Builder, phases: list) -> None:
    """Write phase timeline rows + register named ranges by phase name match."""
    b.section("Phase Timeline")
    if not phases:
        return

    # Header row
    b.sheet.write(b.row, 0, "Phase", b.fmt["label"])
    b.sheet.write(b.row, 1, "Start → End (months)", b.fmt["label"])
    b.row += 1

    for phase in phases:
        phase_name = safe_text(phase.phase_name) or "Unnamed"
        start = safe_number(phase.start_month)
        end = safe_number(phase.end_month)

        b.sheet.write(b.row, 0, phase_name, b.fmt["label"])
        # Display as "M1 → M6" but store start as the cell value so a named range works
        b.sheet.write(b.row, 1, start, b.fmt["input_number"])

        # Match phase name (case-insensitive substring) to register named ranges
        # Each well-known phase gets a Phase_X_Start named range. The end-month
        # named range is created on a sibling cell in column C.
        lower = phase_name.lower()
        for keyword, (start_name, end_name) in PHASE_NAME_TO_RANGES.items():
            if keyword in lower:
                define_name_cell(b.wb, start_name, SHEET_NAME, b.row, 1)
                # Write end_month in column C (hidden from main two-col layout)
                b.sheet.write(b.row, 2, end, b.fmt["input_number"])
                define_name_cell(b.wb, end_name, SHEET_NAME, b.row, 2)
                break
        b.row += 1


# Maps raw enum / setting values to the human-readable labels analysts expect.
# Includes the actual Pydantic enum values; "static" / "base_only" from earlier
# specs are aliased to the live enum values they correspond to.
_FRIENDLY_LABELS = {
    # DebtSizingMethod
    "dscr": "DSCR-Constrained",
    "ltv": "Max LTV",
    "min_both": "Min of DSCR & LTV",
    # WaterfallStructure
    "one_tier": "1-Tier Straight Split",
    "two_tier": "2-Tier with Pref + Promote",
    "three_tier": "3-Tier Dual Hurdle",
    # waterfall_mode (string field)
    "simple": "Simple Split",
    "multi_tier": "N-Tier IRR-Based",
    # ConstructionDraws  (straight_line replaces the earlier "static" naming)
    "s_curve": "S-Curve",
    "straight_line": "Even Monthly",
    "static": "Even Monthly",
    # ExitValuation
    "cap_rate": "Cap Rate",
    "price_per_unit": "Price Per Unit",
    "price_per_sf": "Price Per SF",
    # RentGrowthModel  (per_unit replaces the earlier "base_only" naming)
    "blended": "Blended",
    "per_unit": "Per Unit",
    "base_only": "Base Only",
    # Generic catch-all
    "custom": "Custom",
}


def _enum_value(field) -> str:
    """Coerce a Pydantic enum / string field into a human-readable label."""
    if field is None:
        return "—"
    raw = field.value if hasattr(field, "value") else field
    raw_str = str(raw)
    return _FRIENDLY_LABELS.get(raw_str, raw_str.replace("_", " ").title())
