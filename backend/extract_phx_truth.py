import openpyxl
import json
import os

def extract_truth_matrix():
    filepath = "../2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    wb = openpyxl.load_workbook(filepath, data_only=True)
    ws = wb['Sources_Uses_Monthly_CF']
    
    # Identify the starting column for Month 1
    start_col = None
    for col in range(1, 20):
        if ws.cell(row=4, column=col).value == 1:
            start_col = col
            break
            
    if not start_col:
        print("Could not find Month 1 column.")
        return
        
    # Explicit row mapping based on our label scan
    row_map = {
        "Total Disbursement": 13,
        "Effective Gross Income": 35,
        "Total Operating Expenses": 40,
        "Net Operating Income": 42,
        "Net Unlevered Cash Flow": 52,
        "Construction Draw": 58,
        "Const Loan Balance": 59,
        "Const Interest Payment": 60,
        "Perm Loan Funding": 65,
        "Perm Monthly Payment": 66,
        "Mezz Draw": 75,
        "Mezz Repayment": 78,
        "Net Levered Cash Flow": 88,
        "GP Net Cash Flow": 143,
        "LP Net Cash Flow": 144
    }
    
    matrix = {}
    missing_cache = False
    
    for label, r in row_map.items():
        arr = []
        for c in range(start_col, start_col + 120):
            val = ws.cell(row=r, column=c).value
            
            if val is None:
                # In empty periods it might be None, but if month 1 NOI is None it might just be blank
                # However, Levered CF row 88 month 1 should absolutely not be None (it should be negative cost).
                # If we see None in month 1 of un-levered or levered CF, the cache might be missing.
                pass
                
            arr.append(val if val is not None else 0.0)
            
        matrix[label] = arr
        
        # Check for missing cache on critical line Levered CF month 1
        if label == "Net Levered Cash Flow" and matrix[label][0] == 0.0:
            val_raw = ws.cell(row=r, column=start_col).value
            if val_raw is None:
                missing_cache = True
                
    if missing_cache:
        print("CRITICAL WARNING: The data_only=True extraction returned None for Net Levered Cash Flow Month 1.")
        print("This means Excel has not cached the formulas. Please open the file in Excel, press Save, and close.")
        
    out_path = "riverside_120_truth.json"
    with open(out_path, "w") as f:
        json.dump(matrix, f, indent=2)
        
    print(f"Successfully extracted full 120-month matrix to {out_path}.")
    
if __name__ == "__main__":
    extract_truth_matrix()
