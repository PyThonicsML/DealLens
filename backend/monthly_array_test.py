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

# How to spread 10 points to 120 points?
dates = []
levered_cfs = []
gp_cfs = []

cur_date = datetime.date(2025, 1, 1)

def get_next_month(dt):
    m = dt.month + 1; y = dt.year
    if m > 12: m = 1; y += 1
    return datetime.date(y, m, 1)

for year_idx in range(10):
    
    # Calculate Levered CF components
    # Payoffs and Funds happen in a single month of the year (usually at the start or end)
    # EGI, OPEX, Dev Cost, Debt Service naturally occur monthly, so distribute evenly by 12.
    
    # Let's say:
    # EGI, Opex, Dev Cost, Debt Draws, Debt Interest, Debt Service -> distributed over 12 mo
    # Debt Payoffs, Debt Funds -> lumped into specific month
    # Construction debt payoff, perm debt fund -> M25 (Year 2 Month 1)
    
    # Excel calculates things specifically
    pass

def test_excel_timing():
    dates_120 = []
    lev_120 = []
    gp_120 = []
    
    dt = datetime.date(2025, 1, 1)
    for y in range(10):
        # Base annual levered CF
        noi = annual_egi[y] + annual_opex[y]
        unlev = noi - dev_costs_schedule[y]
        lev = unlev + annual_const_debt_draws[y] + annual_perm_debt_fund[y] \
            + annual_const_debt_interest[y] + annual_perm_debt_service[y] \
            + annual_const_debt_payoff[y] + annual_perm_debt_payoff[y]
        
        if y == 9: lev += sale_proceeds
        
        # We need to map this exactly into 12 months.
        # Simple `/ 12` distribution:
        for m in range(12):
            dates_120.append(dt)
            lev_120.append(lev / 12.0)
            gp_120.append(gp_distributions[y] / 12.0)
            dt = get_next_month(dt)
            
    print(f"Project 120-irr: {pyxirr.xirr(dates_120, lev_120):.4%}")
    print(f"GP 120-irr: {pyxirr.xirr(dates_120, gp_120):.4%}")

def test_lump_funds():
    dates_120 = []
    lev_120 = []
    gp_120 = []
    
    dt = datetime.date(2025, 1, 1)
    for y in range(10):
        # Base annual levered CF without rigid payoffs spread
        noi = annual_egi[y] + annual_opex[y]
        unlev = noi - dev_costs_schedule[y]
        
        # Spread these
        spread = (unlev + annual_const_debt_draws[y] + annual_const_debt_interest[y] + annual_perm_debt_service[y]) / 12.0
        
        for m in range(12):
            dates_120.append(dt)
            
            c = spread
            
            # Refi happens start of year 3 (y=2, m=0) - wait, y=2 is year 3.
            # actually construction payoff goes when perm debt funds
            if annual_const_debt_payoff[y] < 0 and m == 11:
                c += annual_const_debt_payoff[y]
                c += annual_perm_debt_fund[y]
            
            # Sale
            if y == 9 and m == 11:
                c += sale_proceeds
                c += annual_perm_debt_payoff[y]
            
            lev_120.append(c)
            gp_120.append(gp_distributions[y] / 12.0) # GP distributions also spread?
            dt = get_next_month(dt)
            
    print(f"Lumped Project 120-irr: {pyxirr.xirr(dates_120, lev_120):.4%}")
    print(f"Lumped GP 120-irr: {pyxirr.xirr(dates_120, gp_120):.4%}")

test_excel_timing()
test_lump_funds()
