"""Parity harness for the Fix-and-Flip Excel export.

Verifies that formulas in the generated workbook produce the same numbers as
the Python engine, within tolerance. Uses the pure-Python `formulas` library
so CI can run it without a system office suite.

Two reference deals:
  - Brooklyn (LTC-constrained, 24-month hold)
  - Philly Rowhouse (LTV-constrained, 12-month hold)

Skip behavior:
  - Skips cleanly if the `formulas` library is not installed
  - Marked @pytest.mark.slow so it's excluded from fast pytest runs

Run locally:
  cd backend && python3 -m pytest tests/test_fix_and_flip_excel_parity.py -v -m slow
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.models.proforma import DealType, ProformaModel
from app.services.excel_export.generator import generate_workbook
from app.services.excel_export.named_ranges import (
    NR_FF_ACQ_FEE,
    NR_FF_ANNUALIZED_MARGIN,
    NR_FF_ARV,
    NR_FF_BASE_PROJECT_COSTS,
    NR_FF_EQUITY_MULTIPLE,
    NR_FF_INTEREST_RESERVE,
    NR_FF_LEVERED_IRR,
    NR_FF_LOAN_AMOUNT,
    NR_FF_LOAN_FEES,
    NR_FF_LP_DIST,
    NR_FF_LP_EQUITY,
    NR_FF_LP_PROFIT,
    NR_FF_LTC_LOAN,
    NR_FF_LTV_LOAN,
    NR_FF_NET_PROJECT_PROFIT,
    NR_FF_NET_SALE_PROCEEDS,
    NR_FF_PROFIT_MARGIN,
    NR_FF_PURCHASE_CLOSING,
    NR_FF_SELLING_COSTS,
    NR_FF_SPONSOR_DIST,
    NR_FF_SPONSOR_EQUITY,
    NR_FF_SPONSOR_PROFIT,
    NR_FF_TOTAL_EQUITY,
    NR_FF_TOTAL_PROJECT_COSTS,
    NR_FF_USER_BUDGET_TOTAL,
)
from app.services.fix_and_flip_engine import build_fix_and_flip_proforma

from tests.fix_flip_payloads import get_brooklyn_inputs, get_philly_rowhouse_inputs

formulas = pytest.importorskip("formulas")

pytestmark = pytest.mark.slow


TOLERANCE_DOLLAR = 1.0   # $1 precision for all currency fields
TOLERANCE_PCT = 1e-4     # 1bp for ratios / percentages
TOLERANCE_EM = 1e-3
TOLERANCE_IRR = 1e-4


def _evaluate_workbook(xlsx_path: Path):
    return formulas.ExcelModel().loads(str(xlsx_path)).finish().calculate()


def _read_named(solution: dict, name: str, file_label: str):
    key = f"'[{file_label}]'!{name.upper()}"
    if key not in solution:
        raise KeyError(f"Named range not found in calculated solution: {name}")
    v = solution[key].value
    if hasattr(v, "__iter__"):
        try:
            return float(v[0][0])
        except (IndexError, TypeError):
            return v
    return v


def _build_model(inputs):
    return ProformaModel(deal_type=DealType.fix_and_flip, fix_and_flip=inputs)


@pytest.mark.parametrize(
    "label,loader",
    [
        ("brooklyn", get_brooklyn_inputs),
        ("philly_rowhouse", get_philly_rowhouse_inputs),
    ],
)
def test_flip_workbook_matches_engine(label, loader, tmp_path):
    inputs = loader()
    model = _build_model(inputs)
    engine = build_fix_and_flip_proforma(inputs)

    buf = generate_workbook(model, engine)
    xlsx_path = tmp_path / f"flip_{label}.xlsx"
    xlsx_path.write_bytes(buf.getvalue())
    file_label = xlsx_path.name

    solution = _evaluate_workbook(xlsx_path)
    read = lambda name: _read_named(solution, name, file_label)

    purchase_closing = inputs.purchase_price * inputs.closing_cost_percent
    acq_fee = inputs.purchase_price * inputs.acquisition_fee_percent
    user_budget_total = sum(b.total for b in inputs.budget_items)
    base_project_costs = (
        inputs.purchase_price + purchase_closing + acq_fee + user_budget_total
    )

    # ─── Budget tab ──────────────────────────────────────────────────────
    assert read(NR_FF_USER_BUDGET_TOTAL) == pytest.approx(user_budget_total, abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_PURCHASE_CLOSING) == pytest.approx(purchase_closing, abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_ACQ_FEE) == pytest.approx(acq_fee, abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_BASE_PROJECT_COSTS) == pytest.approx(base_project_costs, abs=TOLERANCE_DOLLAR)

    # ─── Sources & Uses tab — ARV & loan sizing ──────────────────────────
    assert read(NR_FF_ARV) == pytest.approx(engine["arv"], abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_SELLING_COSTS) == pytest.approx(engine["selling_costs"], abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_NET_SALE_PROCEEDS) == pytest.approx(engine["net_sale_proceeds"], abs=TOLERANCE_DOLLAR)

    ltc_loan_expected = base_project_costs * inputs.financing.ltc_percent
    ltv_loan_expected = engine["arv"] * inputs.financing.ltv_percent
    assert read(NR_FF_LTC_LOAN) == pytest.approx(ltc_loan_expected, abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_LTV_LOAN) == pytest.approx(ltv_loan_expected, abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_LOAN_AMOUNT) == pytest.approx(engine["financing"]["loan_amount"], abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_LOAN_FEES) == pytest.approx(engine["financing"]["loan_fees"], abs=TOLERANCE_DOLLAR)

    # ─── Schedule tab — interest reserve ─────────────────────────────────
    # Excel sums balance × rate/12 over every month; engine does the same.
    # Floating-point noise should be < $0.01, well inside $1.
    assert read(NR_FF_INTEREST_RESERVE) == pytest.approx(
        engine["financing"]["interest_reserve"], abs=TOLERANCE_DOLLAR,
    )

    # ─── Total project costs & equity split ──────────────────────────────
    assert read(NR_FF_TOTAL_PROJECT_COSTS) == pytest.approx(
        engine["total_project_costs"], abs=TOLERANCE_DOLLAR,
    )
    expected_total_equity = engine["total_project_costs"] - engine["financing"]["loan_amount"]
    assert read(NR_FF_TOTAL_EQUITY) == pytest.approx(expected_total_equity, abs=TOLERANCE_DOLLAR)
    assert read(NR_FF_SPONSOR_EQUITY) == pytest.approx(
        engine["sources"]["sponsor_equity"], abs=TOLERANCE_DOLLAR,
    )
    assert read(NR_FF_LP_EQUITY) == pytest.approx(
        engine["sources"]["lp_equity"], abs=TOLERANCE_DOLLAR,
    )

    # ─── Returns tab ─────────────────────────────────────────────────────
    assert read(NR_FF_NET_PROJECT_PROFIT) == pytest.approx(
        engine["returns"]["net_project_profit"], abs=TOLERANCE_DOLLAR,
    )
    assert read(NR_FF_PROFIT_MARGIN) == pytest.approx(
        engine["returns"]["profit_margin"], abs=TOLERANCE_PCT,
    )
    assert read(NR_FF_ANNUALIZED_MARGIN) == pytest.approx(
        engine["returns"]["annualized_margin"], abs=TOLERANCE_PCT,
    )
    assert read(NR_FF_EQUITY_MULTIPLE) == pytest.approx(
        engine["returns"]["equity_multiple"], abs=TOLERANCE_EM,
    )
    assert read(NR_FF_LEVERED_IRR) == pytest.approx(
        engine["returns"]["levered_irr"], abs=TOLERANCE_IRR,
    )

    # ─── Partnership split ───────────────────────────────────────────────
    assert read(NR_FF_SPONSOR_PROFIT) == pytest.approx(
        engine["partnership"]["sponsor"]["profit"], abs=TOLERANCE_DOLLAR,
    )
    assert read(NR_FF_SPONSOR_DIST) == pytest.approx(
        engine["partnership"]["sponsor"]["distribution"], abs=TOLERANCE_DOLLAR,
    )
    assert read(NR_FF_LP_PROFIT) == pytest.approx(
        engine["partnership"]["lp"]["profit"], abs=TOLERANCE_DOLLAR,
    )
    assert read(NR_FF_LP_DIST) == pytest.approx(
        engine["partnership"]["lp"]["distribution"], abs=TOLERANCE_DOLLAR,
    )

    # ─── Cross-checks ────────────────────────────────────────────────────
    sponsor_eq = read(NR_FF_SPONSOR_EQUITY)
    lp_eq = read(NR_FF_LP_EQUITY)
    loan = read(NR_FF_LOAN_AMOUNT)
    tpc = read(NR_FF_TOTAL_PROJECT_COSTS)
    assert sponsor_eq + lp_eq + loan == pytest.approx(tpc, abs=TOLERANCE_DOLLAR), (
        "Sources (loan + sponsor + LP) should equal Total Project Costs"
    )


# ─── GP Catch-Up parity (multi-tier waterfall) ────────────────────────────────

def _build_model_with_catchup(inputs):
    """Build a ProformaModel with multi_tier waterfall + GP catch-up enabled.

    Tier 1 hurdle is set low (4%) so Brooklyn (profitable flip, short hold)
    actually clears Tier 1 with LP profit left over — otherwise the whole
    distribution fits inside Tier 1 and catchup never triggers. Philly is a
    losing deal and can't trigger catchup at any hurdle; it's expected to
    hit the skip branch below.
    """
    return ProformaModel(
        deal_type=DealType.fix_and_flip,
        fix_and_flip=inputs,
        model_settings={
            "waterfall_mode": "multi_tier",
            "waterfall_tiers": [
                {"irr_hurdle": 0.04, "gp_promote_pct": 0.0},
                {"irr_hurdle": 0.10, "gp_promote_pct": 0.20},
                {"irr_hurdle": 0.18, "gp_promote_pct": 0.40},
            ],
            "residual_gp_promote_pct": 0.50,
            "gp_equity_share": 0.10,
            "lp_equity_share": 0.90,
            "gp_catchup": True,
        },
    )


@pytest.mark.parametrize(
    "label,loader",
    [
        ("brooklyn_catchup", get_brooklyn_inputs),
        ("philly_rowhouse_catchup", get_philly_rowhouse_inputs),
    ],
)
def test_flip_catchup_is_live_formula_and_matches_engine(label, loader, tmp_path):
    """GP catch-up tier in Fix-and-Flip Excel must be a live formula that ties
    to the engine's gp_catchup_amount within $1."""
    import openpyxl
    from app.api.routes.deals import _apply_waterfall_if_needed

    inputs = loader()
    model = _build_model_with_catchup(inputs)
    engine = build_fix_and_flip_proforma(inputs)
    engine = _apply_waterfall_if_needed(model, engine)
    wb_data = engine.get("waterfall_breakdown")
    assert wb_data is not None, f"{label}: waterfall_breakdown missing from engine"
    engine_catchup = wb_data["gp_catchup_amount"]
    if engine_catchup <= 0:
        pytest.skip(
            f"{label}: engine catchup is 0 at these assumptions — Tier 1 didn't "
            f"earn a pref. Adjust the tier hurdles to force catchup."
        )

    buf = generate_workbook(model, engine)
    xlsx_path = tmp_path / f"flip_{label}.xlsx"
    xlsx_path.write_bytes(buf.getvalue())
    file_label = xlsx_path.name

    solution = _evaluate_workbook(xlsx_path)
    xlsx_catchup = _read_named(solution, "GP_Catchup", file_label)
    # 2bp relative or $1 absolute — see ground-up parity test for rationale
    # (XNPV closed-form vs pyxirr binary search for Tier 1 introduces ~1bp
    # drift that propagates into catchup proportionally).
    assert xlsx_catchup == pytest.approx(engine_catchup, rel=2e-4, abs=TOLERANCE_DOLLAR), (
        f"{label}: GP_Catchup drift — xlsx={xlsx_catchup:,.2f}, engine={engine_catchup:,.2f}"
    )

    # Liveness — the cell under NR_GP_CATCHUP must be a formula.
    wb = openpyxl.load_workbook(xlsx_path, data_only=False)
    defined_name = wb.defined_names.get("GP_Catchup")
    assert defined_name is not None, f"{label}: GP_Catchup named range missing"
    destinations = list(defined_name.destinations)
    assert len(destinations) == 1
    sheet_name, cell_ref = destinations[0]
    cell = wb[sheet_name][cell_ref.replace("$", "")]
    assert cell.data_type == "f", (
        f"{label}: GP_Catchup cell at {sheet_name}!{cell_ref} is data_type "
        f"{cell.data_type!r} (value={cell.value!r}); expected 'f' (formula). "
        f"Frozen-number regression."
    )
