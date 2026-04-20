"""Shared helpers for the Excel export module.

Workbook construction, cell format library, and named-range registration.
"""
from __future__ import annotations

import io
from typing import Dict, Optional, Tuple

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell


def make_workbook() -> Tuple[xlsxwriter.Workbook, io.BytesIO]:
    """Create a new in-memory workbook + the buffer it writes to."""
    buffer = io.BytesIO()
    wb = xlsxwriter.Workbook(
        buffer,
        {
            "in_memory": True,
            "default_date_format": "yyyy-mm-dd",
            "remove_timezone": True,
        },
    )
    return wb, buffer


def make_formats(workbook: xlsxwriter.Workbook) -> Dict[str, object]:
    """Cell format library reused across all tabs.

    Editable input cells use a warm parchment background to visually distinguish
    them from formula-driven outputs. Matches the platform's design language.
    """
    return {
        "title": workbook.add_format(
            {
                "bold": True,
                "font_size": 16,
                "font_color": "#1A1A1A",
                "align": "left",
                "valign": "vcenter",
            }
        ),
        "subtitle": workbook.add_format(
            {
                "font_size": 10,
                "italic": True,
                "font_color": "#666666",
                "align": "left",
            }
        ),
        "section": workbook.add_format(
            {
                "bold": True,
                "font_size": 11,
                "font_color": "#1A1A1A",
                "bg_color": "#F4F2ED",
                "align": "left",
                "valign": "vcenter",
                "border": 1,
                "border_color": "#D4C896",
            }
        ),
        "label": workbook.add_format(
            {
                "font_size": 10,
                "font_color": "#1A1A1A",
                "align": "left",
                "valign": "vcenter",
            }
        ),
        "input_text": workbook.add_format(
            {
                "font_size": 10,
                "bg_color": "#FFF9E6",
                "border": 1,
                "border_color": "#E8D89C",
                "align": "right",
            }
        ),
        "input_number": workbook.add_format(
            {
                "font_size": 10,
                "num_format": "#,##0",
                "bg_color": "#FFF9E6",
                "border": 1,
                "border_color": "#E8D89C",
                "align": "right",
            }
        ),
        "input_currency": workbook.add_format(
            {
                "font_size": 10,
                "num_format": '"$"#,##0',
                "bg_color": "#FFF9E6",
                "border": 1,
                "border_color": "#E8D89C",
                "align": "right",
            }
        ),
        "input_percent": workbook.add_format(
            {
                "font_size": 10,
                "num_format": "0.00%",
                "bg_color": "#FFF9E6",
                "border": 1,
                "border_color": "#E8D89C",
                "align": "right",
            }
        ),
        "input_date": workbook.add_format(
            {
                "font_size": 10,
                "num_format": "yyyy-mm-dd",
                "bg_color": "#FFF9E6",
                "border": 1,
                "border_color": "#E8D89C",
                "align": "right",
            }
        ),
        "input_bool": workbook.add_format(
            {
                "font_size": 10,
                "bg_color": "#FFF9E6",
                "border": 1,
                "border_color": "#E8D89C",
                "align": "right",
            }
        ),
        "frozen_label": workbook.add_format(
            {
                "font_size": 10,
                "italic": True,
                "font_color": "#888888",
                "align": "left",
            }
        ),
        "frozen_value": workbook.add_format(
            {
                "font_size": 10,
                "italic": True,
                "font_color": "#888888",
                "bg_color": "#F4F2ED",
                "border": 1,
                "border_color": "#D4D4D4",
                "align": "right",
            }
        ),
        "warning_banner": workbook.add_format(
            {
                "font_size": 9,
                "italic": True,
                "font_color": "#8B6914",
                "bg_color": "#FFF4D6",
                "align": "center",
                "valign": "vcenter",
                "border": 1,
                "border_color": "#E8D89C",
            }
        ),
        # ─── Calculated cell formats (formula-driven, no editable bg) ──────
        "calc_currency": workbook.add_format(
            {
                "font_size": 10,
                "num_format": '"$"#,##0',
                "bg_color": "#FFFFFF",
                "border": 1,
                "border_color": "#E0E0E0",
                "align": "right",
            }
        ),
        "calc_number": workbook.add_format(
            {
                "font_size": 10,
                "num_format": "#,##0",
                "bg_color": "#FFFFFF",
                "border": 1,
                "border_color": "#E0E0E0",
                "align": "right",
            }
        ),
        "calc_percent": workbook.add_format(
            {
                "font_size": 10,
                "num_format": "0.00%",
                "bg_color": "#FFFFFF",
                "border": 1,
                "border_color": "#E0E0E0",
                "align": "right",
            }
        ),
        "subtotal_currency": workbook.add_format(
            {
                "font_size": 10,
                "bold": True,
                "num_format": '"$"#,##0',
                "bg_color": "#F8F6F0",
                "border": 1,
                "border_color": "#C8A960",
                "align": "right",
                "top": 2,
                "top_color": "#C8A960",
            }
        ),
        "subtotal_number": workbook.add_format(
            {
                "font_size": 10,
                "bold": True,
                "num_format": "#,##0",
                "bg_color": "#F8F6F0",
                "border": 1,
                "border_color": "#C8A960",
                "align": "right",
                "top": 2,
                "top_color": "#C8A960",
            }
        ),
        "total_currency": workbook.add_format(
            {
                "font_size": 11,
                "bold": True,
                "num_format": '"$"#,##0',
                "bg_color": "#F4F2ED",
                "border": 2,
                "border_color": "#C8A960",
                "align": "right",
            }
        ),
        "table_header": workbook.add_format(
            {
                "font_size": 10,
                "bold": True,
                "font_color": "#FFFFFF",
                "bg_color": "#C8A960",
                "align": "center",
                "valign": "vcenter",
                "border": 1,
                "border_color": "#A8893A",
            }
        ),
    }


