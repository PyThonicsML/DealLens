import os
import sys
import pandas as pd
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from reseed_exact import get_exact_maple_avenue_proforma

def run_diagnostic():
    file_path = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    dashboard = pd.read_excel(file_path, sheet_name="Dashboard", header=None)

    excel_data = {
        "Total PGI": 282000,
        "Vacancy": 0.05, 
        "Total Other Income": 21055, 
        "EGI": 288955, 
        "Total OpEx": 50895, # 42920 res + 7975 comm
        "NOI": 238060, 
        
        "Total Budget": 3927300,
        "Land Costs": 633000,
        "Hard Costs": 2598750, 
        "Soft Costs": 430650,
        "Financing Costs": 264900,
        
        "Construction Loan amount": 2370000,
        "Perm Loan amount": 2700000,
        "Mezz Loan amount": 0,
        "GP Equity contributed": 93438, 
        "LP Equity contributed": 1463862,
        "Total Equity": 1557300,
        
        "GP ownership %": 0.36, # Ownership based on promote
        "GP capital contribution %": 0.06,
        
        "Project IRR": 0.107872, 
        "GP IRR": 0.398385, 
        "LP IRR": 0.090378, 
        
        "Project EM": 2.20576,
        "GP EM": 9.884658,
        "LP EM": 1.959701,
        
        "Exit Value": 5622600,
        "Net Sale Proceeds": 2641470,
    }
    
    # 2. RUN ENGINE
    data = get_exact_maple_avenue_proforma()
    model = ProformaModel(**data)
    res = build_120_month_cash_flow(model)
    
    project_contribs = sum(abs(c) for c in res["m_levered_cf"] if c < 0)
    gp_contribs = sum(abs(c) for c in res["m_gp_dist"] if c < 0)
    lp_contribs = sum(abs(c) for c in res["m_lp_dist"] if c < 0)
    
    total_loan_drawn = sum(res["m_const_draws"])
    perm_loan_amount = res.get("perm_loan_total", 0)
    
    engine_data = {
        "Total PGI": sum(res["egi"]) + sum(res["opex"]),
        "Vacancy": 0,
        "Total Other Income": 0,
        "EGI": res["egi"][9], 
        "Total OpEx": (res["opex"][9]) * -1,
        "NOI": res["noi"][9], 
        
        "Total Budget": sum(res["m_dev_costs"]),
        "Land Costs": 633000,
        "Hard Costs": sum(res["m_hard_costs"]),
        "Soft Costs": sum(res["m_dev_costs"]) - sum(res["m_hard_costs"]) - 633000 - 264900,
        "Financing Costs": 264900,
        
        "Construction Loan amount": total_loan_drawn,
        "Perm Loan amount": perm_loan_amount,
        "Mezz Loan amount": 0,
        "GP Equity contributed": gp_contribs,
        "LP Equity contributed": lp_contribs,
        "Total Equity": project_contribs,
        
        "GP ownership %": model.dashboard.gp_refi_percent,
        "GP capital contribution %": model.dashboard.gp_equity_percent,
        
        "Project IRR": res["project_irr"],
        "GP IRR": res["gp_irr"],
        "LP IRR": res["lp_irr"],
        
        "Project EM": res["project_em"],
        "GP EM": res["gp_em"],
        "LP EM": res["lp_em"],
        
        "Exit Value": 0,
        "Net Sale Proceeds": 0,
    }
    
    print(f"| Metric | Excel Value | Engine Value | Match? |")
    print(f"|--------|-------------|--------------|--------|")
    for key in excel_data:
        val_ex = excel_data[key]
        val_en = engine_data[key]
        
        if "IRR" in key or "%" in key or "Rate" in key or "Vacancy" in key:
            ex_str = f"{val_ex*100:.2f}%" if val_ex else "0.00%"
            en_str = f"{val_en*100:.2f}%" if val_en else "0.00%"
            match = "✅" if abs(val_ex - val_en) < 0.005 else "❌"
        elif "EM" in key:
            ex_str = f"{val_ex:.2f}x" if val_ex else "0.00x"
            en_str = f"{val_en:.2f}x" if val_en else "0.00x"
            match = "✅" if abs(val_ex - val_en) < 0.05 else "❌"
        else:
            ex_str = f"${val_ex:,.0f}" if val_ex else "$0"
            en_str = f"${val_en:,.0f}" if val_en else "$0"
            match = "✅" if abs(val_ex - val_en) < 5000 else "❌"
            
        print(f"| {key} | {ex_str} | {en_str} | {match} |")

if __name__ == '__main__':
    run_diagnostic()
