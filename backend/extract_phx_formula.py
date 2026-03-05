import openpyxl

def check_all_financing_formulas():
    filepath = "../2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    wb = openpyxl.load_workbook(filepath, data_only=False)
    ws = wb['Sources_Uses_Monthly_CF']
    
    start_col = None
    for col in range(1, 20):
        if ws.cell(row=4, column=col).value == 1:
            start_col = col
            break
            
    if not start_col:
        print("Start col not found")
        return

    print("--- FINANCING COSTS ROW (ROW 12) FORMULAS ---")
    for i in range(120):
        col = start_col + i
        val = ws.cell(row=12, column=col).value
        # In data_only=False, val is the formula string if it's a formula, or numeric value
        # Skip empty or literal zero
        if val is not None and val != 0 and val != "=0" and val != "":
            print(f"Month {i+1} (Col {col}): {val}")

if __name__ == "__main__":
    check_all_financing_formulas()
