"""
Monte Carlo simulation tests — model validation, engine execution, distribution stats.
Uses real Maple Avenue payload with low sim counts to keep tests fast.
"""

import pytest
from pydantic import ValidationError

from app.models.monte_carlo import (
    MonteCarloRequest, MonteCarloRange, MonteCarloResponse,
    PercentileStats, HistogramBin, ALLOWED_RANGE_KEYS,
)
from app.services.monte_carlo import run_monte_carlo
from tests.test_payloads import get_exact_maple_avenue_proforma
from tests.test_refinance_engine import get_broad_ridge_inputs
from tests.test_fix_and_flip import get_brooklyn_inputs


# ---------------------------------------------------------------------------
# Request validation
# ---------------------------------------------------------------------------

class TestMonteCarloRequestValidation:
    def test_min_greater_than_max_rejected(self):
        """min > max should raise ValidationError."""
        with pytest.raises(ValidationError, match="min.*must be <= max"):
            MonteCarloRange(min=0.10, max=0.05)

    def test_min_equals_max_accepted(self):
        """min == max is valid (fixed value, no randomness)."""
        r = MonteCarloRange(min=0.05, max=0.05)
        assert r.min == r.max

    def test_unknown_range_key_rejected(self):
        """Unknown range keys should raise ValidationError."""
        with pytest.raises(ValidationError, match="Unknown range key"):
            MonteCarloRequest(
                simulations=100,
                ranges={"unknown_variable": MonteCarloRange(min=0.01, max=0.05)},
                target_irr=0.08,
            )

    def test_simulations_exceeds_cap(self):
        """simulations > 1000 should be rejected."""
        with pytest.raises(ValidationError):
            MonteCarloRequest(
                simulations=5000,
                ranges={"exit_cap_rate": MonteCarloRange(min=0.04, max=0.07)},
                target_irr=0.08,
            )

    def test_simulations_below_minimum(self):
        """simulations < 100 should be rejected."""
        with pytest.raises(ValidationError):
            MonteCarloRequest(
                simulations=10,
                ranges={"exit_cap_rate": MonteCarloRange(min=0.04, max=0.07)},
                target_irr=0.08,
            )

    def test_valid_request_accepted(self):
        """A valid request with all 6 range keys should parse cleanly."""
        req = MonteCarloRequest(
            simulations=100,
            ranges={
                "exit_cap_rate": MonteCarloRange(min=0.045, max=0.065),
                "vacancy_rate": MonteCarloRange(min=0.03, max=0.08),
                "interest_rate": MonteCarloRange(min=0.06, max=0.085),
                "rent_growth": MonteCarloRange(min=0.01, max=0.04),
                "cost_overrun": MonteCarloRange(min=0.0, max=0.15),
                "opex_growth": MonteCarloRange(min=0.02, max=0.05),
            },
            target_irr=0.08,
        )
        assert req.simulations == 100
        assert len(req.ranges) == 6


# ---------------------------------------------------------------------------
# Engine execution (low sim count for speed)
# ---------------------------------------------------------------------------

