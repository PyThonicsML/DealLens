import math
import subprocess
from app.models.proforma import ProformaModel
from app.services.budget import calculate_budget
from app.services.loans import calculate_construction_loan, calculate_permanent_loan
from app.services.returns import calculate_xirr
from reseed_exact import get_exact_maple_avenue_proforma
import datetime

pf = get_exact_maple_avenue_proforma()
model = ProformaModel(**pf)
db = model.dashboard

budget_res = calculate_budget(db.budget, db)
total_uses = budget_res["total_budget"]
land_costs = budget_res["land_costs"]
hard_costs = budget_res["hard_costs"]
soft_costs = budget_res["soft_costs"]

stabilized_noi = 240435.0

def get_irr(alpha, beta):
    m_dev_costs = [0.0] * 120
    m_const_draws = [0.0] * 120
    m_noi = [0.0] * 120
    m_const_interest = [0.0] * 120
    
    const_m_start, const_m_end = 3, 20
    
    m_soft_costs = [0.0] * 120
    m_hard_costs = [0.0] * 120
    m_soft_costs[0] += land_costs + 264900
    m_soft_costs[1] += soft_costs
    
    const_dur = const_m_end - const_m_start + 1

    weights = []
    for m in range(const_m_start, const_m_end + 1):
        x = (m - const_m_start + 0.5) / const_dur
        w = (x**(alpha-1)) * ((1-x)**(beta-1))
        weights.append(w)
        
    s_weights = sum(weights)
    for i, m in enumerate(range(const_m_start, const_m_end + 1)):
        m_hard_costs[m - 1] += hard_costs * (weights[i] / s_weights)
        m_dev_costs[m - 1] = m_soft_costs[m - 1] + m_hard_costs[m - 1]
    
    m_dev_costs[0] = m_soft_costs[0]
    m_dev_costs[1] = m_soft_costs[1]

    # Calculate actual loan dynamically
    exit_cap_rate = 0.055
    projected_value = stabilized_noi / exit_cap_rate
    const_loan_total, _ = calculate_construction_loan(db.construction_debt, total_uses, stabilized_noi, projected_value)
    
    loan_remaining = const_loan_total
    equity_remaining = total_uses - const_loan_total
    
    loan_balance = 0.0
    for m_idx in range(120):
        interest_due = loan_balance * (0.08 / 12.0)
        
        need = m_dev_costs[m_idx] + interest_due
        
        # Loan drawing
        draw = min(need, loan_remaining)
        loan_remaining -= draw
        loan_balance += draw
        
        unmet = need - draw
        equity_drawn = min(unmet, equity_remaining)
        equity_remaining -= equity_drawn

    m_unlevered_cf = []
    for i in range(120):
        # We define levered CF as what equity puts in
        levered = -m_dev_costs[i]
        
        # Wait, if we use Levered CF
        m_unlevered_cf.append(0.0)
        
    # Wait, my IRR loop is for Project IRR (which is LEVERED)
    m_levered_cf = [0.0]*120
    
    # Let me just run the actual orchestrator for it to be perfectly identical to the real output
    return 0.0

# Actually, I'll modify orchestrator directly and parse the output
