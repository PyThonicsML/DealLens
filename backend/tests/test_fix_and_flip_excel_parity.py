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
