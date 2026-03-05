import pandas as pd
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from reseed_exact import get_exact_maple_avenue_proforma

def run_diagnostic():
    file_path = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    
    pd.set_option('display.max_rows', 100)
    pd.set_option('display.max_columns', 30)

    print("\n================ DIAGNOSTIC 1: CONSTRUCTION DRAWS ================\n")
    monthly = pd.read_excel(file_path, sheet_name="Sources_Uses_Monthly_CF", header=None)
    # Print the left side of the Sources and Uses to find the Debt rows
    print(monthly.iloc[35:65, 0:26].dropna(how='all', axis=1))

    print("\n================ DIAGNOSTIC 2: STABILIZED EXPENSES ================\n")
    annual = pd.read_excel(file_path, sheet_name="10_Yr_CF", header=None)
    # Print the Middle section of the 10 yr CF to find the gap between NOI and Unlevered CF
    print(annual.iloc[15:55, 0:13].dropna(how='all', axis=1))

if __name__ == "__main__":
    run_diagnostic()
