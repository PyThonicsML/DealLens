from app.models.proforma import DebtAssumptions, DebtSizingMethod
from typing import Dict, Any, Tuple
import math

def calculate_pmt(rate: float, nper: float, pv: float) -> float:
    """
    Calculates the payment for a loan based on constant payments and a constant interest rate.
    rate: Interest rate per period.
    nper: Total number of payment periods.
    pv: Present value (principal).
    """
    if rate == 0:
        return pv / nper if nper > 0 else 0
    return (rate * pv) / (1 - (1 + rate)**(-nper))

def calculate_construction_loan(
    debt: DebtAssumptions,
    total_budget: float,
    stabilized_noi: float,
    projected_value: float,
    debt_sizing_method: DebtSizingMethod = DebtSizingMethod.dscr,
) -> Tuple[float, Dict[str, float]]:
    if debt.lender_quoted_amount is not None and debt.lender_quoted_amount > 0:
        return debt.lender_quoted_amount, {"LenderQuote": debt.lender_quoted_amount}

    max_ltv_loan = projected_value * debt.max_ltv
    max_ltc_loan = total_budget * debt.max_ltc
    
    # Construction loan is typically interest-only during the term
    max_dscr_loan = float('inf')
    if debt.min_dscr > 0 and debt.interest_rate > 0:
        max_dscr_loan = (stabilized_noi / debt.min_dscr) / debt.interest_rate
        
    max_dy_loan = float('inf')
    if debt.min_debt_yield > 0:
        max_dy_loan = stabilized_noi / debt.min_debt_yield

    if debt_sizing_method == DebtSizingMethod.ltv:
        constraints = {
            "LTV": max_ltv_loan,
            "LTC": max_ltc_loan,
        }
    else:
        # "dscr" and "min_both": all constraints active (current behavior)
        constraints = {
            "LTV": max_ltv_loan,
            "LTC": max_ltc_loan,
            "DSCR": max_dscr_loan,
            "DebtYield": max_dy_loan,
        }

    valid_constraints = {k: v for k, v in constraints.items() if v > 0}
    if not valid_constraints:
        return 0.0, constraints

    raw_min_loan = min(valid_constraints.values())
    
    # Round DOWN to nearest 10,000 for construction
    rounded_loan = math.floor(raw_min_loan / 10000.0) * 10000.0
    
    return rounded_loan, valid_constraints

def calculate_permanent_loan(
    debt: DebtAssumptions,
    stabilized_noi: float,
    projected_value: float,
    debt_sizing_method: DebtSizingMethod = DebtSizingMethod.dscr,
) -> Tuple[float, Dict[str, float]]:
    if debt.lender_quoted_amount is not None and debt.lender_quoted_amount > 0:
        return debt.lender_quoted_amount, {"LenderQuote": debt.lender_quoted_amount}

    max_ltv_loan = projected_value * debt.max_ltv
    
    max_dscr_loan = float('inf')
    if debt.min_dscr > 0 and debt.interest_rate > 0 and debt.amortization_years is not None and debt.amortization_years > 0:
        # DSCR limits annual debt service
        max_annual_ds = stabilized_noi / debt.min_dscr
        
        # Calculate max loan amount that results in this debt service
        # PMT = P * r / (1 - (1+r)^-n)  =>  P = PMT * (1 - (1+r)^-n) / r
        monthly_rate = debt.interest_rate / 12.0
        nper = debt.amortization_years * 12.0
        max_monthly_ds = max_annual_ds / 12.0
        
        max_dscr_loan = max_monthly_ds * (1 - (1 + monthly_rate)**(-nper)) / monthly_rate

    max_dy_loan = float('inf')
    if debt.min_debt_yield > 0:
        max_dy_loan = stabilized_noi / debt.min_debt_yield

    if debt_sizing_method == DebtSizingMethod.ltv:
        constraints = {
            "LTV": max_ltv_loan,
        }
    else:
        # "dscr" and "min_both": all constraints active (current behavior)
        constraints = {
            "LTV": max_ltv_loan,
            "DSCR": max_dscr_loan,
            "DebtYield": max_dy_loan,
        }

    valid_constraints = {k: v for k, v in constraints.items() if v > 0}
    if not valid_constraints:
        return 0.0, constraints

    raw_min_loan = min(valid_constraints.values())
    
    # Round to nearest 10,000 for perm
    rounded_loan = round(raw_min_loan / 10000.0) * 10000.0
    
    return rounded_loan, valid_constraints

def calculate_mezzanine_loan(
    debt: DebtAssumptions,
    construction_loan: float,
    perm_loan: float,
    perm_loan_fee_percent: float,
    total_budget: float,
    projected_value: float
) -> Tuple[float, Dict[str, float]]:
    if debt.lender_quoted_amount is not None and debt.lender_quoted_amount > 0:
        return debt.lender_quoted_amount, {"LenderQuote": debt.lender_quoted_amount}
        
    # Cap 1: LTC limit applied to gap
    max_ltc_total = total_budget * debt.max_ltc
    ltc_gap = max_ltc_total - construction_loan
    
    # Cap 2: LTV limit applied to gap
    max_ltv_total = projected_value * debt.max_ltv
    ltv_gap = max_ltv_total - construction_loan
    
    # Cap 3: Cash out of pocket at refi (Auto-cap)
    # Perm loan net proceeds must pay off construction and mezz
    perm_net_proceeds = perm_loan * (1 - perm_loan_fee_percent)
    refi_gap = perm_net_proceeds - construction_loan
    
    constraints = {
        "LTC_Gap": ltc_gap,
        "LTV_Gap": ltv_gap,
        "Refi_Cap": refi_gap
    }
    
    valid_constraints = {k: v for k, v in constraints.items() if v >= 0}
    if not valid_constraints:
        return 0.0, constraints

    raw_min_loan = min(valid_constraints.values())
    
    # Round down to nearest 10,000 to be safe on refi gap constraint
    rounded_loan = math.floor(raw_min_loan / 10000.0) * 10000.0
    
    return rounded_loan, valid_constraints
