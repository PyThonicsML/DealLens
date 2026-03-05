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

gp_distributions = [-91371.52, 2327.54, 32913.57, 23424.04, 26193.1, 29045.23, 31982.92, 35008.75, 38125.35, 683730.15]
lp_distributions = [-1230343.81, -404966.6, 58513.01, 41642.74, 46565.51, 51635.96, 56858.53, 62237.78, 67778.4, 2222651.96]

project_monthly = []
gp_monthly = []
lp_monthly = []
dates_monthly = []

import calendar

def get_next_month(dt):
    m = dt.month + 1
    y = dt.year
    if m > 12:
        m = 1
        y += 1
    return datetime.date(y, m, 1)

cur_date = datetime.date(2025, 1, 1)
# The user specified Acquisition M1, Design M2, Construction M3-M20, Lease-Up M21-M24, Stabilization M25, Sale M120
# Let's test a simple flat distribution first
for year in range(10):
    for month in range(12):
        dates_monthly.append(cur_date)
        
        # Unlevered
        noi = (annual_egi[year] + annual_opex[year]) / 12.0
        # What about dev costs? If we flatten them:
        dev = dev_costs_schedule[year] / 12.0
        
        unlevered = noi - dev
        
        # Sale proceeds at month 120 (idx 119)
        if year == 9 and month == 11:
            unlevered += sale_proceeds
            
        # Levered
        c_draw = annual_const_debt_draws[year] / 12.0
        c_int = annual_const_debt_interest[year] / 12.0
        p_service = annual_perm_debt_service[year] / 12.0
        
        # Payoffs and funds happen at specific points typically.
        # If we divide them by 12, it's weird, but let's test Project IRR which doesn't use debt!
        
        project_monthly.append(unlevered)
        
        # GP and LP distributions
        gp_dist = gp_distributions[year] / 12.0
        lp_dist = lp_distributions[year] / 12.0
        
        gp_monthly.append(gp_dist)
        lp_monthly.append(lp_dist)
        
        cur_date = get_next_month(cur_date)

print("Flat Monthly Division IRRs:")
print(f"Project IRR: {pyxirr.xirr(dates_monthly, project_monthly):.4%}")
# GP IRR with flat division
print(f"GP IRR: {pyxirr.xirr(dates_monthly, gp_monthly):.4%}")
print(f"LP IRR: {pyxirr.xirr(dates_monthly, lp_monthly):.4%}")

# Now let's test a targeted timeline for Project Cash flows
# M1: Acquisition (Land + Closing Costs + Aquisition Fee)
# M2: Design (Architecture + Eng + Permits + Legal)
# M3-M20: Construction (evenly divided)
# M21-M24: Lease-Up
# Let's see if we can just define a schedule based on the known Uses
