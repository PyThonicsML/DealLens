import pandas as pd
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from reseed_exact import get_exact_maple_avenue_proforma

def run_diagnostic():
    file_path = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    pd.set_option('display.max_columns', 30)

    # 1. Monthly CF - find the balance and interest rows
    monthly = pd.read_excel(file_path, sheet_name="Sources_Uses_Monthly_CF", header=None)
    print("\n--- TASK 1: Const Loan Balance and Interest (M1-M24) ---")
    
    def safe_float(x):
        if isinstance(x, str):
            x = x.strip().replace(',', '').replace('$', '').replace('(', '-').replace(')', '')
            if x == '-' or x == '': return 0.0
        return float(x) if not pd.isna(x) else 0.0

    excel_balance = []
    excel_interest = []
    
    def get_vals(row_idx):
        row = monthly.iloc[row_idx]
        vals = []
        for x in row[1:]:
            if len(vals) == 24: break
            try:
                v = safe_float(x)
                vals.append(v)
            except:
                pass
        return vals

    excel_balance = get_vals(58)
    excel_interest = get_vals(59)
            
    # Engine Data
    data = get_exact_maple_avenue_proforma()
    model = ProformaModel(**data)
    res = build_120_month_cash_flow(model)
    
    # We need to extract the engine's monthly const_loan_balance.
    # The orchestrator function isn't returning it monthly, but we know the formula.
    # Let's rebuild the engine's monthly interest and balance based on rules.
    engine_draws = [round(x, 0) for x in res["m_const_draws"][:24]]
    const_rate = model.dashboard.construction_debt.interest_rate
    m_engine_balance = []
    m_engine_interest = []
    current_balance = 0.0
    for i in range(24):
        interest = current_balance * (const_rate / 12)
        m_engine_interest.append(round(interest, 0))
        draw = engine_draws[i]
        current_balance += draw + interest
        m_engine_balance.append(round(current_balance, 0))

    if not excel_balance:
        # Fallback if label wasn't found - just print rows 60-75 labels
        print("Couldn't find balance row! Available labels:")
        for idx, row in monthly.iloc[60:75].iterrows():
             print(idx, str(row[0]).strip(), str(row[1]).strip())

    print("\nCumulative Const Loan Balance:")
    print(f"Excel:  {excel_balance}")
    print(f"Engine: {m_engine_balance}")
    
    print("\nMonthly Construction Interest:")
    print(f"Excel:  {excel_interest}")
    print(f"Engine: {m_engine_interest}")

    print("\n--- TASK 2: GP/LP Fallback Logic Math ---")
    gp_cf = [-94438.0, 2327.54, 32913.57, 23424.04, 26193.1, 29045.23, 31982.92, 35008.75, 38125.35, 714030.15]
    lp_cf = [-1227277.33, 22177.3, 313513.01, 41642.73, 46565.5, 51635.96, 56858.54, 62237.78, 67778.4, 2192351.96]
    
    total_eq = abs(gp_cf[0]) + abs(lp_cf[0])
    gp_pct_initial = abs(gp_cf[0]) / total_eq
    lp_pct_initial = abs(lp_cf[0]) / total_eq
    
    print(f"Year 0 GP Contribution: ${abs(gp_cf[0]):,.0f} ({gp_pct_initial:.2%} of total)")
    print(f"Year 0 LP Contribution: ${abs(lp_cf[0]):,.0f} ({lp_pct_initial:.2%} of total)")
    
    print("\nDistributions % (GP / Total):")
    for i in range(1, len(gp_cf)):
        gp_val = gp_cf[i]
        lp_val = lp_cf[i]
        total = gp_val + lp_val
        if total > 0:
            gp_pct = gp_val / total
            print(f"Index {i} (GP ${gp_val:,.0f} / Total ${total:,.0f}) -> GP gets {gp_pct:.2%}")

if __name__ == "__main__":
    run_diagnostic()
