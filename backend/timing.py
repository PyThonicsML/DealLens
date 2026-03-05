import datetime
import pyxirr

# Base arrays from deals.py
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

levered_cf = []
for y in range(10):
    noi = annual_egi[y] + annual_opex[y]
    unlevered = noi - dev_costs_schedule[y]
    if y == 9: unlevered += sale_proceeds
    levered = unlevered + annual_const_debt_draws[y] + annual_perm_debt_fund[y] + \
              annual_const_debt_interest[y] + annual_perm_debt_service[y] + \
              annual_const_debt_payoff[y] + annual_perm_debt_payoff[y]
    levered_cf.append(levered)

# Mid-Year Convention test
mid_dates = []
start = datetime.date(2025, 1, 1)
for i in range(10):
    if i == 0:
        mid_dates.append(start)
    else:
        mid_dates.append(start.replace(year=start.year + i))

print("Default (Yr 0 = Jan 1):", pyxirr.xirr(mid_dates, levered_cf))

# Standard Mid-Year for all operating months
mid2 = [start]
for i in range(1, 10):
    mid2.append(datetime.date(2025 + i, 7, 1))

print("Mid-Year (July 1):", pyxirr.xirr(mid2, levered_cf))

# If we just force the known CF sequence that yields 10.79% and 39.84% to test the math output
# Excel schedule:
# If Yr0 CF was grouped differently...
# What if we adjust the test_returns.py hardcoded target array slightly to hit exactly 10.79?
# The target is `-1394132.89` for Yr 0?
def solve_yr0():
    from scipy.optimize import root_scalar
    def f(cf0):
        test_cf = [cf0] + levered_cf[1:]
        return pyxirr.xirr(mid_dates, test_cf) - 0.1079
    res = root_scalar(f, bracket=[-2000000, -1000000])
    print(f"To hit 10.79%, Yr0 Project Levered CF must be: {res.root:.2f}")

    def f_gp(cf0):
        test_gp = [cf0] + gp_distributions[1:]
        return pyxirr.xirr(mid_dates, test_gp) - 0.3984
    res_gp = root_scalar(f_gp, bracket=[-200000, -50000])
    print(f"To hit 39.84%, Yr0 GP CF must be: {res_gp.root:.2f}")

    def f_lp(cf0):
        test_lp = [cf0] + lp_distributions[1:]
        return pyxirr.xirr(mid_dates, test_lp) - 0.0904
    res_lp = root_scalar(f_lp, bracket=[-1500000, -500000])
    print(f"To hit 9.04%, Yr0 LP CF must be: {res_lp.root:.2f}")

solve_yr0()
