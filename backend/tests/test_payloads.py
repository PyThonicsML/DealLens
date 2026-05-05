import os
import requests
import json
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")

API_BASE_URL = "http://localhost:8001/api/v1"

def get_exact_maple_avenue_proforma():
    return {
        "deal_type": "ground_up",
        "dashboard": {
            "project_title": "Maple Avenue Final Validation",
            "address": "123 Elm St",
            "city_state_zip": "Maple Avenue, OH 43017",
            "site_area_sf": 10000,
            "gross_building_area_sf": 50000,
            "acquisition_date": "2025-01-01T00:00:00Z",
            "hold_period_years": 10,
            "sale_month": 120,
            "exit_cap_rate": 0.055,
            "vacancy_rate": 0.05,
            "closing_costs": 0.025, # From test_returns.py: Closing costs 2.5%
            "am_fee": 0.01,
            "opex_growth_rate": 0.03,
            "rent_growth_rate": 0.03,
            "sales_commission_base": 0.05, # From test_returns.py: commission is 5%
            "management_fee_percent": 0.00, # From test_egi_opex.py: explicitly zero
            "capex_reserve_per_unit_per_month": 20.83,
            "other_income_annual": 21055, # From test_egi_opex.py
            "residential_opex_annual": 42920, # From test_egi_opex.py
            "commercial_opex_annual": 7975, # From test_egi_opex.py
            "mezz_toggle": False,
            "construction_debt": {
                "max_ltv": 0.65,
                "max_ltc": 0.60,
                "min_dscr": 1.25,
                "min_debt_yield": 0.085,
                "interest_rate": 0.08,
                "amortization_years": 0,
                "io_period_months": 24,
                "loan_fees": 0.01,
                "lender_quoted_amount": 2370000
            },
            "permanent_debt": {
                "max_ltv": 0.75,
                "max_ltc": 0.80,
                "min_dscr": 1.25,
                "min_debt_yield": 0.085,
                "interest_rate": 0.0575,
                "amortization_years": 30,
                "io_period_months": 12,
                "loan_fees": 0.01,
                "lender_quoted_amount": 2700000
            },
            "mezzanine_debt": {"max_ltv": 0, "max_ltc": 0, "min_dscr": 0, "min_debt_yield": 0, "interest_rate": 0},
            "budget": {
                "land_purchase": 600000.0,
                "land_closing_costs": 33000.0,
                "construction_base": 2475000.0,
                "hard_cost_contingency_percent": 0.05,
                "architecture": 261562.5,
                "developer_fee_percent": 0.05,
                "soft_cost_contingency_percent": 0.10,
                "loan_origination_fees": 264900.0,
                "carry_costs": 0, "broker_commission": 0, "acquisition_fee": 0, 
                "loan_broker_fee": 0, "engineering": 0, 
                "permits": 0, "dd_fees": 0, "impact_fees": 0, "legal": 0, "accounting": 0, 
                "construction_insurance": 0, "re_taxes_during_construction": 0, 
                "developer_overhead": 0, "utilities": 0, "marketing": 0, "lease_up_costs": 0, 
                "demolition": 0, "environmental": 0, "site_clearing": 0, 
                "tenant_improvements": 0, 
                "lender_legal": 0, 
                "interest_reserve": 0, "guarantor_fee": 0, "mezz_interest_reserve": 0,
                "financing_cost_upfront_ratio": 0.5,
                "hard_cost_draws": [53035.71, 79553.57, 106071.43, 132589.29, 159107.14, 185625.0, 212142.86, 212142.86, 212142.86, 212142.86, 212142.86, 185625.0, 159107.14, 132589.29, 106071.43, 106071.43, 79553.57, 53035.71]
            },
            "phases": [
                {"phase_name": "Acquisition", "start_month": 1, "end_month": 1, "duration_months": 1},
                {"phase_name": "Design", "start_month": 2, "end_month": 2, "duration_months": 1},
                {"phase_name": "Construction", "start_month": 3, "end_month": 20, "duration_months": 18},
                {"phase_name": "Lease-Up", "start_month": 21, "end_month": 24, "duration_months": 4},
                {"phase_name": "Stabilization", "start_month": 25, "end_month": 120, "duration_months": 96}
            ],
            "sponsor_name": "Sponsor",
            "sponsor_initials": "MK",
            "gp_refi_percent": 0.36,
            "lp_refi_percent": 0.64,
            "gp_equity_percent": 0.06,
            "lp_equity_percent": 0.94,
            "promote_structure": {
                "hurdles": [
                    {"name": "H1: Pref Return", "is_active": False, "irr_threshold": 0.10, "promote_percent": 0.0, "gp_percent": 0.1, "lp_percent": 0.9},
                    {"name": "H2: 20% IRR", "is_active": False, "irr_threshold": 0.20, "promote_percent": 0.1, "gp_percent": 0.19, "lp_percent": 0.81},
                    {"name": "H3: 30% IRR", "is_active": False, "irr_threshold": 0.30, "promote_percent": 0.2, "gp_percent": 0.28, "lp_percent": 0.72},
                    {"name": "H4: Residual", "is_active": False, "irr_threshold": 999.0, "promote_percent": 0.3, "gp_percent": 0.37, "lp_percent": 0.63}
                ], 
                "catch_up_active": False
            }
        },
        "rent_roll": {
            "units": [
                {"type_name": "1 Bedroom", "units": 8, "sf_per_unit": 800, "rent_growth_rate": 0.03, "rent_per_month": 2000},
                {"type_name": "Commercial", "units": 1, "sf_per_unit": 2000, "rent_growth_rate": 0.03, "rent_per_month": 7500}
            ]
        }
    }

