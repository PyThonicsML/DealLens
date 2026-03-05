import openpyxl

wb = openpyxl.load_workbook("/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx", data_only=True)
sheet = wb['Dashboard']

print("--- Permanent Debt Assumptions (Dashboard I30:P45) ---")
for r in range(30, 46):
    row_vals = []
    for c in range(9, 17): # Columns I to P
        val = sheet.cell(row=r, column=c).value
        # format properly
        if isinstance(val, float):
            row_vals.append(f"{val:.4f}")
        else:
            row_vals.append(str(val))
    print(f"Row {r}: " + " | ".join(row_vals))
