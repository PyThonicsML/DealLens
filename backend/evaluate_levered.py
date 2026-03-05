from reseed_exact import get_exact_maple_avenue_proforma

from app.models.proforma import ProformaModel
from app.services.budget import calculate_budget
from app.services.orchestrator import run_engine

pf = get_exact_maple_avenue_proforma()
model = ProformaModel(**pf)
db = model.dashboard

# Run the live exact orchestration engine
results = run_engine(db)

import json
m_levered = results["cash_flows"]["levered_cf"]
m_unlevered = results["cash_flows"]["unlevered_cf"]
m_const_draws = results["cash_flows"]["const_loan_fundings"]
m_dev = results["cash_flows"]["development_costs"]
m_equity = results["cash_flows"]["equity_drawn"]

print("M | Eq Draw | L. Draw | Unlev CF | Levered CF | Diff Eq-Lvc")
for m in range(20):
    expected_dev = m_dev[m]
    
    # Python calculates levered CF = Unlevered CF + Debt + Equity Draw logic
    # Actually Levered = Unlevered + Debt Draw + Perm + Payoffs
    
    # We want to see Equity Draw directly
    print(f"M{m+1}: Eq: {m_equity[m]:.2f} | LDrw: {m_const_draws[m]:.2f} | U: {m_unlevered[m]:.2f} | Lev: {m_levered[m]:.2f}")
    
