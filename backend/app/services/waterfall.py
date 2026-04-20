"""
N-Tier IRR-Based Waterfall Distribution Module

European-style (whole-deal) waterfall that distributes profits through
IRR-hurdle tiers. Each tier is filled sequentially by binary-searching
for the dollar amount that brings the LP's XIRR to the tier's hurdle.

Standalone module — no integration with the existing orchestrator yet.
"""

import datetime
import logging
from typing import List, Optional, Tuple

import pyxirr
from pydantic import BaseModel, model_validator

from app.services.returns import calculate_xirr, calculate_equity_multiple

logger = logging.getLogger(__name__)


# ── Models ──────────────────────────────────────────────────────────────

class WaterfallTier(BaseModel):
    irr_hurdle: float        # e.g. 0.08 for 8%
    gp_promote_pct: float    # GP promote at this tier (0.0 to 1.0)


class WaterfallConfig(BaseModel):
    tiers: List[WaterfallTier]
    gp_equity_share: float
    lp_equity_share: float
    gp_catchup: bool = False
    residual_gp_promote_pct: float = 0.50

    @model_validator(mode="after")
    def validate_config(self):
        if abs(self.gp_equity_share + self.lp_equity_share - 1.0) > 1e-9:
            raise ValueError("gp_equity_share + lp_equity_share must equal 1.0")
        if len(self.tiers) < 1:
            raise ValueError("At least 1 tier is required")
        if len(self.tiers) > 6:
            raise ValueError("Maximum 6 tiers allowed")
        # Sort tiers ascending by hurdle
        self.tiers = sorted(self.tiers, key=lambda t: t.irr_hurdle)
        # Validate ascending and no duplicates
        for i in range(1, len(self.tiers)):
            if self.tiers[i].irr_hurdle <= self.tiers[i - 1].irr_hurdle:
                raise ValueError("IRR hurdles must be unique and ascending")
        return self


class WaterfallTierResult(BaseModel):
    tier_number: int
    label: str                              # e.g. "Pref (8%)" or "Residual"
    irr_hurdle: Optional[float] = None
    gp_promote_pct: float
    gp_distribution_pct: float
    lp_distribution_pct: float
    total_distributed: float
    gp_amount: float
    lp_amount: float


class WaterfallResult(BaseModel):
    tiers: List[WaterfallTierResult]
    gp_total: float
    lp_total: float
    total_distributed: float
    gp_irr: Optional[float] = None
    lp_irr: Optional[float] = None
    gp_equity_multiple: float
    lp_equity_multiple: float
    gp_catchup_amount: float = 0.0
    # LP total contributions (positive number). Needed by downstream consumers —
    # notably the Excel export, which must derive `tier1_lp_profit =
    # lp_dist - lp_contributions` to evaluate the catchup formula natively.
    lp_total_contributions: float = 0.0


# ── Helpers ─────────────────────────────────────────────────────────────

def _effective_distribution_pcts(
    gp_promote_pct: float,
    gp_equity_share: float,
) -> Tuple[float, float]:
    """
    GP dist % = promote + (gp_equity_share * (1 - promote))
    At 0% promote this reduces to pari passu (equity ownership).
    """
    gp_pct = gp_promote_pct + (gp_equity_share * (1.0 - gp_promote_pct))
    lp_pct = 1.0 - gp_pct
    return gp_pct, lp_pct


def _calculate_catchup(
    lp_pref_amount: float,
    gp_promote_pct: float,
) -> float:
    """
    GP catch-up amount after LP pref.
    Formula: catchup = lp_pref / (1 - promote) * promote
    """
    if gp_promote_pct <= 0 or gp_promote_pct >= 1.0:
        return 0.0
    return lp_pref_amount / (1.0 - gp_promote_pct) * gp_promote_pct


def _solve_tier_fill(
    lp_cf_so_far: List[float],
    lp_dates_so_far: List[datetime.date],
    exit_date: datetime.date,
    target_irr: float,
    lp_dist_pct: float,
    max_available: float,
    max_iterations: int = 100,
    tolerance: float = 1.0,  # $1 tolerance
) -> float:
    """
    Binary search for the total cash amount X such that distributing
    X * lp_dist_pct to the LP produces exactly target_irr.

    Returns: total tier allocation (GP + LP combined).
    Returns max_available if the hurdle can't be met with available cash.
    """
    if max_available <= 0:
        return 0.0

    # Check: does giving ALL available cash still not meet the hurdle?
    test_lp = lp_cf_so_far + [max_available * lp_dist_pct]
    test_dates = lp_dates_so_far + [exit_date]
    test_irr = _safe_xirr(test_dates, test_lp)

    if test_irr is None or test_irr < target_irr:
        # Can't meet this hurdle even with everything — tier absorbs all
        return max_available

    # Check: does giving $0 already meet/exceed the hurdle?
    if len(lp_cf_so_far) >= 2:
        current_irr = _safe_xirr(lp_dates_so_far, lp_cf_so_far)
        if current_irr is not None and current_irr >= target_irr:
            return 0.0

    # Binary search
    lo = 0.0
    hi = max_available

    for _ in range(max_iterations):
        mid = (lo + hi) / 2.0
        lp_dist = mid * lp_dist_pct
        test_lp = lp_cf_so_far + [lp_dist]
        test_dates = lp_dates_so_far + [exit_date]
        irr = _safe_xirr(test_dates, test_lp)

        if irr is None:
            # Can't compute — treat as below hurdle, need more cash
            lo = mid
            continue

        if abs(irr - target_irr) < 1e-6:
            return mid
        elif irr < target_irr:
            lo = mid
        else:
            hi = mid

        if hi - lo < tolerance:
            return mid

    return (lo + hi) / 2.0


