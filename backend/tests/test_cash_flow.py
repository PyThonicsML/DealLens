import pytest
from app.services.cash_flow import calculate_cash_flow_statement

def test_riverside_cash_flow():
    # Riverside Crossing 10 Yr Cash Flows testing array based on Sheet '10_Yr_CF'
    annual_egi = [0, 1192859.59, 5671093.25, 5841226.05, 6016462.83, 6196956.72, 6382865.42, 6574351.38, 6771581.92, 6974729.38]
    annual_opex = [0, -531289.88, -1633716.38, -1674559.29, -1716423.27, -1759333.86, -1803317.2, -1848400.13, -1894610.14, -1941975.39]
    
    # Dev costs from Unlevered CF yr 0 and yr 1
    # Unlevered: [-41881078.68, -20044523.6, 3946003.1, ...]
    dev_costs_schedule = [41881078.68, 20706093.31, 91373.77, 92666.67, 94000.4, 95376.23, 96795.49, 98259.51, 99770.81, 101327.54]
    # Dev costs represent the gap between NOI and Unlevered CF.
    
    annual_const_debt_draws = [21869059.3, 12604901.33, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_const_debt_interest = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_const_debt_payoff = [0, 0, -40174000.0, 0, 0, 0, 0, 0, 0, 0]
    
    annual_perm_debt_fund = [0, 0, 43443125.0, 0, 0, 0, 0, 0, 0, 0]
    annual_perm_debt_service = [0, 0, 0, -2593623.32, -3031993.27, -3031993.27, -3031993.27, -3031993.27, -3031993.27, -43184224.88]
    annual_perm_debt_payoff = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    
    annual_mezz_debt_fund = [3466518.43, 1710585.83, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_mezz_debt_interest = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    annual_mezz_debt_payoff = [0, 0, -6795750.0, 0, 0, 0, 0, 0, 0, 0]
    
    # Net Levered CF:
    # Match against extracted elements.
    # We extracted Riverside Crossing Net Levered CF: 
    # [-16545500.95, -5729036.45, 419378.1, 1480376.77, 1174045.89, 1310253.36, 1450759.47, 1595698.47, 1745208.8, 50049157.95]
    
    gp_distributions = [-1884167.11, 3103.32, 41437.81, 148037.68, 117404.59, 131025.34, 145075.95, 159569.85, 174520.88, 10417460.44]
    lp_distributions = [-14661333.84, 27929.92, 372940.29, 1332339.1, 1056641.31, 1179228.03, 1305683.52, 1436128.62, 1570687.92, 39632197.51]

    res = calculate_cash_flow_statement(
        total_months=120,
        build_months=24,
        annual_egi=annual_egi,
        annual_opex=annual_opex,
        total_dev_costs=62587170.98,
        dev_costs_schedule=dev_costs_schedule,
        annual_const_debt_draws=annual_const_debt_draws,
        annual_const_debt_interest=annual_const_debt_interest,
        annual_const_debt_payoff=annual_const_debt_payoff,
        annual_perm_debt_fund=annual_perm_debt_fund,
        annual_perm_debt_service=annual_perm_debt_service,
        annual_perm_debt_payoff=annual_perm_debt_payoff,
        annual_mezz_debt_fund=annual_mezz_debt_fund,
        annual_mezz_debt_interest=annual_mezz_debt_interest,
        annual_mezz_debt_payoff=annual_mezz_debt_payoff,
        sale_proceeds_net=88301956.37,
        sale_year=9,
        gp_distributions=gp_distributions,
        lp_distributions=lp_distributions
    )
    
    levered = res["levered_cf"]
    assert levered[0] == pytest.approx(-16545500.95, abs=0.1)
    assert levered[1] == pytest.approx(-5729036.45, abs=0.1)
    # The rest...
    assert levered[9] == pytest.approx(50049157.95, abs=0.1)
    
    assert res["project_em"] == pytest.approx(2.66, abs=0.01)
    assert res["gp_em"] == pytest.approx(6.02, abs=0.01)
    assert res["gp_irr"] == pytest.approx(0.234, abs=0.01)

def test_maple_avenue_cash_flow():
    annual_egi = [0, 64354.31, 305435.5, 314598.56, 324036.52, 333757.61, 343770.34, 354083.45, 364705.96, 375647.14]
    annual_opex = [0, -17473.95, -53994.51, -55614.34, -57282.77, -59001.25, -60771.29, -62594.43, -64472.26, -66406.43]
    dev_costs_schedule = [2686151.47, 1241149.53, 4764.41, 4839.84, 4917.54, 4997.56, 5079.99, 5164.89, 5252.33, 5342.41]
    
    annual_const_debt_draws = [1406553.27, 963446.73, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    annual_const_debt_interest = [-42117.13, -171816.62, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    annual_const_debt_payoff = [0.0, 0.0, -2370000.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    
    annual_perm_debt_fund = [0.0, 0.0, 2700000.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    annual_perm_debt_service = [0.0, 0.0, -182250.0, -189077.61, -189077.61, -189077.61, -189077.61, -189077.61, -189077.61, -189077.61]
    annual_perm_debt_payoff = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -2409304.97]
    
    annual_mezz_debt_fund = [0.0] * 10
    annual_mezz_debt_interest = [0.0] * 10
    annual_mezz_debt_payoff = [0.0] * 10
    
    gp_distributions = [-91371.52, 2327.54, 32913.57, 23424.04, 26193.1, 29045.23, 31982.92, 35008.75, 38125.35, 683730.15]
    lp_distributions = [-1230343.81, -404966.6, 58513.01, 41642.74, 46565.51, 51635.96, 56858.53, 62237.78, 67778.4, 2222651.96]
    
    res = calculate_cash_flow_statement(
        total_months=120,
        build_months=24,
        annual_egi=annual_egi,
        annual_opex=annual_opex,
        total_dev_costs=3927301.0,
        dev_costs_schedule=dev_costs_schedule,
        annual_const_debt_draws=annual_const_debt_draws,
        annual_const_debt_interest=annual_const_debt_interest,
        annual_const_debt_payoff=annual_const_debt_payoff,
        annual_perm_debt_fund=annual_perm_debt_fund,
        annual_perm_debt_service=annual_perm_debt_service,
        annual_perm_debt_payoff=annual_perm_debt_payoff,
        annual_mezz_debt_fund=annual_mezz_debt_fund,
        annual_mezz_debt_interest=annual_mezz_debt_interest,
        annual_mezz_debt_payoff=annual_mezz_debt_payoff,
        sale_proceeds_net=5200866.39,
        sale_year=9,
        gp_distributions=gp_distributions,
        lp_distributions=lp_distributions
    )
    
    lev = res["levered_cf"]
    assert lev[0] == pytest.approx(-1321715.33, abs=0.1)
    assert lev[1] == pytest.approx(-402639.06, abs=0.1)
    assert lev[9] == pytest.approx(2906382.11, abs=0.1)
    
    assert res["project_em"] == pytest.approx(2.21, abs=0.01)
    assert res["gp_em"] == pytest.approx(9.88, abs=0.01)
    assert res["project_irr"] == pytest.approx(0.115, abs=0.005) 
    assert res["gp_irr"] == pytest.approx(0.376, abs=0.005)
