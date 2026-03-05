from reseed_exact import get_exact_maple_avenue_proforma
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow

pf = get_exact_maple_avenue_proforma()
model = ProformaModel(**pf)

# Hack to intercept m_dev_costs inside build_120_month_cash_flow
# Let's just run it and print the first 12 elements of the returned dict if we add them.
import app.services.orchestrator
original = app.services.orchestrator.build_120_month_cash_flow

def wrapped(proforma):
    # we can't easily intercept local vars, so we'll just modify orchestrator.py temporarily
    pass

# We will just print the Annual Dev Costs since we know Year 0 is -2,627,925
res = original(model)
print("Total Yr 0 Dev Costs:", res["unlevered_cf"][0] - res["noi"][0])

