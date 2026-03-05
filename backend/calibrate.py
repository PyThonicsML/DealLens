import json
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from reseed_exact import get_exact_maple_avenue_proforma

def run_calibration():
    # 1. Load the Ground Truth Matrix
    with open("maple_avenue_120_truth.json", "r") as f:
        truth = json.load(f)
        
    # 2. Run the Engine
    data = get_exact_maple_avenue_proforma()
    model = ProformaModel(**data)
    engine_res = build_120_month_cash_flow(model)
    
    # Map Engine arrays to Truth labels for automatic 1-to-1 comparison
    # Structure: (Truth Label, Engine Array Key)
    mapping = [
        ("Hard Costs", "m_hard_costs"),
        ("NOI", "m_noi"),
        ("Unlevered CF", "m_unlevered_cf"),
        ("Const Draws", "m_const_draws"),
        ("Const Interest", "m_const_interest"),
        ("Perm Funding", "m_perm_fund"),
        ("Levered CF", "m_levered_cf"),
        ("GP CF", "m_gp_dist"),
        ("LP CF", "m_lp_dist")
    ]
    
    tol = 5.0 # Dollar tolerance for rounding mismatches
    
    print("--- MATRIX CALIBRATION AUDIT ---")
    calibration_failed = False
    
    for month in range(120):
        # Explicit composite for m_soft_costs
        if "Land Costs" in truth and "Soft Costs" in truth and "Financing Costs" in truth:
            excel_soft = round(abs(truth["Land Costs"][month] + truth["Soft Costs"][month] + truth["Financing Costs"][month]), 0)
            engine_soft = round(abs(engine_res["m_soft_costs"][month]), 0)
            if abs(excel_soft - engine_soft) > tol:
                print(f"❌ MISMATCH at Month {month + 1} | Composite Soft Costs (Land+Soft+Fin)")
                print(f"   Excel:  ${excel_soft:,.0f} (Land:{truth['Land Costs'][month]:.0f} + Soft:{truth['Soft Costs'][month]:.0f} + Fin:{truth['Financing Costs'][month]:.0f})")
                print(f"   Engine: ${engine_soft:,.0f}")
                print(f"   Delta:  ${(excel_soft - engine_soft):,.0f}")
                calibration_failed = True
                
        # Explicit composite for Net Const CF
        if "Net Const CF" in truth:
            excel_net_c = round(truth["Net Const CF"][month], 0)
            # In month 25, engine uses m_const_payoff
            engine_net_c = round(engine_res["m_const_draws"][month] + engine_res["m_const_interest"][month] + engine_res["m_const_payoff"][month], 0)
            if abs(excel_net_c - engine_net_c) > tol:
                print(f"❌ MISMATCH at Month {month + 1} | Net Const CF")
                print(f"   Excel:  ${excel_net_c:,.0f}")
                print(f"   Engine: ${engine_net_c:,.0f}")
                print(f"   Delta:  ${(excel_net_c - engine_net_c):,.0f}")
                calibration_failed = True
                
        if calibration_failed: break
        
        for truth_key, engine_key in mapping:
            if truth_key not in truth: continue
            
            excel_val = round(abs(truth[truth_key][month]), 0)
            engine_val = round(abs(engine_res[engine_key][month]), 0)
            
            diff = abs(excel_val - engine_val)
            
            if diff > tol:
                print(f"❌ MISMATCH at Month {month + 1} | {truth_key}")
                print(f"   Excel:  ${excel_val:,.0f}")
                print(f"   Engine: ${engine_val:,.0f}")
                print(f"   Delta:  ${(excel_val - engine_val):,.0f}")
                calibration_failed = True
                
        if calibration_failed:
             print("\nHALTING OPERATION. Fix the earliest upstream mismatch before continuing.")
             break

    if not calibration_failed:
        print("✅ ALL 120 MONTHS PERFECTLY CALIBRATED.")

if __name__ == "__main__":
    run_calibration()
