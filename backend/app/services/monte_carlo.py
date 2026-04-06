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
from app.models.proforma import ProformaModel, DealType
from app.services.orchestrator import build_120_month_cash_flow
from app.services.refinance_engine import build_refinance_proforma
from app.services.fix_and_flip_engine import build_fix_and_flip_proforma

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Field mapping — how each range variable maps to proforma dict keys
# ---------------------------------------------------------------------------

def _apply_overrides(proforma: dict, samples: Dict[str, float]) -> dict:
    """Apply sampled values to a deep-copied proforma dict. Routes by deal_type."""
    deal_type = proforma.get("deal_type", "ground_up")

    if deal_type in ("ground_up", "value_add"):
        _apply_ground_up(proforma, samples)
    elif deal_type == "refinance":
        _apply_refinance(proforma, samples)
    elif deal_type in ("fix_and_flip", "fix_flip"):
        _apply_fix_flip(proforma, samples)

    return proforma


def _apply_ground_up(proforma: dict, samples: Dict[str, float]) -> None:
    db = proforma["dashboard"]
    if "exit_cap_rate" in samples:
        db["exit_cap_rate"] = samples["exit_cap_rate"]
    if "vacancy_rate" in samples:
        db["vacancy_rate"] = samples["vacancy_rate"]
    if "interest_rate" in samples:
        rate = samples["interest_rate"]
        if "construction_debt" in db:
            db["construction_debt"]["interest_rate"] = rate
        if "permanent_debt" in db:
            db["permanent_debt"]["interest_rate"] = rate
    if "rent_growth" in samples:
        db["rent_growth_rate"] = samples["rent_growth"]
    if "cost_overrun" in samples:
        if "budget" in db and "construction_base" in db["budget"]:
            original_base = db["budget"]["construction_base"]
            db["budget"]["construction_base"] = original_base * (1 + samples["cost_overrun"])
    if "opex_growth" in samples:
        db["opex_growth_rate"] = samples["opex_growth"]


def _apply_refinance(proforma: dict, samples: Dict[str, float]) -> None:
    refi = proforma.get("refinance", {})
    if "exit_cap_rate" in samples:
        if "loan_assumptions" in refi:
            refi["loan_assumptions"]["cap_rate"] = samples["exit_cap_rate"]
    if "vacancy_rate" in samples:
        # Vacancy rates are at refinance root level, not nested
        refi["residential_vacancy_rate"] = samples["vacancy_rate"]
        refi["commercial_vacancy_rate"] = samples["vacancy_rate"]
        refi["other_income_vacancy_rate"] = samples["vacancy_rate"]
    if "interest_rate" in samples:
        if "loan_assumptions" in refi:
            refi["loan_assumptions"]["interest_rate"] = samples["interest_rate"]
    if "rent_growth" in samples:
        rate = samples["rent_growth"]
        if "growth_rates" in refi:
            refi["growth_rates"]["residential_rent_growth"] = [rate] * 5
            refi["growth_rates"]["commercial_rent_growth"] = [rate] * 5
    if "opex_growth" in samples:
        rate = samples["opex_growth"]
        if "growth_rates" in refi:
            refi["growth_rates"]["expense_inflation"] = [rate] * 5


def _apply_fix_flip(proforma: dict, samples: Dict[str, float]) -> None:
    ff = proforma.get("fix_and_flip", {})
    if "interest_rate" in samples:
        if "financing" in ff:
            ff["financing"]["interest_rate"] = samples["interest_rate"]
    if "cost_overrun" in samples:
        for item in ff.get("budget_items", []):
            item["total"] = item["total"] * (1 + samples["cost_overrun"])
    if "rent_growth" in samples:
        # For fix-flip, "rent_growth" = ARV growth — adjust arv_per_sf
        if "arv_per_sf" in ff:
            ff["arv_per_sf"] = ff["arv_per_sf"] * (1 + samples["rent_growth"])


def _run_single(proforma: dict) -> Tuple[Optional[float], Optional[float]]:
    """Run the engine once, return (project_irr, project_em). Returns (None, None) on failure."""
    try:
        model = ProformaModel(**proforma)

        # Thread model_settings to sub-engines
        if model.model_settings is not None:
            if model.refinance is not None and model.refinance.model_settings is None:
                model.refinance.model_settings = model.model_settings
            if model.fix_and_flip is not None and model.fix_and_flip.model_settings is None:
                model.fix_and_flip.model_settings = model.model_settings

        # Route to correct engine by deal type
        if model.deal_type == DealType.refinance:
            result = build_refinance_proforma(model.refinance)
            # Refinance returns NOI-based metrics, not IRR — derive EM from DSCR
            noi = result.get("pnl", {}).get("noi", 0)
            loan = result.get("loan_sizing", {}).get("final_loan", 0)
            dscr = result.get("loan_sizing", {}).get("actual_dscr")
            # For refinance, use DSCR as a proxy metric and return (dscr, loan/noi ratio)
            return dscr, (loan / noi if noi > 0 else None)
        elif model.deal_type == DealType.fix_and_flip:
            result = build_fix_and_flip_proforma(model.fix_and_flip)
            irr = result.get("returns", {}).get("levered_irr")
            em = result.get("returns", {}).get("equity_multiple")
            return irr, em
        else:
            # ground_up and value_add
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
    counts = [0] * num_bins
    for v in irr_values:
        idx = int((v - lo) / width)
        idx = min(idx, num_bins - 1)  # clamp max value into last bin
        counts[idx] += 1

    bins: List[HistogramBin] = []
    for i in range(num_bins):
        bin_start = lo + i * width
        bin_end = lo + (i + 1) * width
        bins.append(HistogramBin(
            bin_start=round(bin_start, 4),
            bin_end=round(bin_end, 4),
            count=counts[i],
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
    from app.models.monte_carlo import RANGES_BY_DEAL_TYPE

    deal_type = proforma.get("deal_type", "ground_up")
    allowed = RANGES_BY_DEAL_TYPE.get(deal_type, RANGES_BY_DEAL_TYPE["ground_up"])

    # Filter to only ranges valid for this deal type
    active_ranges = {k: v for k, v in request.ranges.items() if k in allowed}

    # Pre-flight: run engine once with midpoint values to catch bad deal data early
    preflight = copy.deepcopy(proforma)
    midpoints = {k: (r.min + r.max) / 2 for k, r in active_ranges.items()}
    _apply_overrides(preflight, midpoints)
    test_irr, test_em = _run_single(preflight)
    if test_irr is None or test_em is None:
        raise ValueError(
            "This deal's inputs produce invalid results. "
            "Please check your deal numbers (rent roll, expenses, loan terms) "
            "before running simulations."
        )

    irr_results: List[float] = []
    em_results: List[float] = []
    failures = 0

    for _ in range(request.simulations):
        p = copy.deepcopy(proforma)

        # Sample each variable uniformly within its range
        samples = {}
        for var_name, rng in active_ranges.items():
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

    # Sensitivity analysis (only on active ranges)
    sens_var, sens_delta = _run_sensitivity(proforma, active_ranges)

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
