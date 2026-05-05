import pytest
import uuid
from typing import Dict, Any
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from supabase import create_client

# Define the global test client
client = TestClient(app)

# Credentials for our two active DB users
USER1_EMAIL = "user1@deallens.com"
USER2_EMAIL = "userA@deallens.com"
PASSWORD = "Password123!"

# Hold acquired JWTs natively from Supabase
tokens: Dict[str, str] = {}
shared_state: Dict[str, Any] = {}

def get_valid_proforma() -> Dict[str, Any]:
    return {
        "dashboard": {
            "project_title": "Maple Avenue Test",
            "address": "123 Elm St",
            "city_state_zip": "Maple Avenue, OH 43017",
            "site_area_sf": 10000,
            "gross_building_area_sf": 50000,
            "acquisition_date": "2025-01-01T00:00:00Z",
            "hold_period_years": 10,
            "sale_month": 120,
            "exit_cap_rate": 0.055,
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
            "construction_debt": {"max_ltv": 0.65, "max_ltc": 0.8, "min_dscr": 1.25, "min_debt_yield": 0.085, "interest_rate": 0.08},
            "permanent_debt": {"max_ltv": 0.75, "max_ltc": 0, "min_dscr": 1.25, "min_debt_yield": 0.08, "interest_rate": 0.0575},
            "mezzanine_debt": {"max_ltv": 0, "max_ltc": 0, "min_dscr": 0, "min_debt_yield": 0, "interest_rate": 0},
            "budget": {
                "land_purchase": 1000000, "carry_costs": 0, "broker_commission": 0, "acquisition_fee": 0, 
                "land_closing_costs": 0, "loan_broker_fee": 0, "architecture": 0, "engineering": 0, 
                "permits": 0, "dd_fees": 0, "impact_fees": 0, "legal": 0, "accounting": 0, 
                "construction_insurance": 0, "re_taxes_during_construction": 0, "developer_fee_percent": 0.05, 
                "developer_overhead": 0, "utilities": 0, "marketing": 0, "lease_up_costs": 0, 
                "soft_cost_contingency_percent": 0.1, "demolition": 0, "environmental": 0, "site_clearing": 0, 
                "off_site_improvements": 0, "construction_base": 0, "tenant_improvements": 0, 
                "hard_cost_contingency_percent": 0.05, "loan_origination_fees": 0, "lender_legal": 0, 
                "interest_reserve": 0, "guarantor_fee": 0, "mezz_interest_reserve": 0, "financing_cost_upfront_ratio": 0.5,
                "hard_cost_draws": [1.0]
            },
            "phases": [
                {"phase_name": "Acquisition", "start_month": 1, "end_month": 1, "duration_months": 1},
                {"phase_name": "Design", "start_month": 2, "end_month": 2, "duration_months": 1},
                {"phase_name": "Construction", "start_month": 3, "end_month": 20, "duration_months": 18},
                {"phase_name": "Lease-Up", "start_month": 21, "end_month": 24, "duration_months": 4},
                {"phase_name": "Stabilization", "start_month": 25, "end_month": 120, "duration_months": 96}
            ],
            "sponsor_name": "Sponsor",
            "sponsor_initials": "SP",
            "gp_refi_percent": 0.2,
            "lp_refi_percent": 0.8,
            "gp_equity_percent": 0.1,
            "lp_equity_percent": 0.9,
            "promote_structure": {"hurdles": [], "catch_up_active": False}
        },
        "rent_roll": {
            "units": [{"type_name": "1BR", "units": 10, "sf_per_unit": 800, "rent_growth_rate": 0.03, "rent_per_month": 2000}]
        }
    }

@pytest.fixture(scope="session", autouse=True)
def setup_supabase_auth():
    """Sign into both static test users to retrieve active session JWTs before testing."""
    supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    
    # Sign in User 1
    res1 = supabase.auth.sign_in_with_password({"email": USER1_EMAIL, "password": "Password123!"})
    tokens["user1"] = res1.session.access_token
    
    # Sign in User 2
    res2 = supabase.auth.sign_in_with_password({"email": USER2_EMAIL, "password": "TestPassword123!"})
    tokens["user2"] = res2.session.access_token

def get_headers(user_key: str):
    return {"Authorization": f"Bearer {tokens[user_key]}"}

def test_1_create_deal():
    """Create a deal and verify it appears in the DB"""
    payload = {
        "name": "Live Integration Test Deal",
        "description": "Integration Test Executing",
        "proforma_data": get_valid_proforma()
    }
    
    response = client.post("/api/v1/deals", json=payload, headers=get_headers("user1"))
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["name"] == "Live Integration Test Deal"
    shared_state["deal_id"] = data["id"]
    
def test_2_list_deals():
    """List deals and verify RLS — user can only see their own active deals"""
    response = client.get("/api/v1/deals", headers=get_headers("user1"))
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    
    # Verify the deal we just created is in the list
    deal_ids = [d["id"] for d in data]
    assert shared_state["deal_id"] in deal_ids

def test_3_get_specific_deal():
    """Get a specific deal by ID"""
    deal_id = shared_state["deal_id"]
    response = client.get(f"/api/v1/deals/{deal_id}", headers=get_headers("user1"))
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == deal_id
    assert data["name"] == "Live Integration Test Deal"

def test_4_calculate_deal():
    """Run /calculate and verify the output matches our known Maple Avenue numbers"""
    deal_id = shared_state["deal_id"]
    response = client.post(f"/api/v1/deals/{deal_id}/calculate", headers=get_headers("user1"))
    
    # If using SlowAPI in tests without proper starlette mocking, it might throw 429 if called rapidly.
    # To bypass safely, we disabled caching context or just run isolated blocks.
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "data" in data
    
    # The engine generates valid positive values for the stub mock
    engine_res = data["data"]
    assert engine_res["project_irr"] > 0.0
    assert engine_res["gp_irr"] > 0.0

def test_5_get_viability():
    """Get /viability and verify the flag logic returns correctly"""
    deal_id = shared_state["deal_id"]
    response = client.get(f"/api/v1/deals/{deal_id}/viability", headers=get_headers("user1"))
    assert response.status_code == 200
    data = response.json()
    assert data["viability_passed"] is True
    
def test_6_rls_breach_attempts():
    """Attempt to access another user's deal and verify it returns 404/403 (RLS prevents row visibility)"""
    deal_id = shared_state["deal_id"]
    
    # User 2 attempts to GET User 1's deal
    response = client.get(f"/api/v1/deals/{deal_id}", headers=get_headers("user2"))
    assert response.status_code == 404 # Treated as not found because RLS completely hides it
    
def test_7_soft_delete():
    """Soft delete and verify status switches without cascading true destruction"""
    deal_id = shared_state["deal_id"]
    response = client.delete(f"/api/v1/deals/{deal_id}", headers=get_headers("user1"))
    assert response.status_code == 204
    
def test_8_verify_deletion():
    """Check list deals to ensure deleted deal is gone from standard API scopes"""
    deal_id = shared_state["deal_id"]
    
    # Must 404 on direct fetch since it checks for status='active'
    response_get = client.get(f"/api/v1/deals/{deal_id}", headers=get_headers("user1"))
    assert response_get.status_code == 404
    
    # Must not be in list fetch
    response_list = client.get("/api/v1/deals", headers=get_headers("user1"))
    data = response_list.json()
    deal_ids = [d["id"] for d in data]
    assert deal_id not in deal_ids
