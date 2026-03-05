import openpyxl

def check_phx_perms():
    p_file = "../2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    wb = openpyxl.load_workbook(p_file, data_only=True)
    ws = wb['Sources_Uses_Monthly_CF']
    
    perm_row = None
    for row in range(1, 150):
        val = ws.cell(row=row, column=2).value
        valid_strs = ["PERM", "PERMANENT"]
        if isinstance(val, str) and any(s in val.upper() for s in valid_strs) and "FUNDING" in val.upper():
            perm_row = row
            break
            
    if perm_row:
        print(f"Found Perm Loan Funding at row {perm_row}")
        for col in range(3, 40):
            val = ws.cell(row=perm_row, column=col).value
            if isinstance(val, (int, float)) and val > 0:
                print(f"Perm Loan Funding happens at Column {col} (Month {col-2})")
                print(f"Amount: {val}")
                break

if __name__ == "__main__":
    check_phx_perms()
