"""
Monte Carlo simulation service — runs the engine N times with randomized inputs,
computes percentile distributions, histogram, and one-at-a-time sensitivity.
"""

import copy
import logging
import math
import random
from typing import Dict, List, Optional, Tuple

from app.models.monte_carlo import (
    MonteCarloRequest, MonteCarloResponse,
    PercentileStats, HistogramBin,
)
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Field mapping — how each range variable maps to proforma dict keys
# ---------------------------------------------------------------------------

def _apply_overrides(proforma: dict, samples: Dict[str, float]) -> dict:
    """Apply sampled values to a deep-copied proforma dict. Returns the mutated copy."""
    db = proforma["dashboard"]

    if "exit_cap_rate" in samples:
        db["exit_cap_rate"] = samples["exit_cap_rate"]

    if "vacancy_rate" in samples:
        db["vacancy_rate"] = samples["vacancy_rate"]

    if "interest_rate" in samples:
        rate = samples["interest_rate"]
        db["construction_debt"]["interest_rate"] = rate
        db["permanent_debt"]["interest_rate"] = rate

    if "rent_growth" in samples:
        db["rent_growth_rate"] = samples["rent_growth"]

    if "cost_overrun" in samples:
        original_base = db["budget"]["construction_base"]
        db["budget"]["construction_base"] = original_base * (1 + samples["cost_overrun"])

    if "opex_growth" in samples:
        db["opex_growth_rate"] = samples["opex_growth"]

    return proforma


def _run_single(proforma: dict) -> Tuple[Optional[float], Optional[float]]:
    """Run the engine once, return (project_irr, project_em). Returns (None, None) on failure."""
    try:
        model = ProformaModel(**proforma)
        result = build_120_month_cash_flow(model)
        return result.get("project_irr"), result.get("project_em")
    except Exception as e:
        logger.debug(f"Monte Carlo single run failed: {e}")
        return None, None


# ---------------------------------------------------------------------------
# Percentile and histogram helpers
# ---------------------------------------------------------------------------

def _percentile(sorted_vals: List[float], p: float) -> float:
    """Return the p-th percentile (0-1) from a pre-sorted list."""
    idx = int(len(sorted_vals) * p)
    idx = min(idx, len(sorted_vals) - 1)
    return round(sorted_vals[idx], 6)


def _build_percentiles(sorted_vals: List[float]) -> PercentileStats:
    return PercentileStats(
        p5=_percentile(sorted_vals, 0.05),
        p25=_percentile(sorted_vals, 0.25),
        median=_percentile(sorted_vals, 0.50),
        p75=_percentile(sorted_vals, 0.75),
        p95=_percentile(sorted_vals, 0.95),
    )


def _build_histogram(irr_values: List[float], num_bins: int = 0) -> List[HistogramBin]:
    """Build histogram bins from IRR values."""
    if not irr_values:
        return []

    if num_bins <= 0:
        # Sturges' rule, capped
        num_bins = min(30, max(10, math.ceil(1 + 3.322 * math.log10(len(irr_values)))))

    lo, hi = min(irr_values), max(irr_values)
    if lo == hi:
        return [HistogramBin(bin_start=round(lo, 4), bin_end=round(hi, 4), count=len(irr_values))]

    width = (hi - lo) / num_bins
    bins: List[HistogramBin] = []
    for i in range(num_bins):
        bin_start = lo + i * width
        bin_end = lo + (i + 1) * width
        count = sum(1 for v in irr_values if bin_start <= v < bin_end)
        # Last bin is inclusive on the right
        if i == num_bins - 1:
            count = sum(1 for v in irr_values if bin_start <= v <= bin_end)
        bins.append(HistogramBin(
            bin_start=round(bin_start, 4),
            bin_end=round(bin_end, 4),
            count=count,
        ))
    return bins


# ---------------------------------------------------------------------------
# Sensitivity analysis — one-at-a-time
# ---------------------------------------------------------------------------

def _run_sensitivity(
    proforma: dict,
    ranges: Dict[str, "MonteCarloRange"],
) -> Tuple[str, float]:
    """
    Hold all variables at midpoint, vary each one individually min→max.
    Returns (most_sensitive_variable, irr_delta).
    """
    from app.models.monte_carlo import MonteCarloRange  # noqa: avoid circular at module level

    # Compute midpoints
    midpoints = {k: (r.min + r.max) / 2 for k, r in ranges.items()}

    best_var = ""
    best_delta = 0.0

    for var_name, rng in ranges.items():
        # Run at min
        p_min = copy.deepcopy(proforma)
        samples_min = {**midpoints, var_name: rng.min}
        _apply_overrides(p_min, samples_min)
        irr_min, _ = _run_single(p_min)

        # Run at max
        p_max = copy.deepcopy(proforma)
        samples_max = {**midpoints, var_name: rng.max}
        _apply_overrides(p_max, samples_max)
        irr_max, _ = _run_single(p_max)

        if irr_min is not None and irr_max is not None:
            delta = abs(irr_max - irr_min)
            if delta > best_delta:
                best_delta = delta
                best_var = var_name

    return best_var, round(best_delta, 6)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def run_monte_carlo(proforma: dict, request: MonteCarloRequest) -> dict:
    """Run N simulations with randomized inputs, return distribution statistics."""
    irr_results: List[float] = []
    em_results: List[float] = []
    failures = 0

    for _ in range(request.simulations):
        p = copy.deepcopy(proforma)

        # Sample each variable uniformly within its range
        samples = {}
        for var_name, rng in request.ranges.items():
            samples[var_name] = random.uniform(rng.min, rng.max)

        _apply_overrides(p, samples)
        irr, em = _run_single(p)

        if irr is not None and em is not None:
            irr_results.append(irr)
            em_results.append(em)
        else:
            failures += 1

    # Check failure rate
    total = request.simulations
    if failures > total * 0.2:
        raise ValueError(
            f"Too many simulation failures: {failures}/{total} "
            f"({failures / total:.0%}). Check your input ranges."
        )

    if not irr_results:
        raise ValueError("All simulations failed. Check your input ranges.")

    # Sort for percentile calculation
    sorted_irr = sorted(irr_results)
    sorted_em = sorted(em_results)

    # Probability above target
    above = sum(1 for v in irr_results if v > request.target_irr)
    prob_above = round(above / len(irr_results), 4)

    # Sensitivity analysis
    sens_var, sens_delta = _run_sensitivity(proforma, request.ranges)

    return MonteCarloResponse(
        simulations_run=len(irr_results),
        irr=_build_percentiles(sorted_irr),
        equity_multiple=_build_percentiles(sorted_em),
        probability_above_target=prob_above,
        target_irr=request.target_irr,
        most_sensitive_variable=sens_var,
        sensitivity_delta=sens_delta,
        histogram=_build_histogram(irr_results),
    ).model_dump()
