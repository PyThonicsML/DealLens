"""Excel export entry point.

Assembles the Ground-Up workbook by delegating to per-tab builders. Returns an
in-memory BytesIO ready to stream as an HTTP response.

Build order matches the dependency chain in the Phase 1 plan:
  1. Assumptions  ← only tab implemented as of Step 2
  2. Cover, Rent Roll, Budget, S&U, Construction, Debt, Operating, Returns, Waterfall  (later steps)
"""
from __future__ import annotations

import io
from typing import Any, Dict

from app.models.proforma import ProformaModel

from .tabs import (
    assumptions,
    budget,
    construction,
    debt_schedule,
    operating,
    rent_roll,
    returns,
    sources_uses,
    waterfall,
)
from .utils import make_formats, make_workbook


def generate_workbook(
    model: ProformaModel,
    engine_result: Dict[str, Any],
) -> io.BytesIO:
    """Build the Excel workbook for a Ground-Up deal.

    Args:
        model: Validated ProformaModel (must be deal_type='ground_up' for now).
        engine_result: Output of build_120_month_cash_flow(model). Used by
            later tabs for sanity / loan sizing inputs that don't have a
            closed-form Excel expression.

    Returns:
        BytesIO buffer positioned at 0, ready to stream.
    """
    workbook, buffer = make_workbook()
    formats = make_formats(workbook)

    # Build order matters: tabs must be added in the order their named ranges
    # are defined so downstream formulas can resolve them. XlsxWriter resolves
    # all named ranges at workbook.close(), but adding tabs in dependency order
    # keeps the sheet tab strip readable.
    # Tab visual order matches the underwriting flow:
    # Inputs → Budget → Construction → Operating → Debt → S&U
    # Named ranges are resolved at workbook.close(), so build order doesn't
    # affect formula resolution — only the tab strip order analysts see.
    assumptions.build(workbook, model, formats)
    rent_roll.build(workbook, model, formats)
    budget.build(workbook, model, formats)
    construction.build(workbook, model, formats)
    operating.build_monthly(workbook, model, formats)
    operating.build_annual(workbook, model, formats)
    debt_schedule.build(workbook, model, formats)
    sources_uses.build(workbook, model, formats)
    returns.build(workbook, model, formats, engine_result)
    waterfall.build(workbook, model, formats, engine_result)

    workbook.close()
    buffer.seek(0)
    return buffer
