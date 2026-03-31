"""
Tests for output_validator.py — cross-validation checks on engine output.
"""
import copy
import pytest
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from app.services.output_validator import validate_outputs
from tests.test_payloads import get_exact_maple_avenue_proforma
from tests.phoenix_payload import p_data


class TestGroundUpCrossValidation:
    def test_maple_avenue_all_pass(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        res = build_120_month_cash_flow(proforma)
        cv = validate_outputs(res, "ground_up")
        assert cv["passed"] is True, f"Failed checks: {[c for c in cv['checks'] if not c['passed']]}"
        assert len(cv["checks"]) >= 3

    def test_riverside_all_pass(self):
        proforma = ProformaModel(**p_data)
        res = build_120_month_cash_flow(proforma)
        cv = validate_outputs(res, "ground_up")
        assert cv["passed"] is True, f"Failed checks: {[c for c in cv['checks'] if not c['passed']]}"

    def test_sources_equals_uses_check(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        res = build_120_month_cash_flow(proforma)
        cv = validate_outputs(res, "ground_up")
        su_check = next(c for c in cv["checks"] if c["name"] == "sources_equals_uses")
        assert su_check["passed"] is True

    def test_distribution_total_check(self):
        proforma = ProformaModel(**p_data)
        res = build_120_month_cash_flow(proforma)
        cv = validate_outputs(res, "ground_up")
        dist_check = next(c for c in cv["checks"] if c["name"] == "distribution_total")
        assert dist_check["passed"] is True

    def test_monthly_annual_sum_check(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        res = build_120_month_cash_flow(proforma)
        cv = validate_outputs(res, "ground_up")
        ma_check = next(c for c in cv["checks"] if c["name"] == "monthly_annual_sum")
        assert ma_check["passed"] is True


class TestCorruptedOutput:
    def test_corrupted_distribution_detected(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        res = build_120_month_cash_flow(proforma)
        # Corrupt GP distributions
        res["m_gp_dist"][0] = 999999.0
        cv = validate_outputs(res, "ground_up")
        dist_check = next(c for c in cv["checks"] if c["name"] == "distribution_total")
        assert dist_check["passed"] is False
        assert cv["passed"] is False

    def test_corrupted_annual_noi_detected(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        res = build_120_month_cash_flow(proforma)
        # Corrupt annual NOI for year 5
        res["noi"][4] = res["noi"][4] + 50000
        cv = validate_outputs(res, "ground_up")
        ma_check = next(c for c in cv["checks"] if c["name"] == "monthly_annual_sum")
        assert ma_check["passed"] is False
        assert "Year 5" in ma_check["detail"]


class TestFixAndFlipCrossValidation:
    def test_brooklyn_all_pass(self):
        from tests.test_fix_and_flip import get_brooklyn_inputs
        from app.services.fix_and_flip_engine import build_fix_and_flip_proforma
        res = build_fix_and_flip_proforma(get_brooklyn_inputs())
        cv = validate_outputs(res, "fix_and_flip")
        assert cv["passed"] is True, f"Failed checks: {[c for c in cv['checks'] if not c['passed']]}"

    def test_sources_equals_uses(self):
        from tests.test_fix_and_flip import get_brooklyn_inputs
        from app.services.fix_and_flip_engine import build_fix_and_flip_proforma
        res = build_fix_and_flip_proforma(get_brooklyn_inputs())
        cv = validate_outputs(res, "fix_and_flip")
        su_check = next(c for c in cv["checks"] if c["name"] == "sources_equals_uses")
        assert su_check["passed"] is True


class TestCheckStructure:
    def test_check_has_required_fields(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        res = build_120_month_cash_flow(proforma)
        cv = validate_outputs(res, "ground_up")
        for check in cv["checks"]:
            assert "name" in check
            assert "passed" in check
            assert "detail" in check
            assert isinstance(check["passed"], bool)
