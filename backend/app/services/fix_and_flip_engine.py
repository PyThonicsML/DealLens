"""
Fix & Flip Engine — Short-term buy-renovate-sell proforma.

Key difference from ground-up: no rental income, no stabilization, no perm loan.
Profit comes entirely from purchase-at-discount → renovate → sell-at-ARV.
Loan draws follow an S-curve; interest accrues on drawn balance only.
"""

import math
import logging
import datetime
from typing import Dict, Any, List

from app.models.proforma import FixAndFlipInputs, DebtSizingMethod, ConstructionDraws
from app.models.engine_output import FixFlipOutput
from app.services.returns import calculate_xirr, calculate_equity_multiple

logger = logging.getLogger(__name__)


def _s_curve_fraction(month: int, total_months: int) -> float:
    """
    S-curve draw fraction for construction loan.
    Exact fractions from the reference Excel model model (Brooklyn reference deal, 24-month hold).
    For other hold periods, we interpolate along the normalized position.

    The Excel S-curve has its midpoint at ~37.5% of hold period and is
    front-loaded relative to a standard logistic curve.
    """
    if total_months <= 0 or month <= 0:
        return 0.0
    if month >= total_months:
        return 1.0

    # Exact Excel fractions at each month for a 24-month hold (from Calculation sheet row 8)
    _EXCEL_FRACTIONS_24 = [
        0.0000, 0.0832, 0.1091, 0.1419, 0.1824, 0.2315, 0.2891,
        0.3543, 0.4256, 0.5000, 0.5744, 0.6457, 0.7109, 0.7685,
        0.8176, 0.8581, 0.8909, 0.9168, 0.9370, 0.9526, 0.9644,
        0.9734, 0.9802, 0.9852, 0.9890
    ]

    # Normalize month position to [0,1] and interpolate
    t = month / total_months
    # Map t to the 24-month reference fractions via linear interpolation
    idx_float = t * 24.0
    idx_low = int(idx_float)
    idx_high = min(idx_low + 1, 24)
    frac_between = idx_float - idx_low

    if idx_low >= 24:
        return _EXCEL_FRACTIONS_24[24]

    return _EXCEL_FRACTIONS_24[idx_low] + frac_between * (
        _EXCEL_FRACTIONS_24[idx_high] - _EXCEL_FRACTIONS_24[idx_low]
    )


def _spread_budget_item(total: float, start_month: int, end_month: int, hold_months: int) -> List[float]:
    """Spread a budget item evenly across start_month to end_month (inclusive)."""
    monthly = [0.0] * (hold_months + 1)
    if total <= 0:
        return monthly
    span = end_month - start_month + 1
    if span <= 0:
        return monthly
    per_month = total / span
    for m in range(start_month, min(end_month + 1, hold_months + 1)):
        monthly[m] = per_month
    return monthly


