"""
Parity test harness for the dynamic Excel export.

Validates that the formulas in the generated workbook produce the same numbers
as the Python engine when evaluated.

How it works:
  1. Run build_120_month_cash_flow() on a reference deal (Maple Avenue, Riverside Crossing)
  2. Generate an .xlsx with the excel_export module
  3. Load the workbook into the `formulas` library (pure-Python Excel evaluator)
  4. Calculate the model — formulas resolves all named ranges and cell formulas
  5. Read named-range outputs from the calculated solution
  6. Compare against engine output within tolerance

The pure-Python `formulas` evaluator is deterministic, fast (~6 sec per
workbook), and CI-runnable without a system office suite.

Skip behavior:
  - Skips cleanly if the `formulas` library is not installed
  - Skips cleanly if the excel_export.generator module does not exist yet
  - Marked @pytest.mark.slow so it is excluded from fast pytest runs

Run locally:
  cd backend && python3 -m pytest tests/test_excel_export_parity.py -v -m slow
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from tests.riverside_payload import p_data
from tests.test_payloads import get_exact_maple_avenue_proforma

formulas = pytest.importorskip("formulas")

try:
    from app.services.excel_export.generator import generate_workbook  # noqa: F401
    GENERATOR_AVAILABLE = True
except ImportError:
    GENERATOR_AVAILABLE = False

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(not GENERATOR_AVAILABLE, reason="app.services.excel_export.generator not yet implemented"),
]

# Tolerances — match the engine's regression test precision.
# IRR rounded to 2 decimals in regression tests, so 1e-4 (0.01%) is the right gate.
TOLERANCE_IRR = 1e-4
TOLERANCE_EM = 1e-3
TOLERANCE_DOLLAR = 1.0


def _load_maple_avenue() -> ProformaModel:
    """Match the exact baseline used by test_maple_avenue_regression."""
    h_data = get_exact_maple_avenue_proforma()
    h_data["dashboard"]["budget"]["interest_reserve"] = 0
    h_data["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h_data["dashboard"]["mezz_toggle"] = False
    return ProformaModel(**h_data)


def _load_riverside() -> ProformaModel:
    return ProformaModel(**p_data)


def _load_maple_avenue_value_add() -> ProformaModel:
    """Maple Avenue payload with deal_type switched to value_add."""
    h_data = get_exact_maple_avenue_proforma()
    h_data["deal_type"] = "value_add"
    h_data["dashboard"]["budget"]["interest_reserve"] = 0
    h_data["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h_data["dashboard"]["mezz_toggle"] = False
    return ProformaModel(**h_data)


def _evaluate_workbook(xlsx_path: Path):
    """Load the xlsx into formulas and return the calculated solution dict."""
    xl_model = formulas.ExcelModel().loads(str(xlsx_path)).finish()
    return xl_model.calculate()


def _read_named(solution: dict, name: str, file_label: str):
    """Resolve a workbook-scoped named range to its scalar value.

    formulas keys named ranges as: '[<filename>]'!<NAME_UPPER>
    The value is a Ranges object whose .value is [[scalar]] for single cells.
    """
    key = f"'[{file_label}]'!{name.upper()}"
    if key not in solution:
        raise KeyError(f"Named range not found in calculated solution: {name}")
    v = solution[key].value
    if hasattr(v, "__iter__"):
        # Ranges return [[scalar]] for single-cell named ranges
        try:
            return float(v[0][0])
        except (IndexError, TypeError):
            return v
    return v


@pytest.mark.parametrize(
    "label,loader,expected_irr_pct",
    [
        ("maple_avenue", _load_maple_avenue, 10.99),
        ("riverside", _load_riverside, 12.04),
        ("maple_avenue_value_add", _load_maple_avenue_value_add, 10.99),
    ],
)
def test_excel_workbook_matches_engine(label, loader, expected_irr_pct, tmp_path):
    # 1. Engine — sanity check that the regression baseline still holds
    model = loader()
    engine = build_120_month_cash_flow(model)
    engine_irr_pct = round(engine["project_irr"] * 100, 2)
    assert engine_irr_pct == expected_irr_pct, (
        f"{label}: regression baseline drifted before Excel test could run "
        f"(expected {expected_irr_pct}%, got {engine_irr_pct}%)"
    )

    # 2. Generate workbook
    from app.services.excel_export.generator import generate_workbook

    file_label = f"{label}.xlsx"
    raw_path = tmp_path / file_label
    buffer = generate_workbook(model, engine)
    raw_path.write_bytes(buffer.getvalue())

    # 3. Evaluate via `formulas` library (pure-Python Excel evaluator)
    solution = _evaluate_workbook(raw_path)

    # 4. Headline metric parity — these are the named ranges the workbook MUST expose
    xlsx_irr = _read_named(solution, "Project_IRR", file_label)
    xlsx_em = _read_named(solution, "Project_EM", file_label)
    xlsx_noi_y1 = _read_named(solution, "NOI_Year1_Stabilized", file_label)
    xlsx_exit_value = _read_named(solution, "Exit_Value", file_label)
    xlsx_perm_loan = _read_named(solution, "Perm_Loan_Amount", file_label)
    xlsx_const_loan = _read_named(solution, "Const_Loan_Amount", file_label)
    xlsx_total_budget = _read_named(solution, "Total_Budget", file_label)

    # IRR — within 1 basis point
    assert abs(xlsx_irr - engine["project_irr"]) < TOLERANCE_IRR, (
        f"{label}: Project_IRR drift — xlsx={xlsx_irr}, engine={engine['project_irr']}"
    )

    # Equity multiple — within 0.001x
    assert abs(xlsx_em - engine["project_em"]) < TOLERANCE_EM, (
        f"{label}: Project_EM drift — xlsx={xlsx_em}, engine={engine['project_em']}"
    )

    # Stabilized Year 1 NOI — within $1
    assert abs(xlsx_noi_y1 - engine["base_noi"]) < TOLERANCE_DOLLAR, (
        f"{label}: NOI_Year1 drift — xlsx={xlsx_noi_y1}, engine={engine['base_noi']}"
    )

    # Exit value — within $1
    assert abs(xlsx_exit_value - engine["exit_value"]) < TOLERANCE_DOLLAR, (
        f"{label}: Exit_Value drift — xlsx={xlsx_exit_value}, engine={engine['exit_value']}"
    )

    # Permanent loan sized amount — within $1
    assert abs(xlsx_perm_loan - engine["perm_loan_total"]) < TOLERANCE_DOLLAR, (
        f"{label}: Perm_Loan_Amount drift — xlsx={xlsx_perm_loan}, engine={engine['perm_loan_total']}"
    )

    # Construction loan total — within $1
    assert abs(xlsx_const_loan - engine["const_loan_total"]) < TOLERANCE_DOLLAR, (
        f"{label}: Const_Loan_Amount drift — xlsx={xlsx_const_loan}, engine={engine['const_loan_total']}"
    )

    # Total budget should be positive (also engine has total_development_budget)
    assert xlsx_total_budget is not None and xlsx_total_budget > 0, (
        f"{label}: Total_Budget should be positive, got {xlsx_total_budget}"
    )
    assert abs(xlsx_total_budget - engine["total_development_budget"]) < TOLERANCE_DOLLAR, (
        f"{label}: Total_Budget drift — xlsx={xlsx_total_budget}, engine={engine['total_development_budget']}"
    )


# ─── Refinance parity ─────────────────────────────────────────────────────────

def _load_broad_ridge():
    from tests.test_refinance_engine import get_broad_ridge_inputs
    return get_broad_ridge_inputs()


def _load_university_city():
    from tests.test_refinance_engine import get_university_city_inputs
    return get_university_city_inputs()


def _load_university_city_disposition():
    from tests.test_refinance_engine import get_university_city_disposition_inputs
    return get_university_city_disposition_inputs()


def _load_broad_ridge_disposition():
    """Synthetic second disposition deal — Broad & Ridge with a disposition block.

    Parity asserts Excel formulas == engine output, so a synthetic block with
    realistic broker / lender / title fees exercises the dispo formulas independently
    from the University City values.
    """
    from tests.test_refinance_engine import get_broad_ridge_inputs
    data = get_broad_ridge_inputs()
    data["refinance"]["mode"] = "disposition"
    data["refinance"]["disposition"] = {
        "unreturned_capital": 500_000.00,
        "current_loan_balance": 4_680_000.00,  # matches the engine's final_loan target
        "broker_fee_percent": 0.02,
        "lender_fee_percent": 0.005,
        "loan_closing_fees": 25_000.00,
        "title_fees": 15_000.00,
    }
    return data


@pytest.mark.parametrize(
    "label,loader,mode",
    [
        ("broad_ridge_acquisition", _load_broad_ridge, "acquisition"),
        ("university_city_acquisition", _load_university_city, "acquisition"),
        ("broad_ridge_disposition", _load_broad_ridge_disposition, "disposition"),
        ("university_city_disposition", _load_university_city_disposition, "disposition"),
    ],
)
def test_refinance_workbook_matches_engine(label, loader, mode, tmp_path):
    """Refinance Excel: P&L NOI, loan sizing, projection, and (when disposition
    mode) every disposition-tab named range all match engine output within $1."""
    from app.services.refinance_engine import build_refinance_proforma
    from app.services.excel_export.generator import generate_workbook

    data = loader()
    model = ProformaModel(**data)
    engine = build_refinance_proforma(model.refinance)
    assert engine["mode"] == mode, f"{label}: engine mode drift"

    file_label = f"{label}_refi.xlsx"
    raw_path = tmp_path / file_label
    buffer = generate_workbook(model, engine)
    raw_path.write_bytes(buffer.getvalue())

    solution = _evaluate_workbook(raw_path)

    def _assert_close(name, expected, *, tol=TOLERANCE_DOLLAR):
        xlsx = _read_named(solution, name, file_label)
        assert abs(xlsx - expected) < tol, (
            f"{label}: {name} drift — xlsx={xlsx}, engine={expected}"
        )

    # ─── Core tabs (always present) ─────────────────────────────────────
    _assert_close("Refi_NOI", engine["pnl"]["noi"])
    _assert_close("Refi_Property_Value", engine["loan_sizing"]["property_value"])
    _assert_close("Refi_Final_Loan", engine["loan_sizing"]["final_loan"])
    _assert_close("Refi_Annual_DS", engine["loan_sizing"]["annual_debt_service"])

    # ─── Disposition tab — only when mode=disposition ────────────────────
    if mode != "disposition":
        return

    disp_engine = engine["disposition"]
    assert disp_engine is not None, f"{label}: engine missing disposition block"

    _assert_close("Refi_Gross_Sale_Price", disp_engine["gross_sale_price"])
    _assert_close("Refi_Selling_Costs", disp_engine["selling_costs"])
    _assert_close("Refi_Net_Sale_Price", disp_engine["net_sale_price"])
    _assert_close("Refi_Broker_Fee", disp_engine["broker_fee"])
    _assert_close("Refi_Lender_Fee", disp_engine["lender_fee"])
    _assert_close("Refi_Prepay_Penalty", disp_engine["prepay_penalty"])
    _assert_close("Refi_Net_Proceeds", disp_engine["net_proceeds"])


# ─── Multi-tier waterfall GP/LP parity ────────────────────────────────────────

def _load_riverside_multi_tier() -> ProformaModel:
    """Riverside Crossing with multi_tier waterfall enabled."""
    import copy
    data = copy.deepcopy(p_data)
    data["model_settings"] = {
        "waterfall_mode": "multi_tier",
        "waterfall_tiers": [
            {"irr_hurdle": 0.08, "gp_promote_pct": 0.0},
            {"irr_hurdle": 0.12, "gp_promote_pct": 0.20},
            {"irr_hurdle": 0.18, "gp_promote_pct": 0.40},
        ],
        "residual_gp_promote_pct": 0.50,
        "gp_equity_share": 0.10,
        "lp_equity_share": 0.90,
    }
    return ProformaModel(**data)


def _load_maple_avenue_multi_tier() -> ProformaModel:
    """Maple Avenue with multi_tier — all equity split, no promote divergence."""
    h_data = get_exact_maple_avenue_proforma()
    h_data["dashboard"]["budget"]["interest_reserve"] = 0
    h_data["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h_data["dashboard"]["mezz_toggle"] = False
    h_data["model_settings"] = {
        "waterfall_mode": "multi_tier",
        "waterfall_tiers": [
            {"irr_hurdle": 0.08, "gp_promote_pct": 0.0},
            {"irr_hurdle": 0.12, "gp_promote_pct": 0.20},
            {"irr_hurdle": 0.18, "gp_promote_pct": 0.40},
        ],
        "residual_gp_promote_pct": 0.50,
    }
    return ProformaModel(**h_data)


def _load_riverside_multi_tier_catchup() -> ProformaModel:
    """Riverside Crossing with multi_tier waterfall + GP catch-up enabled."""
    import copy
    data = copy.deepcopy(p_data)
    data["model_settings"] = {
        "waterfall_mode": "multi_tier",
        "waterfall_tiers": [
            {"irr_hurdle": 0.08, "gp_promote_pct": 0.0},
            {"irr_hurdle": 0.12, "gp_promote_pct": 0.20},
            {"irr_hurdle": 0.18, "gp_promote_pct": 0.40},
        ],
        "residual_gp_promote_pct": 0.50,
        "gp_equity_share": 0.10,
        "lp_equity_share": 0.90,
        "gp_catchup": True,
    }
    return ProformaModel(**data)


def _load_maple_avenue_multi_tier_catchup() -> ProformaModel:
    """Maple Avenue with multi_tier waterfall + GP catch-up enabled."""
    h_data = get_exact_maple_avenue_proforma()
    h_data["dashboard"]["budget"]["interest_reserve"] = 0
    h_data["dashboard"]["budget"]["financing_cost_upfront_ratio"] = 0.5
    h_data["dashboard"]["mezz_toggle"] = False
    h_data["model_settings"] = {
        "waterfall_mode": "multi_tier",
        "waterfall_tiers": [
            {"irr_hurdle": 0.08, "gp_promote_pct": 0.0},
            {"irr_hurdle": 0.12, "gp_promote_pct": 0.20},
            {"irr_hurdle": 0.18, "gp_promote_pct": 0.40},
        ],
        "residual_gp_promote_pct": 0.50,
        "gp_catchup": True,
    }
    return ProformaModel(**h_data)


@pytest.mark.parametrize(
    "label,loader",
    [
        ("maple_avenue_multi_tier", _load_maple_avenue_multi_tier),
        ("riverside_multi_tier", _load_riverside_multi_tier),
    ],
)
def test_multi_tier_waterfall_gp_lp_parity(label, loader, tmp_path):
    """European waterfall: GP/LP IRR and EM match engine's calculate_waterfall()."""
    import datetime
    from app.services.waterfall import WaterfallConfig, WaterfallTier, calculate_waterfall
    from app.services.excel_export.generator import generate_workbook
    from app.services.excel_export.utils import month_date

    model = loader()
    engine = build_120_month_cash_flow(model)

    # Build engine-side European waterfall for ground truth
    ms = model.model_settings
    tiers_raw = ms.waterfall_tiers
    tiers = [WaterfallTier(irr_hurdle=t.irr_hurdle, gp_promote_pct=t.gp_promote_pct) for t in tiers_raw]
    gp_eq = ms.gp_equity_share if ms.gp_equity_share is not None else model.dashboard.gp_equity_percent
    lp_eq = ms.lp_equity_share if ms.lp_equity_share is not None else model.dashboard.lp_equity_percent
    wf_config = WaterfallConfig(
        tiers=tiers, gp_equity_share=gp_eq, lp_equity_share=lp_eq,
        gp_catchup=ms.gp_catchup, residual_gp_promote_pct=ms.residual_gp_promote_pct,
    )
    acq = model.dashboard.acquisition_date
    dates = [month_date(acq, m) for m in range(1, 121)]
    wf_result = calculate_waterfall(dates, engine["m_levered_cf"], wf_config)

    # Generate workbook
    file_label = f"{label}.xlsx"
    raw_path = tmp_path / file_label
    buffer = generate_workbook(model, engine)
    raw_path.write_bytes(buffer.getvalue())

    solution = _evaluate_workbook(raw_path)

    xlsx_gp_irr = _read_named(solution, "GP_IRR", file_label)
    xlsx_lp_irr = _read_named(solution, "LP_IRR", file_label)
    xlsx_gp_em = _read_named(solution, "GP_EM", file_label)
    xlsx_lp_em = _read_named(solution, "LP_EM", file_label)

    # GP IRR within 1 basis point
    assert abs(xlsx_gp_irr - wf_result.gp_irr) < TOLERANCE_IRR, (
        f"{label}: GP_IRR drift — xlsx={xlsx_gp_irr:.4%}, engine={wf_result.gp_irr:.4%}"
    )
    # LP IRR within 1 basis point
    assert abs(xlsx_lp_irr - wf_result.lp_irr) < TOLERANCE_IRR, (
        f"{label}: LP_IRR drift — xlsx={xlsx_lp_irr:.4%}, engine={wf_result.lp_irr:.4%}"
    )
    # GP EM within 0.001x
    assert abs(xlsx_gp_em - wf_result.gp_equity_multiple) < TOLERANCE_EM, (
        f"{label}: GP_EM drift — xlsx={xlsx_gp_em:.3f}, engine={wf_result.gp_equity_multiple:.3f}"
    )
    # LP EM within 0.001x
    assert abs(xlsx_lp_em - wf_result.lp_equity_multiple) < TOLERANCE_EM, (
        f"{label}: LP_EM drift — xlsx={xlsx_lp_em:.3f}, engine={wf_result.lp_equity_multiple:.3f}"
    )


