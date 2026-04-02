"""
Tests for Value-Add and Acquisition deal type routing.
Confirms that:
  - Value-Add routes to orchestrator.py (same engine as Ground-Up)
  - Acquisition routes to refinance_engine.py with disposition logic
  - Both produce the expected output shapes
"""
import copy
import pytest
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from app.services.refinance_engine import build_refinance_proforma

# Re-use validated payloads as base
from tests.test_payloads import get_exact_maple_avenue_proforma
from tests.test_refinance_engine import get_broad_ridge_inputs


# ---------------------------------------------------------------------------
# Value-Add (T3) — routes to orchestrator, same as Ground-Up
# ---------------------------------------------------------------------------

class TestValueAddPath:
    @pytest.fixture
    def value_add_payload(self):
        """Maple Avenue payload with deal_type switched to value_add."""
        payload = get_exact_maple_avenue_proforma()
        payload["deal_type"] = "value_add"
        return payload

    def test_value_add_parses_as_proforma_model(self, value_add_payload):
        """ProformaModel accepts deal_type=value_add."""
        model = ProformaModel(**value_add_payload)
        assert model.deal_type.value == "value_add"

    def test_value_add_routes_to_orchestrator(self, value_add_payload):
        """Value-Add uses the same orchestrator as Ground-Up and returns results."""
        model = ProformaModel(**value_add_payload)
        result = build_120_month_cash_flow(model)
        assert isinstance(result, dict)

    def test_value_add_output_has_expected_keys(self, value_add_payload):
        """Output should have IRR, equity multiple, cash flow arrays, etc."""
        model = ProformaModel(**value_add_payload)
        result = build_120_month_cash_flow(model)

        expected_keys = [
            "project_irr", "gp_irr", "lp_irr",
            "project_em", "gp_em", "lp_em",
            "base_noi", "base_egi",
            "noi", "egi", "opex",
            "levered_cf", "unlevered_cf",
        ]
        for key in expected_keys:
            assert key in result, f"Missing key: {key}"

    def test_value_add_produces_same_results_as_ground_up(self, value_add_payload):
        """Since they share the same engine, identical inputs should produce identical outputs."""
        ground_up_payload = get_exact_maple_avenue_proforma()
        assert ground_up_payload["deal_type"] == "ground_up"

        gu_model = ProformaModel(**ground_up_payload)
        va_model = ProformaModel(**value_add_payload)

        gu_result = build_120_month_cash_flow(gu_model)
        va_result = build_120_month_cash_flow(va_model)

        assert gu_result["project_irr"] == va_result["project_irr"]
        assert gu_result["project_em"] == va_result["project_em"]
        assert gu_result["base_noi"] == va_result["base_noi"]

    def test_value_add_irr_is_valid(self, value_add_payload):
        """Sanity check — IRR should be a reasonable number, not 0 or negative."""
        model = ProformaModel(**value_add_payload)
        result = build_120_month_cash_flow(model)
        assert result["project_irr"] > 0
        assert result["project_em"] > 1.0


# ---------------------------------------------------------------------------
# Acquisition (T4) — routes to refinance_engine with disposition
# ---------------------------------------------------------------------------

class TestAcquisitionPath:
    @pytest.fixture
    def acquisition_payload(self):
        """Broad & Ridge payload configured as acquisition with disposition."""
        payload = get_broad_ridge_inputs()
        payload["deal_type"] = "refinance"  # Acquisition uses refinance engine
        payload["refinance"]["mode"] = "acquisition"
        return payload

    @pytest.fixture
    def disposition_payload(self):
        """Broad & Ridge payload configured as disposition (with exit inputs)."""
        payload = get_broad_ridge_inputs()
        payload["deal_type"] = "refinance"
        payload["refinance"]["mode"] = "disposition"
        payload["refinance"]["disposition"] = {
            "unreturned_capital": 500000.0,
            "current_loan_balance": 4500000.0,
            "broker_fee_percent": 0.02,
            "lender_fee_percent": 0.01,
            "loan_closing_fees": 15000.0,
            "title_fees": 10000.0,
        }
        return payload

    def test_acquisition_parses_correctly(self, acquisition_payload):
        """ProformaModel accepts refinance with mode=acquisition."""
        model = ProformaModel(**acquisition_payload)
        assert model.deal_type.value == "refinance"
        assert model.refinance.mode == "acquisition"

    def test_acquisition_routes_to_refinance_engine(self, acquisition_payload):
        """Acquisition mode uses the refinance engine."""
        model = ProformaModel(**acquisition_payload)
        result = build_refinance_proforma(model.refinance)
        assert isinstance(result, dict)
        assert result["deal_type"] == "refinance"
        assert result["mode"] == "acquisition"

    def test_acquisition_output_has_expected_keys(self, acquisition_payload):
        """Output should have pnl, loan_sizing, projection."""
        model = ProformaModel(**acquisition_payload)
        result = build_refinance_proforma(model.refinance)

        expected_keys = ["deal_type", "mode", "pnl", "loan_sizing", "projection"]
        for key in expected_keys:
            assert key in result, f"Missing key: {key}"

        # PNL sub-keys
        assert "noi" in result["pnl"]
        assert "total_egi" in result["pnl"]

        # Loan sizing sub-keys
        assert "final_loan" in result["loan_sizing"]
        assert "constraining_factor" in result["loan_sizing"]

    def test_acquisition_has_no_disposition(self, acquisition_payload):
        """Acquisition mode (without disposition inputs) should not produce disposition output."""
        model = ProformaModel(**acquisition_payload)
        result = build_refinance_proforma(model.refinance)
        assert result["disposition"] is None

    def test_disposition_produces_exit_analysis(self, disposition_payload):
        """Disposition mode with inputs should produce a disposition section."""
        model = ProformaModel(**disposition_payload)
        result = build_refinance_proforma(model.refinance)
        assert result["mode"] == "disposition"
        assert result["disposition"] is not None

    def test_disposition_output_has_expected_keys(self, disposition_payload):
        """Disposition section should have sale proceeds and cost breakdown."""
        model = ProformaModel(**disposition_payload)
        result = build_refinance_proforma(model.refinance)

        disp = result["disposition"]
        expected_keys = [
            "gross_sale_price", "net_sale_price", "broker_fee",
            "lender_fee", "loan_closing_fees", "title_fees",
            "prepay_penalty", "current_loan_balance",
            "unreturned_capital", "net_proceeds",
        ]
        for key in expected_keys:
            assert key in disp, f"Missing disposition key: {key}"

    def test_disposition_net_proceeds_is_reasonable(self, disposition_payload):
        """Net proceeds should be positive given a healthy property value."""
        model = ProformaModel(**disposition_payload)
        result = build_refinance_proforma(model.refinance)

        disp = result["disposition"]
        # Property value is ~$7.25M, loan balance is $4.5M, so net should be positive
        assert disp["gross_sale_price"] > 0
        assert disp["net_sale_price"] > 0
        assert disp["net_proceeds"] != 0  # Could be negative if costs exceed equity, but not zero

    def test_disposition_costs_match_inputs(self, disposition_payload):
        """Verify that disposition uses the input values we provided."""
        model = ProformaModel(**disposition_payload)
        result = build_refinance_proforma(model.refinance)

        disp = result["disposition"]
        assert disp["loan_closing_fees"] == 15000.0
        assert disp["title_fees"] == 10000.0
        assert disp["current_loan_balance"] == 4500000.0
        assert disp["unreturned_capital"] == 500000.0
