"""
Tests for input_validator.py — ensures bad data is caught before reaching the engine.
"""
import copy
import pytest
from app.models.proforma import ProformaModel
from app.services.input_validator import validate_inputs
from tests.test_payloads import get_exact_maple_avenue_proforma
from tests.riverside_payload import p_data


# --- Valid payloads produce zero errors ---

class TestValidPayloads:
    def test_maple_avenue_no_errors(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        result = validate_inputs(proforma)
        assert len(result["errors"]) == 0, f"Unexpected errors: {result['errors']}"

    def test_riverside_no_errors(self):
        proforma = ProformaModel(**p_data)
        result = validate_inputs(proforma)
        assert len(result["errors"]) == 0, f"Unexpected errors: {result['errors']}"


# --- Hard errors (block calculation) ---

class TestHardErrors:
    def test_zero_cap_rate(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["exit_cap_rate"] = 0
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert any(e["field"] == "exit_cap_rate" for e in result["errors"])

    def test_gp_lp_not_100(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["gp_equity_percent"] = 0.50
        data["dashboard"]["lp_equity_percent"] = 0.60  # 110%
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert any(e["field"] == "gp_equity_percent" for e in result["errors"])

    def test_zero_budget(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["budget"]["land_purchase"] = 0
        data["dashboard"]["budget"]["construction_base"] = 0
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert any(e["field"] == "land_purchase" for e in result["errors"])


# --- Warnings (don't block, just flag) ---

class TestWarnings:
    def test_high_vacancy_warning(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["vacancy_rate"] = 0.45
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert len(result["errors"]) == 0, "Should not block"
        assert any(w["field"] == "vacancy_rate" for w in result["warnings"])

    def test_high_cap_rate_warning(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["exit_cap_rate"] = 0.18
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert len(result["errors"]) == 0, "Should not block"
        assert any(w["field"] == "exit_cap_rate" for w in result["warnings"])

    def test_high_rent_growth_warning(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["rent_growth_rate"] = 0.12
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert len(result["errors"]) == 0, "Should not block"
        assert any(w["field"] == "rent_growth_rate" for w in result["warnings"])

    def test_high_ltv_warning(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["construction_debt"]["max_ltv"] = 0.98
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert len(result["errors"]) == 0, "Should not block"
        assert any("ltv" in w["field"].lower() for w in result["warnings"])

    def test_low_dscr_warning(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["construction_debt"]["min_dscr"] = 0.8
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        assert len(result["errors"]) == 0, "Should not block"
        assert any("dscr" in w["field"].lower() for w in result["warnings"])


# --- Error structure ---

class TestErrorStructure:
    def test_error_has_required_fields(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["exit_cap_rate"] = 0
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        err = result["errors"][0]
        assert "field" in err
        assert "value" in err
        assert "message" in err
        assert "section" in err
        assert "level" in err
        assert err["level"] == "error"

    def test_warning_has_required_fields(self):
        data = get_exact_maple_avenue_proforma()
        data["dashboard"]["vacancy_rate"] = 0.45
        proforma = ProformaModel(**data)
        result = validate_inputs(proforma)
        warn = result["warnings"][0]
        assert "field" in warn
        assert "value" in warn
        assert "message" in warn
        assert "section" in warn
        assert "level" in warn
        assert warn["level"] == "warning"
