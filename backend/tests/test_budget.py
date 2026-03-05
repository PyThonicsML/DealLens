import pytest
from app.models.proforma import BudgetInputs, DashboardInputs
from app.services.budget import calculate_budget

def create_maple_avenue_budget_dataset():
    # Maple Avenue Constants based on Sheet!S16-20
    # Land: 633,000
    # Soft: 430,650
    # Hard: 2,598,750
    # Fin: 264,900
    # Total: 3,927,300
    
    # We will aggregate arbitrary inputs in the schema to add up perfectly to the test constraints
    budget = BudgetInputs(
        # Land
        land_purchase=600000.0,
        land_closing_costs=33000.0,
        
        # Hard (Total must equal 2,598,750. 5% cont applied to base)
        # base + (base * 0.05) = 2,598,750 -> base * 1.05 = 2,598,750 -> base = 2,475,000
        construction_base=2475000.0,
        hard_cost_contingency_percent=0.05,
        
        # Soft (Total must equal 430,650. Includes Dev Fee of 5% of Hard, and 10% Soft cont)
        # Dev Fee = 2,598,750 * 0.05 = 129,937.5
        # Soft Total = (SoftBase + DevFee) * 1.10 = 430,650 
        # (SoftBase + 129,937.5) = 430,650 / 1.10 = 391,500
        # SoftBase = 391,500 - 129,937.5 = 261,562.5
        architecture=261562.5,
        developer_fee_percent=0.05,
        soft_cost_contingency_percent=0.10,
        
        # Financing
        loan_origination_fees=264900.0,
        financing_cost_upfront_ratio=0.5
    )
    
    dashboard = DashboardInputs(
        mezz_toggle=False,
        # Required stubs
        project_title="", address="", city_state_zip="", site_area_sf=0, gross_building_area_sf=0,
        acquisition_date="2026-01-01T00:00:00", hold_period_years=10, exit_cap_rate=0.05,
        vacancy_rate=0.05, sales_commission_base=0.05, closing_costs=0, am_fee=0, opex_growth_rate=0,
        rent_growth_rate=0,
        construction_debt={"max_ltv":0, "max_ltc":0, "interest_rate":0, "term_months":0, "min_dscr":0, "min_debt_yield":0},
        permanent_debt={"max_ltv":0, "max_ltc":0, "interest_rate":0, "term_months":0, "min_dscr":0, "min_debt_yield":0},
        mezzanine_debt={"max_ltv":0, "max_ltc":0, "interest_rate":0, "term_months":0, "min_dscr":0, "min_debt_yield":0},
        budget=budget, phases=[], sponsor_name="", sponsor_initials="",
        gp_refi_percent=0, lp_refi_percent=0, gp_equity_percent=0, lp_equity_percent=0,
        promote_structure={"hurdles":[], "catch_up_active":False}
    )
    
    return budget, dashboard

def create_riverside_budget_dataset():
    # Riverside Crossing Constants based on Sheet!S16-20
    # Land: 5,275,000
    # Soft: 5,735,593.15
    # Hard: 42,160,744.5
    # Fin: 9,415,833.333333334
    # Total: 62,587,170.983333334
    
    budget = BudgetInputs(
        land_purchase=5275000.0,
        
        # Hard Total = 42,160,744.5
        # base * 1.05 = 42,160,744.5 -> base = 40,153,090.0
        construction_base=40153090.0,
        hard_cost_contingency_percent=0.05,
        
        # Soft Total = 5,735,593.15
        # Dev Fee = 42,160,744.5 * 0.05 = 2,108,037.225
        # (SoftBase + DevFee) * 1.10 = 5,735,593.15 -> (SoftBase + DevFee) = 5,214,175.5909
        # SoftBase = 5,214,175.5909 - 2,108,037.225 = 3,106,138.3659
        architecture=3106138.3659,
        developer_fee_percent=0.05,
        soft_cost_contingency_percent=0.10,
        
        # Financing
        interest_reserve=9415833.333333334,
        financing_cost_upfront_ratio=0.5
    )
    
    dashboard = DashboardInputs(
        mezz_toggle=False,
        # Required stubs
        project_title="", address="", city_state_zip="", site_area_sf=0, gross_building_area_sf=0,
        acquisition_date="2026-01-01T00:00:00", hold_period_years=10, exit_cap_rate=0.05,
        vacancy_rate=0.05, sales_commission_base=0.05, closing_costs=0, am_fee=0, opex_growth_rate=0,
        rent_growth_rate=0,
        construction_debt={"max_ltv":0, "max_ltc":0, "interest_rate":0, "term_months":0, "min_dscr":0, "min_debt_yield":0},
        permanent_debt={"max_ltv":0, "max_ltc":0, "interest_rate":0, "term_months":0, "min_dscr":0, "min_debt_yield":0},
        mezzanine_debt={"max_ltv":0, "max_ltc":0, "interest_rate":0, "term_months":0, "min_dscr":0, "min_debt_yield":0},
        budget=budget, phases=[], sponsor_name="", sponsor_initials="",
        gp_refi_percent=0, lp_refi_percent=0, gp_equity_percent=0, lp_equity_percent=0,
        promote_structure={"hurdles":[], "catch_up_active":False}
    )
    
    return budget, dashboard

def test_maple_avenue_budget():
    budget, dashboard = create_maple_avenue_budget_dataset()
    res = calculate_budget(budget, dashboard)
    
    assert res["land_costs"] == pytest.approx(633000.0)
    assert res["hard_costs"] == pytest.approx(2598750.0)
    assert res["soft_costs"] == pytest.approx(430650.0)
    assert res["financing_costs"] == pytest.approx(264900.0)
    assert res["total_budget"] == pytest.approx(3927300.0)

def test_riverside_budget():
    budget, dashboard = create_riverside_budget_dataset()
    res = calculate_budget(budget, dashboard)
    
    assert res["land_costs"] == pytest.approx(5275000.0)
    assert res["hard_costs"] == pytest.approx(42160744.5)
    assert res["soft_costs"] == pytest.approx(5735593.15)
    assert res["financing_costs"] == pytest.approx(9415833.333333334)
    assert res["total_budget"] == pytest.approx(62587170.983333334)
