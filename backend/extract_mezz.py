import openpyxl

wb = openpyxl.load_workbook("/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx", data_only=True)
sheet = wb['Sources_Uses_Monthly_CF']

# Find Mezzanine Loan row
mezz_row = None
for r in range(1, 150):
    val = sheet.cell(row=r, column=2).value # Column B
    if isinstance(val, str) and "mezzanine" in val.lower() and "loan" in val.lower():
        # Could be funding or payoff. Let's print the entire block to be sure.
        mezz_row = r
        break

if not mezz_row:
    # Try another search
    for r in range(1, 150):
        val = sheet.cell(row=r, column=2).value
        if isinstance(val, str) and "mezz" in val.lower():
            print(f"Mezz candidate at row {r}: {val}")

# We want to find the exact months where Mezzanine draws occur
# Typically, months start from column D (Month 1), E (Month 2), etc.
print("--- EXACT MEZZANINE DRAWS ---")
for r in range(50, 90):
    val_b = sheet.cell(row=r, column=2).value
    if isinstance(val_b, str) and "mezz" in val_b.lower() and "loan" in val_b.lower():
        print(f"Row {r}: {val_b}")
        # Look across months 1-120 (Cols D through D+120)
        draws = []
        for m in range(1, 121):
            col_idx = 3 + m # Col D is 4. wait, D is 4 ... C is 3. Yes, 3+1 = 4 = D. Month 1 is col D?
            val = sheet.cell(row=r, column=col_idx).value
            
            # Let's verify headers just in case
            if m == 1:
                header = sheet.cell(row=5, column=col_idx).value # assuming month headers are around row 5
                # print(f"Col {col_idx} header: {header}")
            
            if val and isinstance(val, (int, float)) and abs(val) > 0.1:
                draws.append((m, val))
        
        if draws:
            print(f"Values found in row {r}:")
            for m, amt in draws:
                print(f"  Month {m}: ${amt:,.2f}")
    