def main():
    supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    auth_response = supabase.auth.sign_in_with_password({
        "email": "user1@deallens.com",
        "password": "Password123!"
    })
    token = auth_response.session.access_token
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Delete existing targeted deal
    deal_to_delete = "0e540a31-8e24-4bbd-b463-099c6717592d"
    del_resp = requests.delete(f"{API_BASE_URL}/deals/{deal_to_delete}", headers=headers)
    if del_resp.status_code == 204:
        print(f"✅ Old deal {deal_to_delete} successfully deleted.")
    else:
        print(f"⚠️ Could not delete old deal (may already be deleted). Status: {del_resp.status_code}")
        
    # 2. Re-create deal
    payload = {
        "name": "Maple Avenue EXACT Validation",
        "description": "Seeded deterministic exact match configuration.",
        "proforma_data": get_exact_maple_avenue_proforma()
    }
    
    response = requests.post(f"{API_BASE_URL}/deals", json=payload, headers=headers)
    if response.status_code != 201:
        print("Failed to create deal")
        return
        
    deal_id = response.json()["id"]
    print(f"✅ Deal created: {deal_id}")
    
    # 3. Calculate
    calc = requests.post(f"{API_BASE_URL}/deals/{deal_id}/calculate", headers=headers)
    data = calc.json()["data"]
    
    print("\n--- EXACT VALIDATION METRICS ---")
    print(f"Project IRR: {data['project_irr'] * 100:.2f}%")
    print(f"GP IRR:      {data['gp_irr'] * 100:.2f}%")
    print(f"Project EM:  {data['project_em']:.2f}x")
    print(f"GP EM:       {data['gp_em']:.2f}x")
    
    # 4. Math Check Budget
    budget = payload["proforma_data"]["dashboard"]["budget"]
    total_hard = budget["construction_base"] * 1.05
    dev_fee = total_hard * 0.05
    total_soft = (budget["architecture"] + dev_fee) * 1.10
    total_budget = total_hard + total_soft + 633000 + budget["loan_origination_fees"]
    print(f"Total Uses:  ${total_budget:,.0f}")
    print("\nCheck Results:")
    print(f"http://localhost:3000/deals/{deal_id}/results")

if __name__ == "__main__":
    main()
