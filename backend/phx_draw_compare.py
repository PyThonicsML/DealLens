import json
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow

def show_phx_draws():
    p_data = {
        "dashboard": {
            "project_title": "Riverside Crossing Validation",
            "address": "123 Main St",
            "city_state_zip": "Riverside Crossing, PA 19460",
            "site_area_sf": 100000,
            "gross_building_area_sf": 200000,
            "acquisition_date": "2026-01-01T00:00:00",
            "hold_period_years": 10,
            "sale_month": 120,
            "exit_cap_rate": 0.055, 
            "vacancy_rate": 0.05,
            "closing_costs": 0.025,
            "am_fee": 0.01,
            "opex_growth_rate": 0.03,
            "rent_growth_rate": 0.03,
            "sales_commission_base": 0.01,
            "management_fee_percent": 0.0,
            "capex_reserve_per_unit_per_month": 20.83,
            "other_income_annual": 374400,
            "residential_opex_annual": 1285644.77,
            "commercial_opex_annual": 269350.0,
            "mezz_toggle": True,
            "construction_debt": {
                "max_ltv": 0.65, "max_ltc": 0.80, "min_dscr": 1.25, "min_debt_yield": 0.085,
                "interest_rate": 0.08, "amortization_years": 0, "io_period_months": 24, "loan_fees": 0.01
            },
            "permanent_debt": {
                "max_ltv": 0.75, "max_ltc": 0.0, "min_dscr": 1.25, "min_debt_yield": 0.085,
                "interest_rate": 0.05501, "amortization_years": 30.0, "io_period_months": 12, "loan_fees": 0.01
            },
            "mezzanine_debt": {
                "max_ltv": 0.80, "max_ltc": 0.90, "min_dscr": 1.0, "min_debt_yield": 0.07, "interest_rate": 0.14
            },
            "budget": {
                "land_purchase": 5275000.0,
                "carry_costs": 0.0, "broker_commission": 0.0, "acquisition_fee": 0.0, "land_closing_costs": 0.0, "loan_broker_fee": 0.0,
                "architecture": 3106138.3659,
                "engineering": 0.0, "permits": 0.0, "dd_fees": 0.0, "impact_fees": 0.0, "legal": 0.0, "accounting": 0.0,
                "construction_insurance": 0.0, "re_taxes_during_construction": 0.0,
                "developer_fee_percent": 0.05,
                "developer_overhead": 0.0, "utilities": 0.0, "marketing": 0.0, "lease_up_costs": 0.0,
                "soft_cost_contingency_percent": 0.10,
                "demolition": 0.0, "environmental": 0.0, "site_clearing": 0.0, "off_site_improvements": 0.0,
                "construction_base": 40153090.0,
                "tenant_improvements": 0.0,
                "hard_cost_contingency_percent": 0.05,
                "loan_origination_fees": 0.0,
                "lender_legal": 0.0,
                "interest_reserve": 9415833.333333334,
                "guarantor_fee": 0.0,
                "mezz_interest_reserve": 0.0,
                "financing_cost_upfront_ratio": 0.5,
                "hard_cost_draws": [860423.36, 1290635.04, 1720846.71, 2151058.39, 2581270.07, 3011481.75, 3441693.43, 3441693.43, 3441693.43, 3441693.43, 3441693.43, 3011481.75, 2581270.07, 2151058.39, 1720846.71, 1720846.71, 1290635.04, 860423.36]
            },
            "phases": [
                {"phase_name": "Acquisition", "start_month": 1, "end_month": 1, "duration_months": 1},
                {"phase_name": "Design", "start_month": 2, "end_month": 2, "duration_months": 1},
                {"phase_name": "Construction", "start_month": 3, "end_month": 26, "duration_months": 24},
                {"phase_name": "Lease-Up", "start_month": 27, "end_month": 32, "duration_months": 6},
                {"phase_name": "Stabilization", "start_month": 33, "end_month": 120, "duration_months": 88}
            ],
            "sponsor_name": "MK",
            "sponsor_initials": "MK",
            "gp_refi_percent": 0.20, "lp_refi_percent": 0.80, "gp_equity_percent": 0.10, "lp_equity_percent": 0.90,
            "promote_structure": {
                "hurdles": [
                    {"name": "Pref", "is_active": True, "irr_threshold": 0.08, "promote_percent": 0.0, "gp_percent": 0.10, "lp_percent": 0.90},
                    {"name": "Tier 2", "is_active": True, "irr_threshold": 0.15, "promote_percent": 0.15, "gp_percent": 0.235, "lp_percent": 0.765},
                    {"name": "Tier 3", "is_active": True, "irr_threshold": 0.20, "promote_percent": 0.25, "gp_percent": 0.325, "lp_percent": 0.675},
                    {"name": "Residual", "is_active": True, "irr_threshold": 999.0, "promote_percent": 0.40, "gp_percent": 0.46, "lp_percent": 0.54}
                ],
                "catch_up_active": False
            }
        },
        "rent_roll": {
            "units": [
                {"type_name": "1 Bedroom", "units": 116, "sf_per_unit": 800, "rent_growth_rate": 0.03, "rent_per_month": 1882},
                {"type_name": "Studio", "units": 20, "sf_per_unit": 600, "rent_growth_rate": 0.03, "rent_per_month": 1650},
                {"type_name": "2 Bedroom", "units": 64, "sf_per_unit": 1000, "rent_growth_rate": 0.03, "rent_per_month": 2500},
                {"type_name": "Commercial", "units": 4, "sf_per_unit": 3167.5, "rent_growth_rate": 0.03, "rent_per_sf_per_year": 25}
            ]
        }
    }
    
    p_model = ProformaModel(**p_data)
    engine_res = build_120_month_cash_flow(p_model)
    engine_draws = engine_res["m_const_draws"]
    
    with open("riverside_120_truth.json", "r") as f:
        truth = json.load(f)
    excel_draws = truth.get("Construction Draw", [0]*120)
    
    print("--- Riverside Crossing Construction Draws (M3 - M20) ---")
    print(f"{'Month':<6} | {'Excel':<15} | {'Engine':<15} | {'Delta':<15}")
    print("-" * 60)
    for m in range(2, 20): # M3 is index 2
        excel_val = excel_draws[m]
        engine_val = engine_draws[m]
        delta = excel_val - engine_val
        print(f"M{m+1:<5} | ${excel_val:,.2f}{'':<4} | ${engine_val:,.2f}{'':<4} | ${delta:,.2f}")

if __name__ == "__main__":
    show_phx_draws()
