import openpyxl

def check_maple_avenue_financing():
    filepath = "../2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    wb = openpyxl.load_workbook(filepath, data_only=False)
    ws = wb['Sources_Uses_Monthly_CF']
    
    start_col = None
    for col in range(1, 20):
        if ws.cell(row=4, column=col).value == 1:
            start_col = col
            break
            
    if start_col:
        print("Maple Avenue Month 1 Financing Costs Formula:")
        print(ws.cell(row=12, column=start_col).value)

if __name__ == "__main__":
    check_maple_avenue_financing()