def _safe_xirr(
    dates: List[datetime.date],
    cashflows: List[float],
) -> Optional[float]:
    """XIRR wrapper that handles edge cases gracefully."""
    if len(dates) < 2 or len(cashflows) < 2:
        return None
    has_pos = any(cf > 0 for cf in cashflows)
    has_neg = any(cf < 0 for cf in cashflows)
    if not (has_pos and has_neg):
        return None
    try:
        result = pyxirr.xirr(dates, cashflows)
        return result
    except Exception:
        return None


# ── Main Entry Point ────────────────────────────────────────────────────

def calculate_waterfall(
    dates: List[datetime.date],
    project_cashflows: List[float],
    config: WaterfallConfig,
) -> WaterfallResult:
    """
    European-style whole-deal waterfall.

    1. Split contributions by equity ownership
    2. Pool all distributions
    3. Fill each tier by binary-searching for the LP XIRR hurdle
    4. Optional GP catchup after Tier 1
    5. Residual above last hurdle
    """
    if len(dates) != len(project_cashflows):
        raise ValueError("dates and project_cashflows must have the same length")

    # ── Step 1: Separate contributions and distributions ────────────
    lp_contributions: List[float] = []
    lp_contrib_dates: List[datetime.date] = []
    gp_contributions: List[float] = []
    gp_contrib_dates: List[datetime.date] = []
    total_distributable = 0.0

    for d, cf in zip(dates, project_cashflows):
        if cf < 0:
            lp_contributions.append(cf * config.lp_equity_share)
            lp_contrib_dates.append(d)
            gp_contributions.append(cf * config.gp_equity_share)
            gp_contrib_dates.append(d)
        elif cf > 0:
            total_distributable += cf

    # Find exit date (last date with positive CF)
    exit_date = dates[-1]
    for i in range(len(project_cashflows) - 1, -1, -1):
        if project_cashflows[i] > 0:
            exit_date = dates[i]
            break

    # ── Step 2: Build LP cash flow series for XIRR testing ──────────
    lp_cf_so_far = list(lp_contributions)
    lp_dates_so_far = list(lp_contrib_dates)

    remaining = total_distributable
    tier_results: List[WaterfallTierResult] = []
    gp_total_dist = 0.0
    lp_total_dist = 0.0
    catchup_amount = 0.0
    tier1_lp_profit = 0.0

    # ── Step 3: Fill tiers sequentially ─────────────────────────────
    for i, tier in enumerate(config.tiers):
        if remaining <= 0:
            break

        gp_pct, lp_pct = _effective_distribution_pcts(
            tier.gp_promote_pct, config.gp_equity_share
        )

        fill = _solve_tier_fill(
            lp_cf_so_far, lp_dates_so_far,
            exit_date, tier.irr_hurdle,
            lp_pct, remaining,
        )

        tier_total = min(fill, remaining)
        lp_amt = tier_total * lp_pct
        gp_amt = tier_total * gp_pct

        # Track Tier 1 LP profit for catchup calc
        if i == 0:
            lp_contrib_total = abs(sum(lp_contributions))
            tier1_lp_profit = max(0.0, lp_amt - lp_contrib_total)

        lp_cf_so_far.append(lp_amt)
        lp_dates_so_far.append(exit_date)

        gp_total_dist += gp_amt
        lp_total_dist += lp_amt
        remaining -= tier_total

        tier_results.append(WaterfallTierResult(
            tier_number=i + 1,
            label=f"Tier {i + 1} ({tier.irr_hurdle:.0%})" if tier.irr_hurdle > 0 else "Pref Return",
            irr_hurdle=tier.irr_hurdle,
            gp_promote_pct=tier.gp_promote_pct,
            gp_distribution_pct=gp_pct,
            lp_distribution_pct=lp_pct,
            total_distributed=tier_total,
            gp_amount=gp_amt,
            lp_amount=lp_amt,
        ))

        # ── Step 4: GP catchup (after Tier 1 only) ─────────────────
        if i == 0 and config.gp_catchup and remaining > 0 and len(config.tiers) > 1:
            next_promote = config.tiers[1].gp_promote_pct
            raw_catchup = _calculate_catchup(tier1_lp_profit, next_promote)
            catchup_actual = min(raw_catchup, remaining)

            if catchup_actual > 0:
                gp_total_dist += catchup_actual
                remaining -= catchup_actual
                catchup_amount = catchup_actual

                tier_results.append(WaterfallTierResult(
                    tier_number=0,  # special marker
                    label="GP Catch-Up",
                    irr_hurdle=None,
                    gp_promote_pct=1.0,
                    gp_distribution_pct=1.0,
                    lp_distribution_pct=0.0,
                    total_distributed=catchup_actual,
                    gp_amount=catchup_actual,
                    lp_amount=0.0,
                ))

    # ── Step 5: Residual tier ───────────────────────────────────────
    if remaining > 0:
        gp_pct, lp_pct = _effective_distribution_pcts(
            config.residual_gp_promote_pct, config.gp_equity_share
        )
        lp_amt = remaining * lp_pct
        gp_amt = remaining * gp_pct

        gp_total_dist += gp_amt
        lp_total_dist += lp_amt

        lp_cf_so_far.append(lp_amt)
        lp_dates_so_far.append(exit_date)

        tier_results.append(WaterfallTierResult(
            tier_number=len(config.tiers) + 1,
            label="Residual",
            irr_hurdle=None,
            gp_promote_pct=config.residual_gp_promote_pct,
            gp_distribution_pct=gp_pct,
            lp_distribution_pct=lp_pct,
            total_distributed=remaining,
            gp_amount=gp_amt,
            lp_amount=lp_amt,
        ))

    # ── Step 6: Compute final GP/LP IRRs and equity multiples ──────
    # Build full GP cash flow series
    gp_cf = list(gp_contributions) + [gp_total_dist]
    gp_dates = list(gp_contrib_dates) + [exit_date]

    # LP already built up in lp_cf_so_far / lp_dates_so_far

    gp_irr = calculate_xirr(gp_dates, gp_cf)
    lp_irr = calculate_xirr(lp_dates_so_far, lp_cf_so_far)

    gp_em = calculate_equity_multiple(gp_cf)
    lp_em = calculate_equity_multiple(lp_cf_so_far)

    return WaterfallResult(
        tiers=tier_results,
        gp_total=gp_total_dist,
        lp_total=lp_total_dist,
        total_distributed=gp_total_dist + lp_total_dist,
        gp_irr=gp_irr,
        lp_irr=lp_irr,
        gp_equity_multiple=gp_em,
        lp_equity_multiple=lp_em,
        gp_catchup_amount=catchup_amount,
        lp_total_contributions=abs(sum(lp_contributions)),
    )


