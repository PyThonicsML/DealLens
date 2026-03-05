import openpyxl

def extract_m1_breakdown():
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
        
    print(f"--- PHOENIXVILLE MONTH 1 DISBURSEMENT BREAKDOWN ---")
    
    # Rows 8 through 12 are the subcategories of Total Disbursement (Row 13)
    for row in range(8, 13):
        label = ws.cell(row=row, column=2).value
        # If it's the S-Curve row (9), skip or print
        val = ws.cell(row=row, column=start_col).value
        # Handle Nones
        val = val if val is not None else 0.0
        
        # Only print if it has a label
        if label:
            print(f"{label}: ${val:,.2f}")
            
    # Print the total to verify it matches
    total_val = ws.cell(row=13, column=start_col).value
    total_val = total_val if total_val is not None else 0.0
    print("-" * 50)
    print(f"Total Disbursement (Row 13): ${total_val:,.2f}")

if __name__ == "__main__":
    extract_m1_breakdown()
