# Excel Inputs
dscr_loan_amount = 44506609.7794
annual_rate = 0.05501
amort_years = 30
dscr_minimum = 1.25

# PMT calc functionality
def compute_pmt(rate, periods, present_value):
    return (rate * present_value) / (1 - (1 + rate)**(-periods))

monthly_pmt = compute_pmt(annual_rate/12, amort_years*12, dscr_loan_amount)
annual_debt_service = monthly_pmt * 12

# Back calculation
# DSCR = NOI / Annual Debt Service => NOI = Annual Debt Service * DSCR
excel_back_calc_noi = annual_debt_service * dscr_minimum

print("--- EXCEL BACK-CALCULATION ---")
print(f"DSCR Max Loan Amount:     ${dscr_loan_amount:,.2f}")
print(f"Computed Annual PMT:      ${annual_debt_service:,.2f}")
print(f"Excel Stabilized NOI:     ${excel_back_calc_noi:,.2f}")

# Engine Current Approach
# Let's peek at calculate_egi and how orchestrator sums
# orchestrator.py: 
#   egi_base = calculate_egi(proforma.rent_roll, db)
#   opex_base = calculate_opex(...)
#   stab_egi = egi_base["egi"] * ((1 + db.rent_growth_rate) ** 2)
#   stab_opex = - (opex_base["total_opex"] * ((1 + db.opex_growth_rate) ** 2))
#   stabilized_noi = stab_egi + stab_opex

from app.models.proforma import ProformaModel
from app.services.calculations import calculate_egi, calculate_opex

p_val = {
    "dashboard": {
        "project_title": "Riverside Crossing Validation",
        "address": "123 Main St",
        "city_state_zip": "Riverside Crossing, PA 19460",
        "site_area_sf": 100000,
        "gross_building_area_sf": 200000,
        "acquisition_date": "2026-01-01T00:00:00",
        "hold_period_years": 10,
        "exit_cap_rate": 0.05,
        "vacancy_rate": 0.05,
        "closing_costs": 0.015,
        "am_fee": 0.015,
        "opex_growth_rate": 0.03,
        "rent_growth_rate": 0.03,
        "asset_management_fee_percent": 0.015,
        "capex_reserve_per_unit_per_month": 20.83,
        "other_income_annual": 374400,
        "residential_opex_annual": 1285644.77,
        "commercial_opex_annual": 269350.0,
        "mezz_toggle": True,
        "construction_debt": {
            "max_ltv": 0.65, "max_ltc": 0.80, "min_dscr": 1.25, "min_debt_yield": 0.085,
            "interest_rate": 0.08, "amortization_years": 0, "io_period_months": 24, "loan_fees": 0.01,
            "lender_quoted_amount": 42195333.33
        },
        "permanent_debt": {
            "max_ltv": 0.75, "max_ltc": 0.0, "min_dscr": 1.25, "min_debt_yield": 0.085,
            "interest_rate": 0.05501, "amortization_years": 30.0, "io_period_months": 12, "loan_fees": 0.01
        },
        "mezzanine_debt": {
            "max_ltv": 0.80, "max_ltc": 0.90, "min_dscr": 1.0, "min_debt_yield": 0.07, "interest_rate": 0.14
        },
        "budget": {
            "land_purchase": 5275000.0, "architecture": 3106138.3659,
            "developer_fee_percent": 0.05, "soft_cost_contingency_percent": 0.10,
            "construction_base": 40153090.0, "hard_cost_contingency_percent": 0.05,
            "loan_broker_fee": 0.0, "loan_origination_fees": 1321500.0, "lender_legal": 300000.0,
            "interest_reserve": 4295333.33, "guarantor_fee": 881000.0, "mezz_interest_reserve": 2618000.0,
            "financing_cost_upfront_ratio": 0.5,
            "hard_cost_draws": [860423.36, 1290635.04, 1720846.71, 2151058.39, 2581270.07, 3011481.75, 3441693.43, 3441693.43, 3441693.43, 3441693.43, 3441693.43, 3011481.75, 2581270.07, 2151058.39, 1720846.71, 1720846.71, 1290635.04, 860423.36]
        },
        "phases": [
            {"phase_name": "Acquisition", "start_month": 1, "end_month": 1, "duration_months": 1},
            {"phase_name": "Design", "start_month": 2, "end_month": 2, "duration_months": 1},
            {"phase_name": "Construction", "start_month": 3, "end_month": 20, "duration_months": 18},
            {"phase_name": "Lease-Up", "start_month": 21, "end_month": 26, "duration_months": 6},
            {"phase_name": "Stabilization", "start_month": 27, "end_month": 120, "duration_months": 94}
        ],
        "sponsor_name": "MK", "sponsor_initials": "MK",
        "gp_refi_percent": 0.20, "lp_refi_percent": 0.80, "gp_equity_percent": 0.10, "lp_equity_percent": 0.90,
        "promote_structure": {"hurdles": [
            {"name": "Pref", "is_active": True, "irr_threshold": 0.08, "promote_percent": 0.0, "gp_percent": 0.10, "lp_percent": 0.90},
            {"name": "Residual", "is_active": True, "irr_threshold": 999.0, "promote_percent": 0.40, "gp_percent": 0.46, "lp_percent": 0.54}
        ], "catch_up_active": False}
    },
    "rent_roll": {
        "units": [
            {"type_name": "1 Bedroom", "units": 116, "sf_per_unit": 800, "rent_growth_rate": 0.03, "rent_per_month": 1882},
            {"type_name": "Studio", "units": 20, "sf_per_unit": 600, "rent_growth_rate": 0.03, "rent_per_month": 1650},
            {"type_name": "2 Bedroom", "units": 64, "sf_per_unit": 1000, "rent_growth_rate": 0.03, "rent_per_month": 2500},
            {"type_name": "Commercial", "units": 4, "sf_per_unit": 3167.5, "rent_growth_rate": 0.03, "rent_per_sf_per_year": 25}
        ]
    },
    "financing": {"debt_uses": [], "equity_sources": []}
}
db = ProformaModel(**p_val)

egi_base = calculate_egi(db.rent_roll, db.dashboard)
opex_base = calculate_opex(db.rent_roll, db.dashboard, egi_base)

stab_egi = egi_base["egi"] * ((1 + db.dashboard.rent_growth_rate) ** 2)
stab_opex = - (opex_base["total_opex"] * ((1 + db.dashboard.opex_growth_rate) ** 2))
engine_stabilized_noi = stab_egi + stab_opex

print("\n--- ENGINE CALCULATION ---")
print("Engine applies 2 full years of compounded growth to the base values (`growth ** 2`).")
print(f"Base EGI:                  ${egi_base['egi']:,.2f}")
print(f"Engine Stabilized EGI:     ${stab_egi:,.2f}")
print(f"Base OpEx:                 ${(opex_base['total_opex'] * -1):,.2f}")
print(f"Engine Stabilized OpEx:    ${stab_opex:,.2f}")
print(f"Engine Stabilized NOI:     ${engine_stabilized_noi:,.2f}")

print("\n--- COMPARISON ---")
print(f"Excel Stabilized NOI:      ${excel_back_calc_noi:,.2f}")
print(f"Engine Stabilized NOI:     ${engine_stabilized_noi:,.2f}")
print(f"Difference:                ${engine_stabilized_noi - excel_back_calc_noi:,.2f}")