# ── Equity CF Builders for Non-Orchestrator Engines ─────────────────────

def build_refi_equity_cf(
    refi_result: dict,
) -> Tuple[List[datetime.date], List[float]]:
    """
    Build synthetic equity cash flow from refinance engine output.
    - Month 0: negative equity (property_value - loan_amount)
    - Years 1-N: annual CFADS as lump at year-end
    - Final year: add balloon payment as recovery
    """
    loan = refi_result["loan_sizing"]
    projection = refi_result["projection"]

    equity_invested = loan["property_value"] - loan["final_loan"]
    start_date = datetime.date.today()

    dates = [start_date]
    cfs = [-equity_invested]

    for yr in projection["years"]:
        yr_date = datetime.date(start_date.year + yr["year"], start_date.month, start_date.day)
        cf = yr["cfads"]
        # Add balloon in the last year
        if yr["year"] == len(projection["years"]):
            cf += projection["balloon_payment"]
        dates.append(yr_date)
        cfs.append(cf)

    return dates, cfs


def build_fixflip_equity_cf(
    ff_result: dict,
) -> Tuple[List[datetime.date], List[float]]:
    """
    Extract equity cash flow from fix-flip engine output.
    Uses the pre-built equity_cash_flow array + timing dates.
    """
    equity_cf = ff_result["equity_cash_flow"]
    timing = ff_result["timing"]

    try:
        start_str = ff_result.get("property_info", {}).get("start_date", "")
        start_date = datetime.date.fromisoformat(start_str[:10]) if start_str else datetime.date.today()
    except (ValueError, TypeError):
        start_date = datetime.date.today()

    dates = []
    cfs = []
    for m, cf in enumerate(equity_cf):
        if cf != 0.0:
            d = start_date + datetime.timedelta(days=m * 30)
            dates.append(d)
            cfs.append(cf)

    return dates, cfs
