import datetime
import pyxirr

annual_egi = [0, 64354.31, 305435.5, 314598.56, 324036.52, 333757.61, 343770.34, 354083.45, 364705.96, 375647.14]
annual_opex = [0, -17473.95, -53994.51, -55614.34, -57282.77, -59001.25, -60771.29, -62594.43, -64472.26, -66406.43]
dev_costs_schedule = [2686151.47, 1241149.53, 4764.41, 4839.84, 4917.54, 4997.56, 5079.99, 5164.89, 5252.33, 5342.41]
annual_const_debt_draws = [1406553.27, 963446.73, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
annual_const_debt_interest = [-42117.13, -171816.62, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
annual_const_debt_payoff = [0.0, 0.0, -2370000.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
annual_perm_debt_fund = [0.0, 0.0, 2700000.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
annual_perm_debt_service = [0.0, 0.0, -182250.0, -189077.61, -189077.61, -189077.61, -189077.61, -189077.61, -189077.61, -189077.61]
annual_perm_debt_payoff = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -2409304.97]
sale_proceeds = 5200866.39

lp_distributions = [-1230343.81, -404966.6, 58513.01, 41642.74, 46565.51, 51635.96, 56858.53, 62237.78, 67778.4, 2222651.96]
gp_distributions = [-91371.52, 2327.54, 32913.57, 23424.04, 26193.1, 29045.23, 31982.92, 35008.75, 38125.35, 683730.15]

def get_next_month(dt):
    m = dt.month + 1; y = dt.year
    if m > 12: m = 1; y += 1
    return datetime.date(y, m, 1)

def test_excel_timing():
    dates_120 = []
    lev_120 = []
    gp_120 = []
    
    dt = datetime.date(2025, 1, 1)
    for y in range(10):
        noi = annual_egi[y] + annual_opex[y]
        unlev = noi - dev_costs_schedule[y]
        lev = unlev + annual_const_debt_draws[y] + annual_perm_debt_fund[y] \
            + annual_const_debt_interest[y] + annual_perm_debt_service[y] \
            + annual_const_debt_payoff[y] + annual_perm_debt_payoff[y]
        
        if y == 9: lev += sale_proceeds
        
        for m in range(12):
            dates_120.append(dt)
            lev_120.append(lev / 12.0)
            gp_120.append(gp_distributions[y] / 12.0)
            dt = get_next_month(dt)
            
    assert pyxirr.xirr(dates_120, lev_120) is not None
    assert pyxirr.xirr(dates_120, gp_120) is not None

def test_lump_funds():
    dates_120 = []
    lev_120 = []
    gp_120 = []
    
    dt = datetime.date(2025, 1, 1)
    for y in range(10):
        noi = annual_egi[y] + annual_opex[y]
        unlev = noi - dev_costs_schedule[y]
        
        spread = (unlev + annual_const_debt_draws[y] + annual_const_debt_interest[y] + annual_perm_debt_service[y]) / 12.0
        
        for m in range(12):
            dates_120.append(dt)
            
            c = spread
            if annual_const_debt_payoff[y] < 0 and m == 11:
                c += annual_const_debt_payoff[y]
                c += annual_perm_debt_fund[y]
            
            if y == 9 and m == 11:
                c += sale_proceeds
                c += annual_perm_debt_payoff[y]
            
            lev_120.append(c)
            gp_120.append(gp_distributions[y] / 12.0)
            dt = get_next_month(dt)
            
    assert pyxirr.xirr(dates_120, lev_120) is not None
    assert pyxirr.xirr(dates_120, gp_120) is not None
