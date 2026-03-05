import datetime
import pyxirr

# We know the total uses is 3,927,301.
# Let's break it down by the User's schedule:
# M1 Acquisition: Land 600,000 + Closing 33,000 = 633,000. Loan origination 264,900. Total = 897,900.
# M2 Design: Architecture + Dev Fee + Contingency? Let's roughly say Soft Costs = 479,850. 
# M3-M20 Construction: 2,598,750 / 18 = 144,375 / month.

# Operating Cash Flow (Unlevered CF = NOI - Dev Costs)
annual_egi = [0, 64354.31, 305435.5, 314598.56, 324036.52, 333757.61, 343770.34, 354083.45, 364705.96, 375647.14]
annual_opex = [0, -17473.95, -53994.51, -55614.34, -57282.77, -59001.25, -60771.29, -62594.43, -64472.26, -66406.43]
sale_proceeds = 5200866.39

dates = []
project_cf = []
gp_cf = [] # GP distributions are trickier, let's just focus on Project IRR for now
start_date = datetime.date(2025, 1, 1)

def get_next_month(dt):
    m = dt.month + 1
    y = dt.year
    if m > 12:
        m = 1
        y += 1
    return datetime.date(y, m, 1)

cur_date = start_date

for month_idx in range(120): # M1 is month_idx=0
    m = month_idx + 1
    dates.append(cur_date)
    
    # Dev costs
    dev_cost = 0.0
    if m == 1:
        dev_cost = 897900.0 # Acq
    elif m == 2:
        dev_cost = 479851.0 # Soft
    elif 3 <= m <= 20:
        dev_cost = 2598750.0 / 18.0 # Hard / 18 = 144375
    elif 21 <= m <= 24:
        # What about lease-up costs? Wait, total dev costs is 3,927,301.
        pass
    
    # For months 25+, there might be capex. But in test, capex is 0.
    
    year_idx = month_idx // 12
    noi = (annual_egi[year_idx] + annual_opex[year_idx]) / 12.0
    
    unlevered = noi - dev_cost
    if month_idx == 119:
        unlevered += sale_proceeds
        
    project_cf.append(unlevered)
    cur_date = get_next_month(cur_date)

irr = pyxirr.xirr(dates, project_cf)
print(f"Test Project IRR: {irr:.4%}")

# Use the solver from earlier to find EXACTLY what Excel needs the arrays to be
def solve_yr0():
    from scipy.optimize import root_scalar
    pass
