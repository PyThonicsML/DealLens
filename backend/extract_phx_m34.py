import openpyxl

def extract_specific_window():
    filepath = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Riverside Crossing.xlsx"
    print(f"Loading '{filepath}'...")
    wb = openpyxl.load_workbook(filepath, data_only=True)
    ws = wb['Sources_Uses_Monthly_CF']

    # Column D (4) is Month 1.
    # Month 33 -> Col 4 + 32 = 36
    # Month 34 -> Col 4 + 33 = 37
    # Month 35 -> Col 4 + 34 = 38
    # Month 36 -> Col 4 + 35 = 39

    target_months = [(33, 36), (34, 37), (35, 38), (36, 39)]

    print("\n--- PHOENIXVILLE MONTHS 33-36 (ROWS 64-80) ---")
    header_str = f"{'Row':<4} | {'Label (Col B)':<30} |"
    for m, col in target_months:
        header_str += f" Month {m:<2} |"
    print(header_str)
    print("-" * 100)

    for r in range(64, 81):
        label = str(ws.cell(row=r, column=2).value or "").strip()
        if not label:
            continue
            
        row_str = f"{r:<4} | {label[:28]:<30} |"
        for m, col in target_months:
            val = ws.cell(row=r, column=col).value
            if val is None:
                val = 0.0
            row_str += f" {val:>8,.0f} |"
        print(row_str)

if __name__ == "__main__":
    extract_specific_window()