class TestMonteCarloExecution:
    @pytest.fixture
    def default_request(self):
        return MonteCarloRequest(
            simulations=100,
            ranges={
                "exit_cap_rate": MonteCarloRange(min=0.045, max=0.065),
                "vacancy_rate": MonteCarloRange(min=0.03, max=0.08),
                "interest_rate": MonteCarloRange(min=0.06, max=0.085),
                "rent_growth": MonteCarloRange(min=0.01, max=0.04),
                "cost_overrun": MonteCarloRange(min=0.0, max=0.15),
                "opex_growth": MonteCarloRange(min=0.02, max=0.05),
            },
            target_irr=0.08,
        )

    def test_returns_correct_structure(self, default_request):
        """Result should have all MonteCarloResponse fields."""
        proforma = get_exact_maple_avenue_proforma()
        result = run_monte_carlo(proforma, default_request)

        assert "simulations_run" in result
        assert "irr" in result
        assert "equity_multiple" in result
        assert "probability_above_target" in result
        assert "target_irr" in result
        assert "most_sensitive_variable" in result
        assert "sensitivity_delta" in result
        assert "histogram" in result

    def test_percentiles_are_ordered(self, default_request):
        """p5 <= p25 <= median <= p75 <= p95 for both IRR and EM."""
        proforma = get_exact_maple_avenue_proforma()
        result = run_monte_carlo(proforma, default_request)

        irr = result["irr"]
        assert irr["p5"] <= irr["p25"] <= irr["median"] <= irr["p75"] <= irr["p95"]

        em = result["equity_multiple"]
        assert em["p5"] <= em["p25"] <= em["median"] <= em["p75"] <= em["p95"]

    def test_probability_in_valid_range(self, default_request):
        """probability_above_target should be between 0 and 1."""
        proforma = get_exact_maple_avenue_proforma()
        result = run_monte_carlo(proforma, default_request)

        assert 0.0 <= result["probability_above_target"] <= 1.0

    def test_sensitivity_returns_valid_variable(self, default_request):
        """most_sensitive_variable should be one of the allowed range keys."""
        proforma = get_exact_maple_avenue_proforma()
        result = run_monte_carlo(proforma, default_request)

        assert result["most_sensitive_variable"] in ALLOWED_RANGE_KEYS
        assert result["sensitivity_delta"] >= 0

    def test_histogram_bins_sum_to_simulations(self, default_request):
        """Histogram bin counts should sum to simulations_run."""
        proforma = get_exact_maple_avenue_proforma()
        result = run_monte_carlo(proforma, default_request)

        total_count = sum(b["count"] for b in result["histogram"])
        assert total_count == result["simulations_run"]

    def test_single_variable_range_works(self):
        """Running with just one variable should work."""
        proforma = get_exact_maple_avenue_proforma()
        req = MonteCarloRequest(
            simulations=100,
            ranges={"exit_cap_rate": MonteCarloRange(min=0.045, max=0.065)},
            target_irr=0.10,
        )
        result = run_monte_carlo(proforma, req)
        assert result["simulations_run"] > 0
        assert result["most_sensitive_variable"] == "exit_cap_rate"


# ---------------------------------------------------------------------------
# Monte Carlo on refinance deals
# ---------------------------------------------------------------------------

class TestMonteCarloRefinance:
    def test_refinance_runs_and_returns_structure(self):
        """Monte Carlo should work on refinance proformas."""
        proforma = get_broad_ridge_inputs()
        req = MonteCarloRequest(
            simulations=100,
            ranges={
                "vacancy_rate": MonteCarloRange(min=0.03, max=0.08),
                "interest_rate": MonteCarloRange(min=0.04, max=0.07),
            },
            target_irr=0.08,
        )
        result = run_monte_carlo(proforma, req)
        assert result["simulations_run"] > 0
        assert "irr" in result
        assert "equity_multiple" in result
        assert "histogram" in result

    def test_refinance_percentiles_ordered(self):
        proforma = get_broad_ridge_inputs()
        req = MonteCarloRequest(
            simulations=100,
            ranges={"interest_rate": MonteCarloRange(min=0.04, max=0.07)},
            target_irr=1.0,
        )
        result = run_monte_carlo(proforma, req)
        irr = result["irr"]
        assert irr["p5"] <= irr["p25"] <= irr["median"] <= irr["p75"] <= irr["p95"]


# ---------------------------------------------------------------------------
# Monte Carlo on fix-and-flip deals
# ---------------------------------------------------------------------------

class TestMonteCarloFixFlip:
    def test_fix_flip_runs_and_returns_structure(self):
        """Monte Carlo should work on fix-and-flip proformas."""
        inputs = get_brooklyn_inputs()
        proforma = {
            "deal_type": "fix_and_flip",
            "fix_and_flip": inputs.model_dump(),
        }
        req = MonteCarloRequest(
            simulations=100,
            ranges={
                "interest_rate": MonteCarloRange(min=0.07, max=0.12),
                "cost_overrun": MonteCarloRange(min=0.0, max=0.10),
            },
            target_irr=0.15,
        )
        result = run_monte_carlo(proforma, req)
        assert result["simulations_run"] > 0
        assert "irr" in result
        assert "histogram" in result

    def test_fix_flip_sensitivity_valid(self):
        inputs = get_brooklyn_inputs()
        proforma = {
            "deal_type": "fix_and_flip",
            "fix_and_flip": inputs.model_dump(),
        }
        req = MonteCarloRequest(
            simulations=100,
            ranges={
                "interest_rate": MonteCarloRange(min=0.07, max=0.12),
                "cost_overrun": MonteCarloRange(min=0.0, max=0.10),
            },
            target_irr=0.15,
        )
        result = run_monte_carlo(proforma, req)
        assert result["most_sensitive_variable"] in ALLOWED_RANGE_KEYS
