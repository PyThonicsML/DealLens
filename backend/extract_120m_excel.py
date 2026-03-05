import pandas as pd

try:
    path = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    df = pd.read_excel(path, sheet_name="Sources_Uses_Monthly_CF", header=None)
    
    # Row 51 is Net Unlevered Cash flow
    row_51 = df.iloc[51].values
    unlevered_120 = []
    for val in row_51[2:122]:
        try:
            unlevered_120.append(float(val))
        except:
            unlevered_120.append(0.0)
            
    print("m_unlevered_cf_excel = [")
    for i in range(0, 120, 10):
        chunk = ", ".join([f"{x:.2f}" for x in unlevered_120[i:i+10]])
        print(f"    {chunk},")
    print("]\n")

    # Row 88 is Levered Before-Tax CF
    row_88 = df.iloc[88].values
    levered_120 = []
    for val in row_88[2:122]:
        try:
            levered_120.append(float(val))
        except:
            levered_120.append(0.0)
            
    print("m_levered_cf_excel = [")
    for i in range(0, 120, 10):
        chunk = ", ".join([f"{x:.2f}" for x in levered_120[i:i+10]])
        print(f"    {chunk},")
    print("]\n")

except Exception as e:
    print("Error:", e)
