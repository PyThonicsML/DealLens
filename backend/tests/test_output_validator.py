"""
Tests for output_validator.py — cross-validation checks on engine output.
"""
import copy
import pytest
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from app.services.output_validator import validate_outputs, flag_unusual_outputs
from tests.test_payloads import get_exact_maple_avenue_proforma
from tests.riverside_payload import p_data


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


# ── Output Flags (Level 2) ──────────────────────────────────────────────

class TestOutputFlagsGroundUp:
    def test_maple_avenue_no_flags(self):
        proforma = ProformaModel(**get_exact_maple_avenue_proforma())
        res = build_120_month_cash_flow(proforma)
        flags = flag_unusual_outputs(res, "ground_up")
        assert flags == [], f"Unexpected flags: {flags}"

    def test_riverside_no_flags(self):
        proforma = ProformaModel(**p_data)
        res = build_120_month_cash_flow(proforma)
        flags = flag_unusual_outputs(res, "ground_up")
        assert flags == [], f"Unexpected flags: {flags}"

    def test_extreme_irr_flagged(self):
        res = {"project_irr": 1.5, "project_em": 2.0, "noi": [], "levered_cf": [], "dscr": []}
        flags = flag_unusual_outputs(res, "ground_up")
        names = [f["name"] for f in flags]
        assert "irr_above_range" in names

    def test_negative_irr_flagged(self):
        res = {"project_irr": -0.6, "project_em": 0.3, "noi": [], "levered_cf": [], "dscr": []}
        flags = flag_unusual_outputs(res, "ground_up")
        names = [f["name"] for f in flags]
        assert "irr_below_range" in names
        assert "em_below_range" in names

    def test_no_positive_cf_flagged(self):
        res = {"project_irr": 0, "project_em": 0, "noi": [], "levered_cf": [-100, -200, -50], "dscr": []}
        flags = flag_unusual_outputs(res, "ground_up")
        names = [f["name"] for f in flags]
        assert "no_positive_cf" in names


class TestOutputFlagsFixAndFlip:
    def test_brooklyn_only_thin_margin(self):
        """Brooklyn flip has 3.3% margin — thin_margin flag is expected and correct."""
        from tests.test_fix_and_flip import get_brooklyn_inputs
        from app.services.fix_and_flip_engine import build_fix_and_flip_proforma
        res = build_fix_and_flip_proforma(get_brooklyn_inputs())
        flags = flag_unusual_outputs(res, "fix_and_flip")
        names = [f["name"] for f in flags]
        assert names == ["thin_margin"], f"Unexpected flags: {flags}"

    def test_negative_profit_flagged(self):
        res = {"returns": {"net_project_profit": -50000, "equity_multiple": 0.8}, "uses": {"total": 500000}}
        flags = flag_unusual_outputs(res, "fix_and_flip")
        names = [f["name"] for f in flags]
        assert "negative_profit" in names
        assert "em_below_1" in names

    def test_thin_margin_flagged(self):
        res = {"returns": {"net_project_profit": 10000, "equity_multiple": 1.02}, "uses": {"total": 500000}}
        flags = flag_unusual_outputs(res, "fix_and_flip")
        names = [f["name"] for f in flags]
        assert "thin_margin" in names


class TestOutputFlagsStructure:
    def test_flag_has_required_fields(self):
        """Flags contain name + detail, detail is factual (no advisory language)."""
        res = {"project_irr": 2.0, "project_em": 6.0, "noi": [], "levered_cf": [], "dscr": []}
        flags = flag_unusual_outputs(res, "ground_up")
        for flag in flags:
            assert "name" in flag
            assert "detail" in flag
            assert isinstance(flag["detail"], str)

    def test_no_advisory_language(self):
        """Flag messages must be factual, never advisory — SEC/regulatory compliance."""
        advisory_phrases = [
            "double-check", "verify", "check your", "review your",
            "should", "recommend", "advise", "consider",
            "thin for", "loses money", "cannot service",
        ]
        # Generate flags from extreme inputs across all deal types
        ground_up_res = {"project_irr": 2.0, "project_em": 6.0, "noi": [100, 100, -50], "levered_cf": [-100, -200], "dscr": [0.8]}
        refi_res = {"loan_sizing": {"actual_dscr": 0.7, "final_loan": 1000000}, "pnl": {"property_value": 500000}, "projection": [{"cfads": -100}]}
        flip_res = {"returns": {"net_project_profit": -10000, "equity_multiple": 0.8}, "uses": {"total": 500000}}

        all_flags = (
            flag_unusual_outputs(ground_up_res, "ground_up")
            + flag_unusual_outputs(refi_res, "refinance")
            + flag_unusual_outputs(flip_res, "fix_and_flip")
        )
        for flag in all_flags:
            detail_lower = flag["detail"].lower()
            for phrase in advisory_phrases:
                assert phrase not in detail_lower, f"Advisory language '{phrase}' found in flag '{flag['name']}': {flag['detail']}"

    def test_unknown_deal_type_returns_empty(self):
        flags = flag_unusual_outputs({}, "unknown_type")
        assert flags == []
