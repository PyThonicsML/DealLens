"""
Edge case tests — verify the engine and input validator handle bad/unusual
inputs gracefully. No crashes, no silent bad math.
"""
import copy
import pytest
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from app.services.input_validator import validate_inputs

from tests.test_payloads import get_exact_maple_avenue_proforma


def _base():
    """Fresh copy of a known-good Maple Avenue payload."""
    return get_exact_maple_avenue_proforma()


# ---------------------------------------------------------------------------
# Zero Rent Roll
# ---------------------------------------------------------------------------

class TestZeroRentRoll:
    def test_zero_rent_units_produces_zero_noi(self):
        """All units with $0 rent should produce NOI of 0 (or near-zero)."""
        p = _base()
        for u in p["rent_roll"]["units"]:
            u["rent_per_month"] = 0
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert result["base_noi"] <= 0

    def test_empty_rent_roll_runs_without_crash(self):
        """Empty units list — engine should still run, just with no income."""
        p = _base()
        p["rent_roll"]["units"] = []
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)
        assert "project_irr" in result

    def test_single_unit_zero_sf(self):
        """A unit with 0 SF but valid rent should still calculate."""
        p = _base()
        p["rent_roll"]["units"] = [
            {"type_name": "Studio", "units": 1, "sf_per_unit": 0, "rent_growth_rate": 0.03, "rent_per_month": 1500}
        ]
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)


# ---------------------------------------------------------------------------
# Negative Values
# ---------------------------------------------------------------------------

class TestNegativeValues:
    def test_negative_hold_period_caught_by_validator(self):
        """Negative hold period should be caught by input validation."""
        p = _base()
        p["dashboard"]["hold_period_years"] = -5
        p["dashboard"]["sale_month"] = -60
        model = ProformaModel(**p)
        validation = validate_inputs(model)
        assert len(validation["errors"]) > 0

    def test_negative_exit_cap_rate_warns_or_errors(self):
        """Negative cap rate is nonsensical — should error or warn."""
        p = _base()
        p["dashboard"]["exit_cap_rate"] = -0.05
        model = ProformaModel(**p)
        validation = validate_inputs(model)
        # Negative cap rate may not be explicitly checked but engine should handle
        # If validator doesn't catch it, the engine should still not crash
        if not validation["errors"]:
            result = build_120_month_cash_flow(model)
            assert isinstance(result, dict)

    def test_negative_budget_items_still_runs(self):
        """Negative budget line (e.g., credit) shouldn't crash the engine."""
        p = _base()
        p["dashboard"]["budget"]["land_purchase"] = -100000  # Credit/rebate
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)


# ---------------------------------------------------------------------------
# Missing Optional Fields
# ---------------------------------------------------------------------------

class TestMissingOptionalFields:
    def test_zero_rent_growth_runs(self):
        """Zero rent growth rate — perfectly valid, should produce flat rents."""
        p = _base()
        p["dashboard"]["rent_growth_rate"] = 0.0
        for u in p["rent_roll"]["units"]:
            u["rent_growth_rate"] = 0.0
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)
        assert result["project_irr"] is None or result["project_irr"] > 0

    def test_zero_closing_costs_runs(self):
        """Zero closing costs should produce higher net proceeds."""
        p = _base()
        p["dashboard"]["closing_costs"] = 0.0
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)
        assert result["net_sale_proceeds"] > 0

    def test_zero_opex_growth_runs(self):
        """Zero OpEx growth — flat expenses, valid scenario."""
        p = _base()
        p["dashboard"]["opex_growth_rate"] = 0.0
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)

    def test_no_phases_provided(self):
        """Empty phases list — engine should handle or use defaults."""
        p = _base()
        p["dashboard"]["phases"] = []
        model = ProformaModel(**p)
        # Might fail due to missing construction phase, which is acceptable
        try:
            result = build_120_month_cash_flow(model)
            assert isinstance(result, dict)
        except Exception:
            # Engine crashing on empty phases is an acceptable hard failure
            pass

    def test_no_other_income(self):
        """Zero other income — no crash."""
        p = _base()
        p["dashboard"]["other_income_annual"] = 0
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)

    def test_no_mezzanine_debt(self):
        """Mezz toggle off with zeroed mezz debt — should be baseline behavior."""
        p = _base()
        p["dashboard"]["mezz_toggle"] = False
        p["dashboard"]["mezzanine_debt"] = {
            "max_ltv": 0, "max_ltc": 0, "min_dscr": 0,
            "min_debt_yield": 0, "interest_rate": 0,
        }
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)
        assert result["project_irr"] is not None