def build_fix_and_flip_proforma(inputs: FixAndFlipInputs) -> FixFlipOutput:
    """
    Main entry point for Fix & Flip deal analysis.
    Returns sources/uses, monthly cash flow, returns, and partnership split.
    """
    timing = inputs.timing
    fin = inputs.financing
    partnership = inputs.partnership
    hold = timing.hold_months
    sale_month = timing.sale_month

    # ─── 1. ARV & Sale ──────────────────────────────────────────
    sf = inputs.property_info.sf or 1.0
    arv = inputs.arv_per_sf * sf if inputs.arv_per_sf > 0 else inputs.purchase_price
    selling_costs = arv * inputs.selling_cost_percent
    net_sale_proceeds = arv - selling_costs

    # ─── 2. Budget aggregation ───────────────────────────────────
    # Auto-calculate certain items
    purchase_closing_costs = inputs.purchase_price * inputs.closing_cost_percent
    acquisition_fee = inputs.purchase_price * inputs.acquisition_fee_percent

    # Sum user-provided budget items (construction, soft costs, etc.)
    user_budget_total = sum(item.total for item in inputs.budget_items)

    # We'll compute interest reserve and loan fees after loan sizing
    # For now, get the base costs (excluding interest reserve and loan fees)
    base_project_costs = (
        inputs.purchase_price
        + purchase_closing_costs
        + acquisition_fee
        + user_budget_total
    )

    # ─── 3. Loan sizing ─────────────────────────────────────────
    # LTC is based on total project costs (including interest reserve — circular)
    # LTV is based on purchase price
    # We iterate to resolve the circularity (interest depends on loan, loan depends on costs)
    loan_amount = 0.0
    interest_reserve = 0.0
    loan_fees = 0.0

    # ─── Loan sizing ───────────────────────────────────────────
    # Excel sizes the loan as a percentage of BASE costs (before interest + fees).
    # Interest reserve and loan fees are then added to total costs but funded partly
    # by equity. This avoids the circular reference problem.
    months_count = hold + 1

    _dsm = (
        inputs.model_settings.debt_sizing_method
        if inputs.model_settings is not None
        else DebtSizingMethod.dscr
    )
    ltc_loan = base_project_costs * fin.ltc_percent
    ltv_loan = arv * fin.ltv_percent
    if _dsm == DebtSizingMethod.ltv:
        loan_amount = ltv_loan
    else:
        loan_amount = min(ltc_loan, ltv_loan)
    loan_fees = loan_amount * fin.loan_fees_percent

    # ─── Interest via construction-driven S-curve ───────────────
    # In fix & flip, the lender draws funds based on construction progress,
    # not total project spend. The draw follows a smooth S-curve centered
    # on the construction timeline. This is universal — it adapts to any
    # deal's construction start/end months and hold period.
    months = hold + 1

    # S-curve for loan draw: logistic centered slightly before construction midpoint.
    # Calibrated against the reference Excel model model. The draw curve is front-loaded
    # relative to the construction timeline because pre-construction costs
    # (permits, A&E, demolition) pull draws earlier.
    # Midpoint = construction_start + construction_span/3 (biased toward start)
    # k = 5/hold (moderate steepness that scales with hold period)
    const_start = timing.construction_start_month
    const_end = timing.construction_end_month
    const_span = max(const_end - const_start, 1)
    draw_midpoint = const_start + const_span / 4.0
    k = 5.0 / hold if hold > 0 else 0.5

    monthly_rate = fin.interest_rate / 12.0
    loan_balance = [0.0] * months
    interest_payments = [0.0] * months

    _cd = (
        inputs.model_settings.construction_draws
        if inputs.model_settings is not None
        else ConstructionDraws.s_curve
    )

    for m in range(months):
        if _cd == ConstructionDraws.straight_line:
            # Straight-line: equal draw each month during construction
            if const_start <= m <= const_end:
                frac = (m - const_start + 1) / const_span if const_span > 0 else 1.0
            elif m < const_start:
                frac = 0.0
            else:
                frac = 1.0
        else:
            # S-curve (default): logistic draw
            if m <= 0:
                frac = 0.0
            elif m >= hold:
                frac = 1.0
            else:
                raw = 1.0 / (1.0 + math.exp(-k * (m - draw_midpoint)))
                raw_0 = 1.0 / (1.0 + math.exp(-k * (0 - draw_midpoint)))
                raw_end = 1.0 / (1.0 + math.exp(-k * (hold - draw_midpoint)))
                frac = (raw - raw_0) / (raw_end - raw_0) if raw_end != raw_0 else 0

        loan_balance[m] = loan_amount * min(max(frac, 0.0), 1.0)
        interest_payments[m] = loan_balance[m] * monthly_rate

    interest_reserve = sum(interest_payments)
    total_project_costs = base_project_costs + interest_reserve + loan_fees

    # ─── 4. Equity ───────────────────────────────────────────────
    total_equity = total_project_costs - loan_amount
    sponsor_equity = total_equity * partnership.sponsor_contribution_percent
    lp_equity = total_equity * partnership.lp_contribution_percent

    # ─── 5. Monthly cash flow ────────────────────────────────────
    monthly_costs = [0.0] * months

    # Purchase + closing + acquisition fee at month 0
    monthly_costs[0] += inputs.purchase_price + purchase_closing_costs + acquisition_fee

    # Loan fees at fund month
    if fin.loan_fund_month < months:
        monthly_costs[fin.loan_fund_month] += loan_fees

    # User budget items (construction, soft costs, etc.)
    for item in inputs.budget_items:
        spread = _spread_budget_item(item.total, item.start_month, item.end_month, hold)
        for m in range(months):
            monthly_costs[m] += spread[m]

    # Add interest payments
    for m in range(months):
        monthly_costs[m] += interest_payments[m]

    # ─── 7. Project-level cash flow ──────────────────────────────
    # Costs are negative, sale is positive
    project_cf = [0.0] * months
    for m in range(months):
        project_cf[m] = -monthly_costs[m]

    # Loan proceeds at fund month (offsets equity needed)
    if fin.loan_fund_month < months:
        project_cf[fin.loan_fund_month] += loan_amount

    # Loan fees already in costs

    # Interest payments (already included in monthly_costs as interest reserve)
    # Do NOT double-count — interest is part of the budget

    # Sale proceeds at sale month
    if sale_month < months:
        project_cf[sale_month] += net_sale_proceeds
        # Loan payoff
        project_cf[sale_month] -= loan_amount

    # ─── 8. Equity cash flow ─────────────────────────────────────
    # Equity CF = Project CF minus debt flows
    # Simpler: equity invested at month 0, equity returned at sale
    equity_cf = [0.0] * months
    equity_cf[0] = -total_equity
    if sale_month < months:
        equity_distributed = net_sale_proceeds - loan_amount
        equity_cf[sale_month] = equity_distributed

    net_project_profit = sum(equity_cf)

    # ─── 9. Returns ──────────────────────────────────────────────
    # Build dated cash flows for XIRR
    try:
        start_date = datetime.date.fromisoformat(timing.start_date[:10])
    except (ValueError, TypeError):
        start_date = datetime.date.today()

    cf_dates = []
    cf_values = []
    for m in range(months):
        if equity_cf[m] != 0.0:
            d = start_date + datetime.timedelta(days=m * 30)
            cf_dates.append(d)
            cf_values.append(equity_cf[m])

    levered_irr = calculate_xirr(cf_dates, cf_values)
    equity_multiple = calculate_equity_multiple(cf_values)

    profit_margin = net_project_profit / total_equity if total_equity > 0 else 0.0
    annualized_years = hold / 12.0
    annualized_margin = profit_margin / annualized_years if annualized_years > 0 else 0.0

    # ─── 10. Partnership split ───────────────────────────────────
    # Partners get capital back first, then profit is split by ownership %
    total_distributions = net_sale_proceeds - loan_amount
    sponsor_profit = net_project_profit * partnership.sponsor_ownership_percent
    lp_profit = net_project_profit * partnership.lp_ownership_percent
    sponsor_distribution = sponsor_equity + sponsor_profit
    lp_distribution = lp_equity + lp_profit

    # ─── 11. Sources & Uses ──────────────────────────────────────
    sources = {
        "senior_mortgage": loan_amount,
        "sponsor_equity": sponsor_equity,
        "lp_equity": lp_equity,
        "total": total_project_costs,
    }

    uses = {
        "purchase_price_and_closing": inputs.purchase_price + purchase_closing_costs,
        "loan_fees": loan_fees,
        "interest_payments": interest_reserve,
        "construction_and_soft_costs": user_budget_total + acquisition_fee,
        "total": total_project_costs,
    }

    return {
        "deal_type": "fix_and_flip",
        "property_info": {
            "name": inputs.property_info.name,
            "address": inputs.property_info.address,
            "city": inputs.property_info.city,
            "state": inputs.property_info.state,
            "zip": inputs.property_info.zip_code,
            "sf": inputs.property_info.sf,
            "beds": inputs.property_info.beds,
            "baths": inputs.property_info.baths,
        },
        "timing": {
            "hold_months": hold,
            "construction_start": timing.construction_start_month,
            "construction_end": timing.construction_end_month,
            "sale_month": sale_month,
        },
        "purchase_price": inputs.purchase_price,
        "arv": arv,
        "selling_costs": selling_costs,
        "net_sale_proceeds": net_sale_proceeds,
        "total_project_costs": total_project_costs,
        "sources": sources,
        "uses": uses,
        "financing": {
            "loan_amount": loan_amount,
            "loan_fees": loan_fees,
            "interest_rate": fin.interest_rate,
            "interest_reserve": interest_reserve,
            "ltc_percent": fin.ltc_percent,
            "ltv_percent": fin.ltv_percent,
            "ltc_actual": loan_amount / total_project_costs if total_project_costs > 0 else 0,
            "ltv_actual": loan_amount / inputs.purchase_price if inputs.purchase_price > 0 else 0,
            "arv_ltv_actual": loan_amount / arv if arv > 0 else 0,
            "monthly_interest": [round(ip, 2) for ip in interest_payments],
            "loan_balance": [round(lb, 2) for lb in loan_balance],
        },
        "returns": {
            "net_project_profit": net_project_profit,
            "profit_margin": profit_margin,
            "annualized_margin": annualized_margin,
            "equity_multiple": equity_multiple,
            "levered_irr": levered_irr,
        },
        "partnership": {
            "sponsor": {
                "contribution": sponsor_equity,
                "distribution": sponsor_distribution,
                "profit": sponsor_profit,
                "contribution_percent": partnership.sponsor_contribution_percent,
                "ownership_percent": partnership.sponsor_ownership_percent,
            },
            "lp": {
                "contribution": lp_equity,
                "distribution": lp_distribution,
                "profit": lp_profit,
                "contribution_percent": partnership.lp_contribution_percent,
                "ownership_percent": partnership.lp_ownership_percent,
            },
        },
        "monthly_costs": [round(c, 2) for c in monthly_costs],
        "monthly_project_cf": [round(c, 2) for c in project_cf],
        "equity_cash_flow": [round(c, 2) for c in equity_cf],
    }
