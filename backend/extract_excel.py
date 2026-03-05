import pandas as pd

excel_path = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"

# Month 1 is column C? No, C is month 1. C=2 (0-indexed). Python pandas header=None.
# Let's just print row 57 columns 2 to 30.
try:
    df = pd.read_excel(excel_path, sheet_name="Sources_Uses_Monthly_CF", header=None)
    row_57 = df.iloc[57].values
    
    draws = []
    for val in row_57[2:30]:
        try:
            draws.append(float(val))
        except:
            pass
            
    non_zero = [v for v in draws if v > 0]
    total = sum(non_zero)
    print("Non zero draws:", len(non_zero))
    
    weights = [v / total for v in non_zero]
    print(f"EXCEL_S_CURVE = {weights}\n")
    
    # Also extract Row 51: Net Unlevered Cash flow to check the absolute array
    row_51 = df.iloc[51].values
    unlevered = []
    for val in row_51[2:20]: # First 18 months
        try:
            unlevered.append(float(val))
        except:
            pass
    print("Excel Unlevered CF First 18M:", unlevered)
    
    # Also Extract Row 64: levered cash flow
    row_64 = df.iloc[64].values
    levered = []
    for val in row_64[2:20]:
        try:
            levered.append(float(val))
        except:
            pass
    print("Excel Levered CF First 18M:", levered)
    
    # Also Extract Row 62: Equity Draw
    row_61 = df.iloc[61].values
    equity = []
    for val in row_61[2:20]:
        try:
            equity.append(float(val))
        except:
            pass
    print("Excel Row 61 First 18M:", equity)
    
    # Let's just print the labels of rows 80-95 to map it
    for idx in range(80, 95):
        print(f"Row {idx}: {df.iloc[idx].values[1]}")
        
    # Also extract Row 81 (Total Equity Draw)
    row_81 = df.iloc[81].values
    equity_target = []
    for val in row_81[2:20]:
        try:
            equity_target.append(float(val))
        except:
            pass
    print("Row 83 Total Equity First 18M:", equity_target)
    
except Exception as e:
    print("Error:", e)
