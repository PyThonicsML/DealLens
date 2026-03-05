from typing import List, Dict, Any
import math

def calculate_pmt(annual_rate: float, amort_years: float, present_value: float) -> float:
    """Calculates the standard monthly amortization payment."""
    if annual_rate == 0.0 or amort_years == 0.0:
        return 0.0
        
    monthly_rate = annual_rate / 12.0
    nper = amort_years * 12.0
    
    return (monthly_rate * present_value) / (1 - (1 + monthly_rate)**(-nper))

def ipmt(annual_rate: float, month: int, amort_years: float, present_value: float) -> float:
    """Calculates the interest portion of a specific month's amortized payment."""
    if annual_rate == 0.0 or amort_years == 0.0:
        return 0.0
    
    monthly_rate = annual_rate / 12.0
    nper = amort_years * 12.0
    
    # Financial formula for IPMT:
    # IPMT = -(PV * r * ( (1+r)^n - (1+r)^(per-1) ) / ( (1+r)^n - 1 ) ) -- wait, easier way:
    # Find balance at period (per-1) and multiply by monthly rate.
    # The balance at period t of an amortized loan is PV * ((1+r)^n - (1+r)^t) / ((1+r)^n - 1)
    
    if month > nper:
        return 0.0
        
    balance_prev = present_value * (((1 + monthly_rate)**nper - (1 + monthly_rate)**(month - 1)) / ((1 + monthly_rate)**nper - 1))
    return -balance_prev * monthly_rate

def calculate_const_loan_schedule(drawn_balances_bom: List[float], annual_rate: float) -> List[Dict[str, float]]:
    """
    Calculates the monthly interest obligations for a construction loan 
    based on the Beginning of Month (BOM) drawn balances.
    
    drawn_balances_bom: A list where index i represents the total drawn balance at the start of month i+1.
    """
    schedule = []
    monthly_rate = annual_rate / 12.0
    
    for month_idx, balance in enumerate(drawn_balances_bom):
        # Excel typically calculates construction interest as: -Balance * (Rate/12)
        interest_payment = -balance * monthly_rate
        schedule.append({
            "month": month_idx + 1,
            "bom_balance": balance,
            "interest_payment": interest_payment,
            "total_payment": interest_payment  # Const loans are interest-only
        })
        
    return schedule

def calculate_permanent_loan_schedule(
    loan_amount: float,
    annual_rate: float,
    amort_years: float,
    io_months: int,
    start_month: int,
    total_hold_months: int
) -> List[Dict[str, float]]:
    """
    Generates a monthly schedule for the permanent loan, tracking IO periods into full amortization.
    """
    schedule = []
    monthly_rate = annual_rate / 12.0
    amort_pmt = calculate_pmt(annual_rate, amort_years, loan_amount)
    current_balance = loan_amount
    
    for m in range(1, total_hold_months + 1):
        if m < start_month:
            schedule.append({
                "month": m,
                "interest_payment": 0.0,
                "principal_payment": 0.0,
                "total_payment": 0.0,
                "eom_balance": 0.0
            })
            continue
            
        active_month = m - start_month + 1
        
        # Interest is always based on the outstanding balance
        interest_payment = -current_balance * monthly_rate
        
        if active_month <= io_months:
            principal_payment = 0.0
            total_payment = interest_payment
        else:
            if current_balance <= 0.01: # Account for floating point 0
                interest_payment = 0.0
                total_payment = 0.0
                principal_payment = 0.0
            else:
                total_payment = -amort_pmt
                principal_payment = total_payment - interest_payment
                
                # Payoff clamp (if final payment overshoots remaining balance)
                if abs(principal_payment) > current_balance:
                    principal_payment = -current_balance
                    total_payment = interest_payment + principal_payment
                
        # Update balance
        current_balance += principal_payment  # principal_payment is negative
        
        schedule.append({
            "month": m,
            "interest_payment": interest_payment,
            "principal_payment": principal_payment,
            "total_payment": total_payment,
            "eom_balance": max(0.0, current_balance)
        })
        
    return schedule
