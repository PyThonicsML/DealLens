import datetime
import pyxirr

total_uses = 3927301.0
const_loan_total = 2370000.0
perm_loan_total = 2700000.0
equity_total = total_uses - const_loan_total # 1557301.0

annual_egi = [0, 64354.31, 305435.5, 314598.56, 324036.52, 333757.61, 343770.34, 354083.45, 364705.96, 375647.14]
annual_opex = [0, -17473.95, -53994.51, -55614.34, -57282.77, -59001.25, -60771.29, -62594.43, -64472.26, -66406.43]
sale_proceeds = 5200866.39

# 120 Months setup
dates = []
levered_cfs = []

const_rate = 0.06
perm_rate = 0.05
amort_years = 30

def pmt(rate, nper, pv):
    return (rate * pv) / (1 - (1 + rate)**(-nper))

perm_pmt = pmt(perm_rate/12, amort_years*12, perm_loan_total)

equity_remaining = equity_total
const_loan_balance = 0.0
perm_loan_balance = 0.0

start_date = datetime.date(2025, 1, 1)
def get_next_month(dt):
    m = dt.month + 1; y = dt.year
    if m > 12: m = 1; y += 1
    return datetime.date(y, m, 1)

cur_date = start_date

for month_idx in range(120):
    m = month_idx + 1
    dates.append(cur_date)
    
    # 1. Dev Costs
    dev_cost = 0.0
    if m == 1: dev_cost = 897900.0
    elif m == 2: dev_cost = 479851.0
    elif 3 <= m <= 20: dev_cost = 2598750.0 / 18.0
    
    # 2. Ops
    # EGI ramps from M21 to M24?
    # Annual EGI for Yr 2 is 64,354.31. Over 4 months (M21-M24) = 16,088.58/mo
    noi = 0.0
    if 21 <= m <= 24:
        noi = (annual_egi[1] + annual_opex[1]) / 4.0
    elif m >= 25:
        year_idx = month_idx // 12
        noi = (annual_egi[year_idx] + annual_opex[year_idx]) / 12.0
    
    # 3. Debt
    const_interest = 0.0
    perm_interest = 0.0
    perm_principal = 0.0
    
    const_draw = 0.0
    const_payoff = 0.0
    perm_draw = 0.0
    perm_payoff = 0.0
    sale = 0.0
    
    if m <= 24:
        # Const loan active
        const_interest = const_loan_balance * (const_rate / 12)
        
        # Funding needs
        funding_need = dev_cost + const_interest
        
        # Draw from equity first
        equity_drawn = min(funding_need, equity_remaining)
        equity_remaining -= equity_drawn
        
        # Draw from loan for the rest
        const_draw = funding_need - equity_drawn
        const_loan_balance += const_draw
    
    if m == 25:
        # Refi happens in M25 (beginning of Year 3)
        # Perm loan draws
        perm_draw = perm_loan_total
        perm_loan_balance = perm_loan_total
        
        # Payoff const
        const_payoff = const_loan_balance
        const_loan_balance = 0.0
        
    if 25 <= m <= 120:
        # Perm loan service
        perm_interest = perm_loan_balance * (perm_rate / 12)
        perm_principal = perm_pmt - perm_interest
        perm_loan_balance -= perm_principal
        
    if m == 120:
        sale = sale_proceeds
        perm_payoff = perm_loan_balance
        
    # Levered CF
    levered = noi - dev_cost + const_draw + perm_draw - const_interest - perm_interest - perm_principal - const_payoff - perm_payoff + sale
    
    # Wait, the equity drawn is the actual negative CF for the Project!
    # Or Levered CF = Net cash to/from equity
    # If Levered = NOI - Dev + Debt Draw - Debt Service - Debt Payoff + Sale
    # Then Levered should equal exactly the equity drawn and distributions!
    # Let's verify:
    levered_cf_actual = noi - dev_cost + const_draw + perm_draw - const_interest - perm_interest - perm_principal - const_payoff - perm_payoff + sale
    levered_cfs.append(levered_cf_actual)
    
    cur_date = get_next_month(cur_date)

print(f"Project IRR: {pyxirr.xirr(dates, levered_cfs):.4%}")
# GP IRR
gp_contrib_pct = 0.1
gp_promote_tier = 0.3 # 30% promote hypothetically
