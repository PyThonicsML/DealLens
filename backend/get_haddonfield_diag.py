import openpyxl
from reseed_exact import get_exact_maple_avenue_proforma
from compare_both_truth import get_exact_maple_avenue_proforma as ref_maple_avenue

h_data = ref_maple_avenue()
h_data['dashboard']['budget']['interest_reserve'] = 33336
h_data['dashboard']['budget']['financing_cost_upfront_ratio'] = 0.5

budget = h_data['dashboard']['budget']

# 1. Financing Costs
financing_upfront_ratio = budget.get("financing_cost_upfront_ratio", 0.5)
loan_origination_fees = budget.get("loan_origination_fees", 0)
interest_reserve = budget.get("interest_reserve", 0)
guarantor_fee = budget.get("guarantor_fee", 0)
mezz_reserve = budget.get("mezz_interest_reserve", 0)

financing_fees_total = loan_origination_fees + interest_reserve + guarantor_fee + mezz_reserve
m1_financing = financing_fees_total * financing_upfront_ratio

print(f"Payload Financing Upfront Ratio: {financing_upfront_ratio}")
print(f"Payload Total Financing Fees: {financing_fees_total}")
print(f"Payload M1 Financing Portion: {m1_financing}")

# 2. Hard Costs
construction_base = budget.get("construction_base", 0)
hard_contingency = budget.get("hard_cost_contingency_percent", 0) * construction_base
hard_costs_total = construction_base + hard_contingency

print(f"Payload Hard Cost Total: {hard_costs_total}")

# Excel Hard Cost total
filepath = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
wb = openpyxl.load_workbook(filepath, data_only=True)
ws = wb["Budget"]

for row in range(1, 100):
    val = ws.cell(row=row, column=2).value
    if val and "Total Hard Costs" in str(val):
        print(f"Excel Budget Total Hard Costs (Row {row}): {ws.cell(row=row, column=3).value}")
        break
