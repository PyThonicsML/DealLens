import openpyxl

def extract_draw_array(filepath, sheet_name="Sources_Uses_Monthly_CF", keyword="Construction Loan Draws", num_months=24):
    wb = openpyxl.load_workbook(filepath, data_only=True)
    if sheet_name not in wb.sheetnames:
        print(f"Sheet {sheet_name} not found in {filepath}")
        return []
    
    ws = wb[sheet_name]
    row_idx = None
    for row in range(1, 100):
        cell_val = ws.cell(row=row, column=2).value # Usually labels are in col B
        if cell_val and isinstance(cell_val, str) and keyword.lower() in cell_val.lower():
            row_idx = row
            break
            
    if not row_idx:
        # Try col A
        for row in range(1, 100):
            cell_val = ws.cell(row=row, column=1).value
            if cell_val and isinstance(cell_val, str) and keyword.lower() in cell_val.lower():
                row_idx = row
                break
                
    if not row_idx:
        print(f"Could not find row '{keyword}' in {filepath}")
        return []
        
    start_col = None
    # Find Month 1 column (usually labeled 1)
    for col in range(1, 20):
        val = ws.cell(row=3, column=col).value # Header row is typically row 3 or 4
        if val == 1:
            start_col = col
            break
            
    if not start_col:
        start_col = 3 # fallback guessing column C or D
        
    draws = []
    # Just grab columns arbitrarily to find the array
    # The user said months 1-24
    # The actual data might be indexed horizontally.
    # Let's just grab the whole row after the label and filter out Nones
    raw_vals = []
    for col in range(2, 40):
        v = ws.cell(row=row_idx, column=col).value
        if isinstance(v, (int, float)):
            raw_vals.append(v)
            
    # Sometimes it might pad with zeros. Let's return the first 26 values just in case
    return raw_vals[:30]

if __name__ == "__main__":
    import json
    
    h_file = "../2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    p_file = "../2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    
    # Try a few keywords
    for kw in ["Construction Loan Draws", "Hard Costs"]:
        h_draws = extract_draw_array(h_file, keyword=kw)
        p_draws = extract_draw_array(p_file, keyword=kw)
        print(f"--- keyword: {kw} ---")
        print(f"Maple Avenue ({len(h_draws)}):", [round(x, 2) for x in h_draws])
        print(f"Riverside Crossing ({len(p_draws)}):", [round(x, 2) for x in p_draws])