def define_name_cell(
    workbook: xlsxwriter.Workbook,
    name: str,
    sheet_name: str,
    row: int,
    col: int,
) -> None:
    """Register a workbook-scoped defined name pointing to a single cell.

    Uses absolute references so the named range survives row/column inserts.
    Sheet names with spaces are quoted automatically.
    """
    cell = xl_rowcol_to_cell(row, col, row_abs=True, col_abs=True)
    sheet_part = f"'{sheet_name}'" if " " in sheet_name else sheet_name
    workbook.define_name(name, f"={sheet_part}!{cell}")


def safe_number(value: Optional[float], default: float = 0.0) -> float:
    """Coerce Optional[float] (Pydantic) into a plain float for Excel."""
    return default if value is None else float(value)


def catchup_formula(
    tier1_lp_profit_expr: str,
    next_promote_cell: str,
    remaining_cell: str,
) -> str:
    """Live Excel formula for GP catch-up tier total (mirrors engine math).

    Engine (waterfall.py::_calculate_catchup):
        tier1_lp_profit = max(0, tier1_lp_distribution - lp_contributions)
        catchup = min(tier1_lp_profit / (1 - promote) * promote, remaining)

    `tier1_lp_profit_expr` should be a cell reference or expression that
    evaluates to the LP's Tier-1 profit (distribution minus contributions). The
    caller builds it — e.g. `MAX(0, Q7 - N3)` where N3 is LP contributions.
    IFERROR guards against a 100% promote input (division by zero).
    """
    raw = f"IFERROR({tier1_lp_profit_expr}/(1-{next_promote_cell})*{next_promote_cell},0)"
    return f"=MIN({raw},{remaining_cell})"


def safe_text(value: Optional[str], default: str = "") -> str:
    return default if value is None else str(value)


def month_date(start, m: int):
    """Return the date for month `m` (1-indexed) of the cash flow.

    Mirrors orchestrator.py::get_next_month: always returns the first day of
    the calendar month that is (m - 1) months after `start`. We need real
    calendar month spacing (not 30-day timedelta) because XIRR is sensitive to
    actual day counts — over 120 months a 30-day approximation drifts ~50 days
    and shifts the IRR by ~17 basis points.
    """
    from datetime import date

    # Coerce datetime → date, handle Pydantic datetime fields
    if hasattr(start, "year") and hasattr(start, "month"):
        year, month = start.year, start.month
    else:
        return None

    # Engine starts at first-of-month for M1 (orchestrator line 215 logs cur_date
    # which begins as start_date 2025-01-01 — already first of month).
    # Then increments via get_next_month, which always returns next month's day 1.
    target_month = month + (m - 1)
    target_year = year + (target_month - 1) // 12
    target_month = ((target_month - 1) % 12) + 1
    return date(target_year, target_month, 1)
