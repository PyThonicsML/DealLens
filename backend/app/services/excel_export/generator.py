"""Excel export entry point.

Assembles the workbook by delegating to per-tab builders. Returns an
in-memory BytesIO ready to stream as an HTTP response.

Supports:
  - Ground-Up / Value-Add (9 or 10 tabs — Waterfall only when multi_tier)
  - Refinance (4-5 tabs + optional Waterfall + optional Disposition)
  - Fix-and-Flip (5 tabs + optional Waterfall)
"""
from __future__ import annotations

import io
from typing import Any, Dict

from app.models.proforma import DealType, ProformaModel

from .tabs import (
    assumptions,
    budget,
    construction,
    debt_schedule,
    flip_assumptions,
    flip_budget,
    flip_returns,
    flip_schedule,
    flip_sources_uses,
    flip_waterfall,
    operating,
    refi_assumptions,
    refi_disposition,
    refi_loan_projection,
    refi_pnl,
    refi_rent_roll,
    refi_waterfall,
    rent_roll,
    returns,
    sources_uses,
    waterfall,
)
from .utils import make_formats, make_workbook


def _has_waterfall(model: ProformaModel) -> bool:
    """True when the deal has an active multi_tier waterfall with configured tiers."""
    ms = model.model_settings
    if ms is None:
        return False
    if ms.waterfall_mode != "multi_tier":
        return False
    tiers = ms.waterfall_tiers
    return tiers is not None and len(tiers) > 0


def generate_workbook(
    model: ProformaModel,
    engine_result: Dict[str, Any],
) -> io.BytesIO:
    """Build the Excel workbook for any supported deal type.

    Returns:
        BytesIO buffer positioned at 0, ready to stream.
    """
    workbook, buffer = make_workbook()
    formats = make_formats(workbook)

    if model.deal_type == DealType.refinance:
        _build_refinance(workbook, model, formats, engine_result)
    elif model.deal_type == DealType.fix_and_flip:
        _build_fix_and_flip(workbook, model, formats, engine_result)
    else:
        _build_ground_up(workbook, model, formats, engine_result)

    workbook.close()
    buffer.seek(0)
    return buffer


def _build_ground_up(workbook, model, formats, engine_result):
    assumptions.build(workbook, model, formats)
    rent_roll.build(workbook, model, formats)
    budget.build(workbook, model, formats)
    construction.build(workbook, model, formats)
    operating.build_monthly(workbook, model, formats)
    operating.build_annual(workbook, model, formats)
    debt_schedule.build(workbook, model, formats)
    sources_uses.build(workbook, model, formats)
    returns.build(workbook, model, formats, engine_result)
    if _has_waterfall(model):
        waterfall.build(workbook, model, formats, engine_result)


def _build_refinance(workbook, model, formats, engine_result):
    refi_assumptions.build(workbook, model, formats)
    refi_rent_roll.build(workbook, model, formats)
    refi_pnl.build(workbook, model, formats)
    refi_loan_projection.build(workbook, model, formats, engine_result)
    if model.refinance and model.refinance.mode == "disposition":
        refi_disposition.build(workbook, model, formats, engine_result)
    if _has_waterfall(model):
        refi_waterfall.build(workbook, model, formats, engine_result)


def _build_fix_and_flip(workbook, model, formats, engine_result):
    flip_assumptions.build(workbook, model, formats)
    flip_budget.build(workbook, model, formats)
    flip_schedule.build(workbook, model, formats, engine_result)
    flip_sources_uses.build(workbook, model, formats, engine_result)
    flip_returns.build(workbook, model, formats, engine_result)
    if _has_waterfall(model):
        flip_waterfall.build(workbook, model, formats, engine_result)