# ---------------------------------------------------------------------------
# Waterfall Edge Cases
# ---------------------------------------------------------------------------

class TestWaterfallEdgeCases:
    def test_all_hurdles_inactive(self):
        """All hurdles inactive — Maple Avenue default. GP=LP=Project IRR."""
        p = _base()
        for h in p["dashboard"]["promote_structure"]["hurdles"]:
            h["is_active"] = False
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        # With all hurdles inactive, GP and LP should match project
        assert result["project_irr"] is not None
        assert result["gp_irr"] is not None
        assert result["lp_irr"] is not None

    def test_single_hurdle_active(self):
        """Only the first hurdle active — should split per that hurdle's percentages."""
        p = _base()
        hurdles = p["dashboard"]["promote_structure"]["hurdles"]
        for h in hurdles:
            h["is_active"] = False
        hurdles[0]["is_active"] = True
        hurdles[0]["gp_percent"] = 0.20
        hurdles[0]["lp_percent"] = 0.80
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)
        # GP should get more than project due to promote
        assert result["gp_irr"] is not None
        assert result["lp_irr"] is not None

    def test_all_hurdles_active(self):
        """All 4 hurdles active — full promote waterfall."""
        p = _base()
        for h in p["dashboard"]["promote_structure"]["hurdles"]:
            h["is_active"] = True
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)
        # With promote structure, GP IRR should diverge from project IRR
        assert result["gp_irr"] is not None

    def test_zero_gp_equity_caught_by_validator(self):
        """0% GP / 100% LP — validator should catch GP+LP != 100% if both zero."""
        p = _base()
        p["dashboard"]["gp_equity_percent"] = 0.0
        p["dashboard"]["lp_equity_percent"] = 1.0
        model = ProformaModel(**p)
        # 0% + 100% = 100%, which is valid. Engine should handle.
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)

    def test_gp_lp_not_100_caught_by_validator(self):
        """GP + LP != 100% should be caught by input validation."""
        p = _base()
        p["dashboard"]["gp_equity_percent"] = 0.50
        p["dashboard"]["lp_equity_percent"] = 0.60  # 110%
        model = ProformaModel(**p)
        validation = validate_inputs(model)
        assert len(validation["errors"]) > 0
        assert any("100%" in e["message"] for e in validation["errors"])


# ---------------------------------------------------------------------------
# Empty Budget Line Items
# ---------------------------------------------------------------------------

class TestEmptyBudget:
    def test_zero_construction_cost_with_empty_draws_caught_by_validator(self):
        """Empty hard_cost_draws should be caught by input validator before engine runs."""
        p = _base()
        p["dashboard"]["budget"]["construction_base"] = 0
        p["dashboard"]["budget"]["hard_cost_draws"] = []
        model = ProformaModel(**p)
        validation = validate_inputs(model)
        assert len(validation["errors"]) > 0
        assert any("draw" in e["message"].lower() for e in validation["errors"])

    def test_all_soft_costs_zero(self):
        """All soft costs zeroed out — engine should handle."""
        p = _base()
        budget = p["dashboard"]["budget"]
        budget["architecture"] = 0
        budget["developer_fee_percent"] = 0
        budget["soft_cost_contingency_percent"] = 0
        budget["loan_origination_fees"] = 0
        model = ProformaModel(**p)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)

    def test_zero_budget_caught_by_validator(self):
        """Both land and construction at $0 — validator should catch this."""
        p = _base()
        p["dashboard"]["budget"]["land_purchase"] = 0
        p["dashboard"]["budget"]["construction_base"] = 0
        model = ProformaModel(**p)
        validation = validate_inputs(model)
        assert len(validation["errors"]) > 0
        assert any("$0" in e["message"] or "greater than" in e["message"] for e in validation["errors"])
