from reseed_exact import get_exact_maple_avenue_proforma
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow

pf = get_exact_maple_avenue_proforma()
model = ProformaModel(**pf)
res = build_120_month_cash_flow(model)

print("--- Year 0 Arrays ---")
print("Total Yr 0 Dev Costs:", sum(res["m_dev_costs"][:12]))
print("Total Yr 0 Soft Costs:", sum(res["m_soft_costs"][:12]))
print("Total Yr 0 Hard Costs:", sum(res["m_hard_costs"][:12]))
print("Total Yr 0 Const Draws:", sum(res.get("m_const_draws", [0]*12)[:12]))
print("Total Yr 0 Const Interest:", sum(res.get("m_const_interest", [0]*12)[:12]))
