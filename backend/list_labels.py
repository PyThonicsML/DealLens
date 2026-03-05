import openpyxl

def list_labels():
    p_file = "../2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    wb = openpyxl.load_workbook(p_file, data_only=True)
    ws = wb['Sources_Uses_Monthly_CF']
    
    for row in range(100, 160):
        v1 = ws.cell(row=row, column=1).value
        v2 = ws.cell(row=row, column=2).value
        print(f"Row {row}: Col A='{v1}' | Col B='{v2}'")

if __name__ == "__main__":
    list_labels()
