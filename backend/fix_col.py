import openpyxl
filepath = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
wb = openpyxl.load_workbook(filepath, data_only=True)
ws = wb['Sources_Uses_Monthly_CF']

for r in range(1, 6):
    for c in range(1, 6):
        print(f"Row {r} Col {c}: {ws.cell(row=r, column=c).value}")