# ─── GP Catch-Up: live Excel formula parity ──────────────────────────────────

@pytest.mark.parametrize(
    "label,loader",
    [
        ("maple_avenue_catchup", _load_maple_avenue_multi_tier_catchup),
        ("riverside_catchup", _load_riverside_multi_tier_catchup),
    ],
)
def test_gp_catchup_is_live_formula_and_matches_engine(label, loader, tmp_path):
    """GP catch-up tier: Excel formula evaluates to engine value AND is a
    formula cell (not a frozen number). Verifies both parity and liveness —
    the original defect was that catchup was written as a static value that
    didn't respond to hurdle / promote edits on the Assumptions tab."""
    import openpyxl
    from app.services.excel_export.generator import generate_workbook

    model = loader()
    engine = build_120_month_cash_flow(model)
    engine_catchup = engine["waterfall_breakdown"]["gp_catchup_amount"]
    # Sanity: the loader should produce a deal where catchup actually triggers.
    assert engine_catchup > 0, (
        f"{label}: engine catchup is 0; parametrize a deal where Tier 1 LP "
        f"actually earns a preferred return so catchup is non-trivial."
    )

    file_label = f"{label}.xlsx"
    raw_path = tmp_path / file_label
    buffer = generate_workbook(model, engine)
    raw_path.write_bytes(buffer.getvalue())

    # Parity — the formula must evaluate to the engine amount within 2bp
    # relative (or $1 absolute, whichever is looser). The catchup derives
    # from Tier 1 LP distribution, which Excel solves via XNPV closed-form
    # and the engine solves via pyxirr binary search; the two agree within
    # ~1bp on Tier 1 and that drift propagates proportionally into catchup.
    solution = _evaluate_workbook(raw_path)
    xlsx_catchup = _read_named(solution, "GP_Catchup", file_label)
    assert xlsx_catchup == pytest.approx(engine_catchup, rel=2e-4, abs=TOLERANCE_DOLLAR), (
        f"{label}: GP_Catchup drift — xlsx={xlsx_catchup:,.2f}, engine={engine_catchup:,.2f}"
    )

    # Liveness — the cell under NR_GP_CATCHUP must be a formula, not a static
    # number. openpyxl exposes `data_type == 'f'` for formula cells.
    wb = openpyxl.load_workbook(raw_path, data_only=False)
    defined_name = wb.defined_names.get("GP_Catchup")
    assert defined_name is not None, f"{label}: GP_Catchup named range missing"
    destinations = list(defined_name.destinations)
    assert len(destinations) == 1, (
        f"{label}: GP_Catchup should point to exactly one cell, got {destinations}"
    )
    sheet_name, cell_ref = destinations[0]
    sheet = wb[sheet_name]
    catchup_cell = sheet[cell_ref.replace("$", "")]
    assert catchup_cell.data_type == "f", (
        f"{label}: GP_Catchup cell at {sheet_name}!{cell_ref} is data_type "
        f"{catchup_cell.data_type!r} (value={catchup_cell.value!r}); expected "
        f"'f' (formula). Frozen-number regression."
    )
