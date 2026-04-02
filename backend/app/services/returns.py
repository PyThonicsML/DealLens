import datetime
import logging
from typing import List, Optional
import pyxirr

logger = logging.getLogger(__name__)

def calculate_sale_proceeds(
    exit_noi: float,
    exit_cap_rate: float,
    commission_rate: Optional[float] = None,
    closing_costs_rate: float = 0.025
) -> dict:
    """
    Calculates the Gross and Net Sale Proceeds.
    If commission_rate is not provided, defaults to 5% or 1% if Gross Proceeds > 20M.
    """
    if exit_cap_rate <= 0:
        return {"gross_proceeds": 0.0, "net_proceeds": 0.0, "sales_commission": 0.0, "closing_costs": 0.0}

    gross_proceeds = exit_noi / exit_cap_rate
    
    if commission_rate is None:
        commission_rate = 0.01 if gross_proceeds >= 20_000_000 else 0.05
        
    sales_commission = gross_proceeds * commission_rate
    closing_costs = gross_proceeds * closing_costs_rate
    
    net_proceeds = gross_proceeds - sales_commission - closing_costs
    
    return {
        "gross_proceeds": gross_proceeds,
        "net_proceeds": net_proceeds, 
        "sales_commission": sales_commission,
        "closing_costs": closing_costs
    }

def calculate_equity_multiple(cash_flows: List[float]) -> float:
    """
    Computes Equity Multiple: Total Positive Distributions / Absolute Total Negative Contributions.
    If there are no contributions, returns 0.0.
    """
    contributions = sum(cf for cf in cash_flows if cf < 0)
    distributions = sum(cf for cf in cash_flows if cf > 0)
    
    if contributions == 0.0:
        return 0.0
        
    em = distributions / abs(contributions)
    return em

def calculate_xirr(dates: List[datetime.date], cash_flows: List[float]) -> Optional[float]:
    """
    Calculates the Internal Rate of Return given irregular cash flows using pyxirr.
    Returns None if XIRR cannot be determined (invalid inputs, convergence failure, or exception).
    A None return means "calculation failed" — distinct from a legitimate 0% return.
    """
    if len(dates) != len(cash_flows) or len(dates) < 2:
        return None

    # XIRR requires at least one negative and one positive cash flow
    has_positive = any(cf > 0 for cf in cash_flows)
    has_negative = any(cf < 0 for cf in cash_flows)

    if not (has_positive and has_negative):
        return None

    try:
        result = pyxirr.xirr(dates, cash_flows)
        if result is None:
            logger.warning("XIRR failed to converge — returned None")
            return None
        return result
    except Exception as e:
        logger.warning(f"XIRR calculation error: {e}")
        return None

def generate_annual_dates(start_date: datetime.date, years: int) -> List[datetime.date]:
    """Helper to generate exactly n annual dates starting from a start_date, tracking leap years properly."""
    dates = []
    for i in range(years):
        # We roughly add i years. For perfect precise matching to Excel math, adding 365 days or just mapping the year is standard.
        try:
            d = start_date.replace(year=start_date.year + i)
        except ValueError:
            # Handles Feb 29 leap year shifts
            d = start_date.replace(year=start_date.year + i, day=28)
        dates.append(d)
    return dates
