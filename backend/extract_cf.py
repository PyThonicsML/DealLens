import pandas as pd

file = '/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx'

print(f"\n======== {file} ========")
try:
    df_cf = pd.read_excel(file, sheet_name='10_Yr_CF', header=None)
    
    print("\n--- 10_Yr_CF Arrays ---")
    for i, row in df_cf.iterrows():
        row_str = " ".join([str(x).lower() for x in row.values])
        if 'unlevered' in row_str or 'levered' in row_str or 'net operating income' in row_str or 'cash flow after financing' in row_str:
            print(f"Row {i} - {row.values[1]}:")
            for y in range(2, 12):
                print(f"  Yr {y-2}: {row.values[y]}")
            
except Exception as e:
    print("Error:", e)
