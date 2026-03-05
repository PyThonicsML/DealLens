import pandas as pd
import json
import math

def safe_float(x):
    if isinstance(x, str):
        x = x.strip().replace(',', '').replace('$', '').replace('(', '-').replace(')', '')
        if x == '-' or x == '': return 0.0
    return float(x) if not pd.isna(x) else 0.0

def run_extraction():
    file_path = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    
    print("Loading Excel file...")
    # We will read all available columns natively without enforcing usecols
    monthly = pd.read_excel(file_path, sheet_name="Sources_Uses_Monthly_CF", header=None)
    print("Excel loaded. Extracting matrix...")
    
    # We want to map standard labels to their 120-month arrays
    truth_matrix = {}
    
    # Define the exact row indices based on our previous diagnostics 
    # and visual inspection of typical models. We will search for them dynamically.
    
    target_labels = {
        "Land Costs": ["Land Costs"],
        "Soft Costs": ["Soft"],
        "Financing Costs": ["Financing Costs"],
        "Hard Costs": ["Hard Costs"],
        "NOI": ["Net Operating Income"],
        "AM Fee": ["Asset Management"],
        "CapEx": ["CAPEX"],
        "Sale Proceeds": ["Net Sale"],
        "Unlevered CF": ["Net Unlevered"],
        "Const Draws": ["Construction Draw"],
        "Const Balance": ["CONSTRUCTION LOAN", "Loan Balance"], # Needs special handling to pick the right one
        "Const Interest": ["CONSTRUCTION LOAN", "Interest Payment"],
        "Const Payoff": ["Repayment"],
        "Net Const CF": ["Net Construction"],
        "Perm Funding": ["Loan Funding"],
        "Perm Service": ["Monthly Payment"],
        "Perm Balance": ["PERMANENT LOAN", "Loan Balance"],
        "Perm Interest": ["PERMANENT LOAN", "Interest Payment"],
        "Perm Principal": ["Principal Payment"],
        "Perm Payoff": ["Balloon"],
        "Net Perm CF": ["Net Permanent"],
        "Levered CF": ["Net Levered"],
        "GP CF": ["GP Distribution", "Sponsor"], # Might need adjustment
        "LP CF": ["LP Distribution", "Investor"]   # Might need adjustment
    }
    
    # Let's do a smart extraction. We iterate down the rows. 
    # If a row label matches one of our targets, we extract columns 1 through 120.
    
    # Track the current main section (e.g. CONSTRUCTION LOAN, PERMANENT LOAN)
    # because 'Loan Balance' appears multiple times.
    current_section = ""
    
    # We start searching around row 15 where the data usually begins
    for idx, row in monthly.iterrows():
        # Build a composite label from the first 3 columns
        col0 = str(row[0]).strip() if not pd.isna(row[0]) else ""
        col1 = str(row[1]).strip() if not pd.isna(row[1]) else ""
        col2 = str(row[2]).strip() if not pd.isna(row[2]) else ""
        
        # If it's a section header (usually all caps in col 1)
        if col1.isupper() and len(col1) > 3:
            current_section = col1
            
        full_label = f"{col0} {col1} {col2}".strip()
        
        # Extract 120 months of data. The data usually starts in column 1 or 2 depending on indent.
        # Assuming month 1 is in column 2 (index 2) based on earlier runs showing row[1:25] for 24 months.
        # Actually in diagnostic_3, we used row[1:] meaning month 1 was in index 1.
        # Let's test by finding the 'Month' header row.
        pass

    # Actually, finding the exact start column is critical.
    # Let's find the row that contains '1' to '120'
    start_col_idx = 0
    for idx, row in monthly.iloc[0:20].iterrows():
        try:
            row_list = list(row)
            if 1 in row_list and 2 in row_list and 3 in row_list:
                start_col_idx = row_list.index(1)
                print(f"Found Month 1 at column index {start_col_idx}")
                break
        except:
            pass

    if start_col_idx == 0:
        # Fallback to column 1
        start_col_idx = 1
        print("Could not find explicit Month header. Defaulting to column index 1.")

    for idx, row in monthly.iterrows():
        col0 = str(row[0]).strip() if not pd.isna(row[0]) else ""
        col1 = str(row[1]).strip() if not pd.isna(row[1]) else ""
        
        if col1.isupper() and len(col1) > 3:
            current_section = col1
            
        for key, aliases in target_labels.items():
            if key in truth_matrix: 
                continue # Already found
                
            matched = False
            if len(aliases) == 1:
                if aliases[0].lower() in col1.lower() or aliases[0].lower() in col0.lower():
                    matched = True
            elif len(aliases) == 2:
                # E.g. ["CONSTRUCTION LOAN", "Loan Balance"]
                if current_section == aliases[0] and (aliases[1].lower() in col1.lower() or aliases[1].lower() in col0.lower()):
                    matched = True
                    
            if matched:
                vals = []
                for i in range(120):
                    col_idx = start_col_idx + i
                    if col_idx < len(row):
                        vals.append(safe_float(row[col_idx]))
                    else:
                        vals.append(0.0)
                truth_matrix[key] = vals
                print(f"Extracted {key} from row {idx} ({col1})")
                
    # Also extract Total Project Costs array if it exists
    for idx, row in monthly.iterrows():
        col1 = str(row[1]).strip() if not pd.isna(row[1]) else ""
        if "Total Project Costs" in col1:
             vals = []
             for i in range(120):
                  col_idx = start_col_idx + i
                  if col_idx < len(row):
                       vals.append(safe_float(row[col_idx]))
                  else:
                       vals.append(0.0)
             truth_matrix["Total Dev Costs"] = vals
             print(f"Extracted Total Dev Costs from row {idx} ({col1})")
             break

    # Save to JSON
    out_path = "/Users/jasondavitt/Desktop/Deallens_the reference/backend/maple_avenue_120_truth.json"
    with open(out_path, "w") as f:
        json.dump(truth_matrix, f, indent=2)
        
    print(f"\nSuccessfully extracted {len(truth_matrix)} arrays to {out_path}")

if __name__ == "__main__":
    run_extraction()
