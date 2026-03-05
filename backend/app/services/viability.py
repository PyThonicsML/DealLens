from app.models.proforma import DebtAssumptions
from typing import Dict, Any, Tuple
import math

def viability_flags(build_to_cap_rate: float, exit_cap_rate: float) -> Dict[str, Any]:
    """
    Checks the deal for viability based on predefined risk rules.
    Rule 1: Build-to-cap spread must be >= 100bps (1.00%)
    """
    flags = []
    is_viable = True
    
    spread = build_to_cap_rate - exit_cap_rate
    
    # 100 bps spread check
    if spread < 0.01:
        is_viable = False
        flags.append({
            "code": "LOW_SPREAD",
            "severity": "HIGH",
            "message": f"Build-to-cap spread is {spread*10000:.0f} bps. Minimum required is 100 bps for a viable development margin."
        })
        
    return {
        "is_viable": is_viable,
        "flags": flags
    }

def calculate_max_loan_amount(
    debt_assumptions: DebtAssumptions, 
    total_budget: float, 
    stabilized_noi: float,
    exit_cap_rate: float
) -> Tuple[float, Dict[str, float]]:
    """
    Calculates the maximum allowable loan amount based on the stricter of four constraints.
    Rounds down to the nearest $10,000.
    """
    # 1. Estimated Value at Completion parameter
    projected_value = stabilized_noi / exit_cap_rate if exit_cap_rate > 0 else 0
    
    max_ltv_loan = projected_value * debt_assumptions.max_ltv
    max_ltc_loan = total_budget * debt_assumptions.max_ltc
    
    # Debt Service Coverage Ratio: NOI / DSCR = Max Debt Service
    # To get Max Loan from Max Debt Service, we assume simple interest only for underwriting simplicity here (common in construction)
    # or amortizing if specified. Since the prompt said "always min of constraints", 
    # Max Debt Service = (NOI / DSCR)
    # Max Loan based on DSCR = Max Debt Service / Interest Rate
    
    max_dscr_loan = float("inf")
    if debt_assumptions.min_dscr > 0 and debt_assumptions.interest_rate > 0:
        max_dscr_loan = (stabilized_noi / debt_assumptions.min_dscr) / debt_assumptions.interest_rate
        
    # Debt Yield = NOI / Loan Amount -> Loan Amount = NOI / Debt Yield
    max_dy_loan = float("inf")
    if debt_assumptions.min_debt_yield > 0:
        max_dy_loan = stabilized_noi / debt_assumptions.min_debt_yield

    # The strictest loan is the minimum of all positive constraints
    constraints = {
        "LTV Constraint": max_ltv_loan,
        "LTC Constraint": max_ltc_loan,
        "DSCR Constraint": max_dscr_loan,
        "Debt Yield Constraint": max_dy_loan
    }
    
    # Filter valid constraints that are > 0 to avoid zeroing out unintentionally
    valid_constraints = {k: v for k, v in constraints.items() if v > 0}
    
    if not valid_constraints:
        return 0.0, constraints

    raw_min_loan = min(valid_constraints.values())
    
    # Round down to nearest 10,000
    rounded_loan = math.floor(raw_min_loan / 10000.0) * 10000.0
    
    return rounded_loan, valid_constraints
