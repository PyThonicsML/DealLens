import sys
import pandas as pd
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from reseed_exact import get_exact_maple_avenue_proforma

# 1. Maple Avenue Target Arrays from Excel 10_Yr_CF
EXCEL_PROJECT_CF = [-1321715.33, -402639.06, 394426.58, 65066.77, 72758.60, 80681.19, 88841.46, 97246.53, 105903.75, 2906382.11]

# Extracted GP/LP targets when hurdles are mathematically OFF in the Excel
EXCEL_GP_CF = [-94438.00, 2327.54, 32913.57, 23424.04, 26193.10, 29045.23, 31982.92, 35008.75, 38125.35, 714030.15]
EXCEL_LP_CF = [-1227277.33, 22177.30, 313513.01, 41642.73, 46565.50, 51635.96, 56858.54, 62237.78, 67778.40, 2192351.96]

def run_diagnostic():
    data = get_exact_maple_avenue_proforma()
    model = ProformaModel(**data)
    res = build_120_month_cash_flow(model)

    print("\n--- ISSUE A: PROJECT LEVERED CF COMPARISON ---")
    engine_cf = res["levered_cf"]
    for i in range(10):
        diff = engine_cf[i] - EXCEL_PROJECT_CF[i]
        match = "✅" if abs(diff) < 100 else "❌"
        print(f"Year {i+1}: Excel ${EXCEL_PROJECT_CF[i]:>11,.0f} | Engine ${engine_cf[i]:>11,.0f} | Diff: ${diff:>9,.0f} {match}")

    print("\n--- MONTHLY BREAKDOWN FOR MISMATCHED YEARS ---")
    for i in range(10):
        diff = engine_cf[i] - EXCEL_PROJECT_CF[i]
        if abs(diff) >= 100:
            print(f"\n--- YEAR {i+1} MONTHLY DEEP DIVE ---")
            start = i * 12
            end = start + 12
            print(f"{'M':>3} | {'NOI':>9} | {'DevCosts':>10} | {'ConstDraws':>11} | {'ConstInt':>9} | {'PermSvc':>9} | {'Net CF':>10}")
            for m in range(start, end):
                net = res["m_levered_cf"][m]
                print(f"{m+1:>3} | ${res['noi'][i]/12:>8,.0f} | ${res['m_dev_costs'][m]:>9,.0f} | ${res['m_const_draws'][m]:>10,.0f} | ${res['m_const_interest'][m]:>8,.0f} | ${0:>8,.0f} | ${net:>9,.0f}")

    print("\n--- ISSUE B: GP / LP TARGET ARRAYS ---")
    print("Excel GP CF (Hurdles Off):")
    print([round(val, 2) for val in EXCEL_GP_CF])
    print("\nExcel LP CF (Hurdles Off):")
    print([round(val, 2) for val in EXCEL_LP_CF])

if __name__ == "__main__":
    run_diagnostic()
