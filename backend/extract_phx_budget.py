import openpyxl

def extract_budget_financing():
    filepath = "../2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    wb = openpyxl.load_workbook(filepath, data_only=True)
    
    # Assuming the tab is named 'Budget'
    if 'Budget' in wb.sheetnames:
        ws = wb['Budget']
        print("--- PHOENIXVILLE BUDGET TAB ---")
        for row in range(40, 60):
            label = ws.cell(row=row, column=2).value
            val = ws.cell(row=row, column=3).value
            
            val_str = f"${val:,.2f}" if isinstance(val, (int, float)) else str(val)
            print(f"Row {row} | {label}: {val_str}")
    else:
        print("Tab 'Budget' not found. Available tabs:", wb.sheetnames)

if __name__ == "__main__":
    extract_budget_financing()
