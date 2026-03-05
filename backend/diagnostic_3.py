import pandas as pd
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from reseed_exact import get_exact_maple_avenue_proforma

def run_diagnostic():
    file_path = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    pd.set_option('display.max_columns', 30)

    # 1. Monthly CF - find the draw row
    monthly = pd.read_excel(file_path, sheet_name="Sources_Uses_Monthly_CF", header=None)
    print("\n--- DIAGNOSTIC 1: Finding Const Draw Row ---")
    
    def safe_float(x):
        if isinstance(x, str):
            x = x.strip().replace(',', '').replace('$', '').replace('(', '-').replace(')', '')
            if x == '-' or x == '': return 0.0
        return float(x) if not pd.isna(x) else 0.0

    for idx, row in monthly.iloc[45:70].iterrows():
        # labels might be in col 0, 1, or 2 depending on Excel formatting
        for col in range(3):
            label = str(row[col]).strip()
            if "Const" in label or "Senior" in label:
                print(f"Excel Row {idx} '{label}' (M1-M24):")
                vals = []
                for x in row[1:]:
                    if len(vals) == 24: break
                    try:
                        v = safe_float(x)
                        vals.append(v)
                    except:
                        pass
                print(vals)
                break
            
    # Calculate Engine Const Draws
    data = get_exact_maple_avenue_proforma()
    model = ProformaModel(**data)
    res = build_120_month_cash_flow(model)
    engine_draws = [round(x, 0) for x in res["m_const_draws"][:24]]
    
    print("\nEngine Const Draws (M1-M24):")
    print(engine_draws)

    # 2. Annual CF
    annual = pd.read_excel(file_path, sheet_name="10_Yr_CF", header=None)
    print("\n--- DIAGNOSTIC 2: The Stabilized Costs ---")
    print(f"{'Line Item':>35} | {'Year 3':>10} | {'Year 4':>10}")
    print("-" * 65)
    
    for idx, row in annual.iloc[5:40].iterrows():
        label = str(row[0]).strip()
        if label == "nan": label = str(row[1]).strip()
        
        y3_val = row[3]
        y4_val = row[4]
        if pd.isna(y3_val): y3_val = 0
        if pd.isna(y4_val): y4_val = 0
            
        try:
            print(f"{label[:35]:>35} | ${float(y3_val):>9,.0f} | ${float(y4_val):>9,.0f}")
        except:
            pass

if __name__ == "__main__":
    run_diagnostic()
