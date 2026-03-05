import openpyxl

def check_phx_returns():
    p_file = "../2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    wb = openpyxl.load_workbook(p_file, data_only=True)
    
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        for row in range(1, 50):
            for col in range(1, 20):
                val = ws.cell(row=row, column=col).value
                if isinstance(val, str) and ("IRR" in val.upper() or "EQUITY MULTIPLE" in val.upper()):
                    print(f"[{sheet_name}] Found '{val}' at R{row} C{col}")
                    for i in range(1, 4):
                        adj = ws.cell(row=row, column=col+i).value
                        if isinstance(adj, (int, float)):
                            print(f"  -> {adj}")

if __name__ == "__main__":
    check_phx_returns()
