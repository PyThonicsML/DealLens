from app.models.proforma import BudgetInputs, DashboardInputs
from typing import Dict, Any

def calculate_budget(budget: BudgetInputs, dashboard: DashboardInputs) -> Dict[str, float]:
    """
    Computes Subtotals for the four major development budget categories:
    Land, Hard, Soft, and Financing. Includes dynamic contingency logic.
    """
    
    # --- 1. Land Costs ---
    land_total = sum([
        budget.land_purchase,
        budget.carry_costs,
        budget.broker_commission,
        budget.acquisition_fee,
        budget.land_closing_costs,
        budget.loan_broker_fee
    ])
    
    # --- 2. Hard Costs ---
    hard_subtotal = sum([
        budget.demolition,
        budget.environmental,
        budget.site_clearing,
        budget.off_site_improvements,
        budget.construction_base,
        budget.tenant_improvements
    ])
    hard_contingency = hard_subtotal * budget.hard_cost_contingency_percent
    hard_total = hard_subtotal + hard_contingency
    
    # --- 3. Soft Costs ---
    # Developer fee is based on hard costs (pre-contingency based on industry norm, but typically we do
    # total hard. Since our inputs say "5% of hard costs", we'll apply it to the final hard_total)
    developer_fee = hard_total * budget.developer_fee_percent
    
    soft_subtotal = sum([
        budget.architecture,
        budget.engineering,
        budget.permits,
        budget.dd_fees,
        budget.impact_fees,
        budget.legal,
        budget.accounting,
        budget.construction_insurance,
        budget.re_taxes_during_construction,
        developer_fee,
        budget.developer_overhead,
        budget.utilities,
        budget.marketing,
        budget.lease_up_costs
    ])
    soft_contingency = soft_subtotal * budget.soft_cost_contingency_percent
    soft_total = soft_subtotal + soft_contingency
    
    # --- 4. Financing Costs ---
    # Mezzanine reserve conditionally applied
    financing_subtotal = sum([
        budget.loan_origination_fees,
        budget.lender_legal,
        budget.interest_reserve,
        budget.guarantor_fee
    ])
    if dashboard.mezz_toggle:
        financing_subtotal += budget.mezz_interest_reserve
        
    financing_total = financing_subtotal
    
    # --- 5. Total Development Budget ---
    total_budget = land_total + hard_total + soft_total + financing_total
    
    return {
        "land_costs": land_total,
        "hard_costs": hard_total,
        "soft_costs": soft_total,
        "financing_costs": financing_total,
        "total_budget": total_budget
    }
