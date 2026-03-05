from app.models.proforma import ProformaModel
from app.services.budget import calculate_budget
from app.services.loans import calculate_construction_loan, calculate_permanent_loan
from reseed_exact import get_exact_maple_avenue_proforma
import math

pf = get_exact_maple_avenue_proforma()
model = ProformaModel(**pf)
db = model.dashboard

budget_res = calculate_budget(db.budget, db)
total_uses = budget_res["total_budget"]
land_costs = budget_res["land_costs"]
hard_costs = budget_res["hard_costs"]
soft_costs = budget_res["soft_costs"]

m_soft_costs = [0.0] * 20
m_hard_costs = [0.0] * 20
m_dev_costs = [0.0] * 20

m_soft_costs[0] += land_costs + 264900
m_soft_costs[1] += soft_costs

const_m_start, const_m_end = 3, 20
const_dur = 18

EXCEL_S_CURVE = [
    0.020118047220512806, 0.030177070828659506, 0.04023609444102561, 
    0.050295118061830534, 0.06035414164888019, 0.07041316527812393, 
    0.08047218886517359, 0.08047218886517359, 0.08047218886517359, 
    0.08047218886517359, 0.08047218886517359, 0.07041316527812393, 
    0.06035414164888019, 0.050295118061830534, 0.04023609444102561, 
    0.04023609444102561, 0.030177070828659506, 0.03433373349555417
]

for m in range(const_m_start, const_m_end + 1):
    m_idx = m - 1
    step = m - const_m_start
    weight = EXCEL_S_CURVE[step]
    m_hard_costs[m_idx] += hard_costs * weight
    
for i in range(20):
    m_dev_costs[i] = m_soft_costs[i] + m_hard_costs[i]
    
EXCEL_UNLEVERED = [-786982.5, -21532.5, -63648.69388, -95473.04082, -127297.3878, -159121.7347, -190946.0816, -222770.4286, -254594.7755, -254594.7755, -254594.7755, -254594.7755, -254594.7755, -222770.4286, -190946.0816, -159121.7347, -127297.3878, -127297.3878, 0.0, 0.0]

for i in range(20):
    diff = abs(-m_dev_costs[i] - EXCEL_UNLEVERED[i])
    print(f"M{i+1}: Py: {-m_dev_costs[i]:.2f} | Excel: {EXCEL_UNLEVERED[i]:.2f} | Diff: {diff:.2f}")
    
