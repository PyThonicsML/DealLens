import os
import requests
from dotenv import load_dotenv
from supabase import create_client

# Load environment variables
load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")

API_BASE_URL = "http://localhost:8001/api/v1"

def get_valid_maple_avenue_proforma():
    return {
        "dashboard": {
            "project_title": "Maple Avenue Test Deal",
            "address": "123 Elm St",
            "city_state_zip": "Maple Avenue, NJ 08033",
            "site_area_sf": 10000,
            "gross_building_area_sf": 50000,
            "acquisition_date": "2025-01-01T00:00:00Z",
            "hold_period_years": 10,
            "sale_month": 120,
            "exit_cap_rate": 0.05,
            "vacancy_rate": 0.05,
            "closing_costs": 0.02,
            "am_fee": 0.01,
            "opex_growth_rate": 0.03,
            "rent_growth_rate": 0.03,
            "sales_commission_base": 0.05,
            "management_fee_percent": 0.045,
            "capex_reserve_per_unit_per_month": 0,
            "other_income_annual": 0,
            "residential_opex_annual": 0,
            "commercial_opex_annual": 0,
            "mezz_toggle": False,
            "construction_debt": {"max_ltv": 0.65, "max_ltc": 0.8, "min_dscr": 1.25, "min_debt_yield": 0.08, "interest_rate": 0.06},
            "permanent_debt": {"max_ltv": 0.75, "max_ltc": 0, "min_dscr": 1.25, "min_debt_yield": 0.08, "interest_rate": 0.05},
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
                # Zeros for the rest
                "carry_costs": 0, "broker_commission": 0, "acquisition_fee": 0, 
                "loan_broker_fee": 0, "engineering": 0, 
                "permits": 0, "dd_fees": 0, "impact_fees": 0, "legal": 0, "accounting": 0, 
                "construction_insurance": 0, "re_taxes_during_construction": 0, 
                "developer_overhead": 0, "utilities": 0, "marketing": 0, "lease_up_costs": 0, 
                "demolition": 0, "environmental": 0, "site_clearing": 0, 
                "off_site_improvements": 0, "tenant_improvements": 0, 
                "lender_legal": 0, 
                "interest_reserve": 0, "guarantor_fee": 0, "mezz_interest_reserve": 0
            },
            "phases": [{"phase_name": "Construction", "start_month": 1, "end_month": 24, "duration_months": 24}],
            "sponsor_name": "Sponsor",
            "sponsor_initials": "SP",
            "gp_refi_percent": 0.2,
            "lp_refi_percent": 0.8,
            "gp_equity_percent": 0.1,
            "lp_equity_percent": 0.9,
            "promote_structure": {"hurdles": [], "catch_up_active": False}
        },
        "rent_roll": {
            "units": [{"type_name": "1BR", "units": 9, "sf_per_unit": 800, "rent_growth_rate": 0.03, "rent_per_month": 2000}]
        }
    }

def main():
    print("Authenticating with Supabase to acquire Bearer JWT...")
    supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    auth_response = supabase.auth.sign_in_with_password({
        "email": "user1@deallens.com",
        "password": "Password123!"
    })
    
    token = auth_response.session.access_token
    headers = {"Authorization": f"Bearer {token}"}
    
    print("\nCreating Maple Avenue deal via secure POST to Deals API...")
    payload = {
        "name": "Maple Avenue E2E Verification",
        "description": "Seeded backend validation payload with EXACT matching structures.",
        "proforma_data": get_valid_maple_avenue_proforma()
    }
    
    # Send CREATE
    response = requests.post(f"{API_BASE_URL}/deals", json=payload, headers=headers)
    if response.status_code != 201:
        print(f"Failed to create deal: {response.status_code}")
        print(response.text)
        return
        
    deal_data = response.json()
    deal_id = deal_data["id"]
    print(f"✅ Deal created successfully! Primary Key ID: {deal_id}")
    
    print(f"\nTriggering /calculate Engine against Deal: {deal_id}...")
    calc_response = requests.post(f"{API_BASE_URL}/deals/{deal_id}/calculate", headers=headers)
    
    if calc_response.status_code != 200:
        print(f"Failed to calculate deal: {calc_response.status_code}")
        print(calc_response.text)
        return
        
    print(f"✅ Calculation successful!")
    print("\n=============================================")
    print(f"Results URL -> http://localhost:3000/deals/{deal_id}/results")
    print("=============================================\n")

if __name__ == "__main__":
    main()
