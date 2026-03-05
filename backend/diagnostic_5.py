from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from reseed_exact import get_exact_maple_avenue_proforma
def run_diagnostic():
    data = get_exact_maple_avenue_proforma()
    model = ProformaModel(**data)
    res = build_120_month_cash_flow(model)
    
    annual_gp = []
    annual_lp = []
    
    for y in range(10):
        start = y * 12
        end = start + 12
        annual_gp.append(round(sum(res["m_gp_dist"][start:end]), 0))
        annual_lp.append(round(sum(res["m_lp_dist"][start:end]), 0))
        
    print("--- ANNUAL GP DISTRIBUTIONS ---")
    print("Target: [-94438.0, 2328.0, 32914.0, 23424.0, 26193.0, 29045.0, 31983.0, 35009.0, 38125.0, 714030.0]")
    print(f"Engine: {annual_gp}")
    
    print("\n--- ANNUAL LP DISTRIBUTIONS ---")
    print("Target: [-1227277.0, 22177.0, 313513.0, 41643.0, 46566.0, 51636.0, 56859.0, 62238.0, 67778.0, 2192352.0]")
    print(f"Engine: {annual_lp}")

if __name__ == "__main__":
    run_diagnostic()
