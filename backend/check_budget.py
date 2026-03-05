from reseed_exact import get_exact_maple_avenue_proforma
from app.models.proforma import ProformaModel
from app.services.budget import calculate_budget

pf = get_exact_maple_avenue_proforma()
model = ProformaModel(**pf)
res = calculate_budget(model.dashboard.budget, model.dashboard)

print("Land:", res["land_costs"])
print("Hard:", res["hard_costs"])
print("Soft:", res["soft_costs"])
print("Fin:", res["financing_costs"])
print("Total:", res["total_budget"])
