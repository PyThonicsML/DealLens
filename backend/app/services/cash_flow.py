from typing import Dict, Any, List
import math

from app.services.returns import calculate_equity_multiple, calculate_xirr, generate_annual_dates
import datetime

def calculate_cash_flow_statement(
    total_months: int,
    build_months: int,
    annual_egi: List[float],
    annual_opex: List[float],
    
    total_dev_costs: float,
    dev_costs_schedule: List[float],
    
    annual_const_debt_draws: List[float],
    annual_const_debt_interest: List[float],
    annual_const_debt_payoff: List[float],
    
    annual_perm_debt_fund: List[float],
    annual_perm_debt_service: List[float],
    annual_perm_debt_payoff: List[float],
    
    annual_mezz_debt_fund: List[float],
    annual_mezz_debt_interest: List[float],
    annual_mezz_debt_payoff: List[float],
    
    sale_proceeds_net: float,
    sale_year: int,
    
    gp_distributions: List[float] = None,
    lp_distributions: List[float] = None,
    start_date: datetime.date = datetime.date(2025, 1, 1)
) -> Dict[str, Any]:
    
    # Validate length
    max_year = math.ceil(total_months / 12)
    years = max_year + 1 # Include Year 0
    
    # Ensure lists are right size
    def pad(arr, length):
        arr = arr or []
        return arr + [0.0] * max(0, length - len(arr))
    
    annual_egi = pad(annual_egi, years)
    annual_opex = pad(annual_opex, years)
    dev_costs_schedule = pad(dev_costs_schedule, years)
    annual_const_debt_draws = pad(annual_const_debt_draws, years)
    annual_const_debt_interest = pad(annual_const_debt_interest, years)
    annual_const_debt_payoff = pad(annual_const_debt_payoff, years)
    annual_perm_debt_fund = pad(annual_perm_debt_fund, years)
    annual_perm_debt_service = pad(annual_perm_debt_service, years)
    annual_perm_debt_payoff = pad(annual_perm_debt_payoff, years)
    annual_mezz_debt_fund = pad(annual_mezz_debt_fund, years)
    annual_mezz_debt_interest = pad(annual_mezz_debt_interest, years)
    annual_mezz_debt_payoff = pad(annual_mezz_debt_payoff, years)
    
    gp_distributions = pad(gp_distributions, years)
    lp_distributions = pad(lp_distributions, years)
    
    noi = [0.0] * years
    unlevered_cf = [0.0] * years
    levered_cf = [0.0] * years
    
    for y in range(years):
        # 1. NOI = EGI + OpEx (OpEx is negative)
        noi[y] = annual_egi[y] + annual_opex[y]
        
        # 2. Unlevered CF = NOI - Dev Costs + Sale Proceeds
        unlevered_net = noi[y] - dev_costs_schedule[y]
        if y == sale_year:
            unlevered_net += sale_proceeds_net
            
        unlevered_cf[y] = unlevered_net
        
        # 3. Levered CF = Unlevered 
        #   + Debt Funding (Const + Perm + Mezz) 
        #   - Debt Service (Const Interest + Perm Service + Mezz Interest)
        #   - Payoffs
        
        levered_net = unlevered_net \
            + annual_const_debt_draws[y] + annual_perm_debt_fund[y] + annual_mezz_debt_fund[y] \
            + annual_const_debt_interest[y] + annual_perm_debt_service[y] + annual_mezz_debt_interest[y] \
            + annual_const_debt_payoff[y] + annual_perm_debt_payoff[y] + annual_mezz_debt_payoff[y]
            
        levered_cf[y] = levered_net
        
    
    dates = generate_annual_dates(start_date, years)
    try:
        project_irr = calculate_xirr(dates, levered_cf)
    except:
        project_irr = 0.0
        
    try:
        gp_irr = calculate_xirr(dates, gp_distributions)
    except:
        gp_irr = 0.0
        
    try:
        lp_irr = calculate_xirr(dates, lp_distributions)
    except:
        lp_irr = 0.0
        
    project_em = calculate_equity_multiple(levered_cf)
    gp_em = calculate_equity_multiple(gp_distributions)
    lp_em = calculate_equity_multiple(lp_distributions)
    
    return {
        "egi": annual_egi,
        "opex": annual_opex,
        "noi": noi,
        "unlevered_cf": unlevered_cf,
        "levered_cf": levered_cf,
        "gp_distributions": gp_distributions,
        "lp_distributions": lp_distributions,
        "project_irr": project_irr,
        "gp_irr": gp_irr,
        "lp_irr": lp_irr,
        "project_em": project_em,
        "gp_em": gp_em,
        "lp_em": lp_em
    }
