"""Central registry of Excel named-range identifiers.

Every cell that downstream tabs reference (or that the parity test reads) is
addressed by a stable string identifier defined here. Tabs import these
constants instead of hardcoding strings, so renames are safe.

Naming conventions:
- PascalCase with underscores between words
- Prefixes group by concern: Const_, Perm_, Mezz_, Budget_, Phase_
- No spaces, no special characters (Excel named-range rules)
"""

# ─── Project Metadata ────────────────────────────────────────────────────────
NR_PROJECT_TITLE = "Project_Title"
NR_PROJECT_ADDRESS = "Project_Address"
NR_PROJECT_CITY_STATE_ZIP = "Project_CityStateZip"
NR_SITE_AREA_SF = "Site_Area_SF"
NR_GROSS_BUILDING_AREA_SF = "Gross_Building_Area_SF"
NR_ACQUISITION_DATE = "Acquisition_Date"
NR_HOLD_PERIOD_YEARS = "Hold_Period_Years"
NR_SALE_MONTH = "Sale_Month"
NR_PERM_DEBT_START_MONTH = "Perm_Debt_Start_Month"
NR_SPONSOR_NAME = "Sponsor_Name"

# ─── Return / Exit Assumptions ───────────────────────────────────────────────
NR_EXIT_CAP_RATE = "Exit_Cap_Rate"
NR_VACANCY_RATE = "Vacancy_Rate"
NR_CLOSING_COSTS_PCT = "Closing_Costs_Pct"
NR_SALES_COMMISSION_PCT = "Sales_Commission_Pct"
NR_AM_FEE_PCT = "AM_Fee_Pct"
NR_OPEX_GROWTH_RATE = "Opex_Growth_Rate"
NR_RENT_GROWTH_RATE = "Rent_Growth_Rate"
NR_MGMT_FEE_PCT = "Mgmt_Fee_Pct"
NR_CAPEX_RESERVE_PER_UNIT_MONTH = "CapEx_Reserve_PerUnit_Month"

# ─── Operating Income / Expense Inputs ───────────────────────────────────────
NR_OTHER_INCOME_ANNUAL = "Other_Income_Annual"
NR_RESIDENTIAL_OPEX_ANNUAL = "Residential_Opex_Annual"
NR_COMMERCIAL_OPEX_ANNUAL = "Commercial_Opex_Annual"

# ─── Construction Debt Terms ─────────────────────────────────────────────────
NR_CONST_MAX_LTV = "Const_Max_LTV"
NR_CONST_MAX_LTC = "Const_Max_LTC"
NR_CONST_MIN_DSCR = "Const_Min_DSCR"
NR_CONST_MIN_DY = "Const_Min_DY"
NR_CONST_INTEREST_RATE = "Const_Interest_Rate"
NR_CONST_AMORT_YEARS = "Const_Amort_Years"
NR_CONST_IO_MONTHS = "Const_IO_Months"
NR_CONST_LOAN_FEES = "Const_Loan_Fees"
NR_CONST_LENDER_QUOTED = "Const_Lender_Quoted"

# ─── Permanent Debt Terms ────────────────────────────────────────────────────
NR_PERM_MAX_LTV = "Perm_Max_LTV"
NR_PERM_MAX_LTC = "Perm_Max_LTC"
NR_PERM_MIN_DSCR = "Perm_Min_DSCR"
NR_PERM_MIN_DY = "Perm_Min_DY"
NR_PERM_INTEREST_RATE = "Perm_Interest_Rate"
NR_PERM_AMORT_YEARS = "Perm_Amort_Years"
NR_PERM_IO_MONTHS = "Perm_IO_Months"
NR_PERM_LOAN_FEES = "Perm_Loan_Fees"
NR_PERM_LENDER_QUOTED = "Perm_Lender_Quoted"

# ─── Mezzanine Debt Terms ────────────────────────────────────────────────────
NR_MEZZ_TOGGLE = "Mezz_Toggle"
NR_MEZZ_MAX_LTV = "Mezz_Max_LTV"
NR_MEZZ_MAX_LTC = "Mezz_Max_LTC"
NR_MEZZ_MIN_DSCR = "Mezz_Min_DSCR"
NR_MEZZ_MIN_DY = "Mezz_Min_DY"
NR_MEZZ_INTEREST_RATE = "Mezz_Interest_Rate"
NR_MEZZ_AMORT_YEARS = "Mezz_Amort_Years"
NR_MEZZ_IO_MONTHS = "Mezz_IO_Months"
NR_MEZZ_LOAN_FEES = "Mezz_Loan_Fees"
NR_MEZZ_LENDER_QUOTED = "Mezz_Lender_Quoted"

# ─── Equity Splits ───────────────────────────────────────────────────────────
NR_GP_EQUITY_PCT = "GP_Equity_Pct"
NR_LP_EQUITY_PCT = "LP_Equity_Pct"
NR_GP_REFI_PCT = "GP_Refi_Pct"
NR_LP_REFI_PCT = "LP_Refi_Pct"

# ─── Phase Timeline ──────────────────────────────────────────────────────────
NR_PHASE_ACQUISITION_START = "Phase_Acquisition_Start"
NR_PHASE_ACQUISITION_END = "Phase_Acquisition_End"
NR_PHASE_DESIGN_START = "Phase_Design_Start"
NR_PHASE_DESIGN_END = "Phase_Design_End"
NR_PHASE_CONSTRUCTION_START = "Phase_Construction_Start"
NR_PHASE_CONSTRUCTION_END = "Phase_Construction_End"
NR_PHASE_LEASEUP_START = "Phase_LeaseUp_Start"
NR_PHASE_LEASEUP_END = "Phase_LeaseUp_End"
NR_PHASE_STABILIZATION_START = "Phase_Stabilization_Start"
NR_PHASE_STABILIZATION_END = "Phase_Stabilization_End"

# Mapping: substring match (case-insensitive) on PhaseTimeline.phase_name
# → tuple of (start_named_range, end_named_range)
PHASE_NAME_TO_RANGES = {
    "acquisition": (NR_PHASE_ACQUISITION_START, NR_PHASE_ACQUISITION_END),
    "design": (NR_PHASE_DESIGN_START, NR_PHASE_DESIGN_END),
    "construction": (NR_PHASE_CONSTRUCTION_START, NR_PHASE_CONSTRUCTION_END),
    "lease": (NR_PHASE_LEASEUP_START, NR_PHASE_LEASEUP_END),
    "stab": (NR_PHASE_STABILIZATION_START, NR_PHASE_STABILIZATION_END),
}

# ─── Budget Inputs (Land) ────────────────────────────────────────────────────
NR_BUDGET_LAND_PURCHASE = "Budget_Land_Purchase"
NR_BUDGET_CARRY_COSTS = "Budget_Carry_Costs"
NR_BUDGET_BROKER_COMMISSION = "Budget_Broker_Commission"
NR_BUDGET_ACQUISITION_FEE = "Budget_Acquisition_Fee"
NR_BUDGET_LAND_CLOSING = "Budget_Land_Closing"
NR_BUDGET_LOAN_BROKER_FEE = "Budget_Loan_Broker_Fee"

# ─── Budget Inputs (Hard Costs) ──────────────────────────────────────────────
NR_BUDGET_DEMOLITION = "Budget_Demolition"
NR_BUDGET_ENVIRONMENTAL = "Budget_Environmental"
NR_BUDGET_SITE_CLEARING = "Budget_Site_Clearing"
NR_BUDGET_OFF_SITE_IMPROVEMENTS = "Budget_Off_Site_Improvements"
NR_BUDGET_CONSTRUCTION_BASE = "Budget_Construction_Base"
NR_BUDGET_TI = "Budget_TI"
NR_BUDGET_HARD_CONTINGENCY_PCT = "Budget_Hard_Contingency_Pct"

# ─── Budget Inputs (Soft Costs) ──────────────────────────────────────────────
NR_BUDGET_ARCHITECTURE = "Budget_Architecture"
NR_BUDGET_ENGINEERING = "Budget_Engineering"
NR_BUDGET_PERMITS = "Budget_Permits"
NR_BUDGET_DD_FEES = "Budget_DD_Fees"
NR_BUDGET_IMPACT_FEES = "Budget_Impact_Fees"
NR_BUDGET_LEGAL = "Budget_Legal"
NR_BUDGET_ACCOUNTING = "Budget_Accounting"
NR_BUDGET_CONST_INSURANCE = "Budget_Const_Insurance"
NR_BUDGET_RE_TAXES_CONST = "Budget_RE_Taxes_Const"
NR_BUDGET_DEV_FEE_PCT = "Budget_Dev_Fee_Pct"
NR_BUDGET_DEV_OVERHEAD = "Budget_Dev_Overhead"
NR_BUDGET_UTILITIES = "Budget_Utilities"
NR_BUDGET_MARKETING = "Budget_Marketing"
NR_BUDGET_LEASEUP = "Budget_LeaseUp"
NR_BUDGET_SOFT_CONTINGENCY_PCT = "Budget_Soft_Contingency_Pct"

# ─── Budget Inputs (Financing Costs) ─────────────────────────────────────────
NR_BUDGET_LOAN_ORIGINATION = "Budget_Loan_Origination"
NR_BUDGET_LENDER_LEGAL = "Budget_Lender_Legal"
NR_BUDGET_INTEREST_RESERVE = "Budget_Interest_Reserve"
NR_BUDGET_GUARANTOR_FEE = "Budget_Guarantor_Fee"
NR_BUDGET_MEZZ_INTEREST_RESERVE = "Budget_Mezz_Interest_Reserve"
NR_BUDGET_FINANCING_UPFRONT_RATIO = "Budget_Financing_Upfront_Ratio"

# ─── Budget Subtotals & Intermediates (formula-driven, on Budget tab) ────────
NR_LAND_TOTAL = "Land_Total"
NR_HARD_SUBTOTAL = "Hard_Subtotal"
NR_HARD_CONTINGENCY_AMOUNT = "Hard_Contingency_Amount"
NR_HARD_TOTAL = "Hard_Total"
NR_DEVELOPER_FEE_AMOUNT = "Developer_Fee_Amount"
NR_SOFT_SUBTOTAL = "Soft_Subtotal"
NR_SOFT_CONTINGENCY_AMOUNT = "Soft_Contingency_Amount"
NR_SOFT_TOTAL = "Soft_Total"
NR_FINANCING_SUBTOTAL_BASE = "Financing_Subtotal_Base"
NR_FINANCING_TOTAL = "Financing_Total"

# ─── Rent Roll Outputs (formula-driven, on Rent Roll tab) ────────────────────
NR_TOTAL_RESIDENTIAL_UNITS = "Total_Residential_Units"
NR_TOTAL_RENTABLE_SF = "Total_Rentable_SF"
NR_TOTAL_MONTHLY_RENT = "Total_Monthly_Rent"
NR_RES_PGI_ANNUAL = "Res_PGI_Annual"
NR_COM_PGI_ANNUAL = "Com_PGI_Annual"

# ─── Sources & Uses (on S&U tab) ─────────────────────────────────────────────
NR_SPONSOR_EQUITY = "Sponsor_Equity"
NR_USES_TOTAL = "Uses_Total"
NR_SOURCES_TOTAL = "Sources_Total"

# ─── Construction Schedule helpers (on Construction Schedule tab) ────────────
NR_TOTAL_FIN_COSTS_SCHED = "Total_Fin_Costs_Sched"
NR_DRAW_RATIO_HARD_TO_TOTAL = "Draw_Ratio_HardToTotal"
NR_TOTAL_CONST_INTEREST_PAID = "Total_Const_Interest_Paid"
NR_TOTAL_CONST_DRAWS = "Total_Const_Draws"

# ─── Operating Tab helpers + outputs ─────────────────────────────────────────
# Stabilized year-0 baseline (used by Debt Schedule for sizing, by Construction
# Schedule for constraint sizing, and by parity test as base_noi target)
NR_TOTAL_PGI_STABILIZED = "Total_PGI_Stabilized"
NR_VACANCY_LOSS_STABILIZED = "Vacancy_Loss_Stabilized"
NR_EGI_STABILIZED = "EGI_Stabilized"
NR_RES_EGI_FOR_MGMT = "Res_EGI_For_Mgmt"
NR_MGMT_FEE_AMOUNT = "Mgmt_Fee_Amount"
NR_TOTAL_OPEX_STABILIZED = "Total_OpEx_Stabilized"
# NR_STABILIZED_NOI / NR_NOI_YEAR1_STABILIZED already defined below — they
# point to the same cell (engine's `base_noi`)
NR_PROJECTED_VALUE = "Projected_Value"

# Operating Annual outputs
NR_EXIT_NOI = "Exit_NOI"
# NR_EXIT_VALUE already defined below

# ─── Debt Schedule outputs ───────────────────────────────────────────────────
NR_PERM_ANNUAL_PMT_PER_DOLLAR = "Perm_Annual_PMT_Per_Dollar"
NR_PERM_MONTHLY_PMT = "Perm_Monthly_PMT"
NR_ANNUAL_DEBT_SERVICE_Y1 = "Annual_Debt_Service_Y1"
# NR_PERM_LOAN_AMOUNT and NR_DSCR_YEAR1_STABILIZED already defined below

# ─── Returns Tab outputs ─────────────────────────────────────────────────────
NR_LEVERED_CF_RANGE = "Levered_CF_Range"   # not a single cell, a range — used differently
NR_DATES_RANGE = "Dates_Range"
NR_TOTAL_EQUITY_CONTRIBUTIONS = "Total_Equity_Contributions"
NR_TOTAL_DISTRIBUTIONS = "Total_Distributions"
NR_YIELD_ON_COST = "Yield_On_Cost"

# ─── Waterfall Tab — tier parameters (multi_tier mode) ──────────────────────
NR_WF_TOTAL_DISTRIBUTABLE = "WF_Total_Distributable"
NR_WF_EFF_GP_RATIO = "WF_Eff_GP_Ratio"
NR_WF_EFF_LP_RATIO = "WF_Eff_LP_Ratio"
NR_WF_GP_TOTAL_DIST = "WF_GP_Total_Dist"
NR_WF_LP_TOTAL_DIST = "WF_LP_Total_Dist"
NR_WF_RESIDUAL_PROMOTE = "WF_Residual_Promote"

# ─── Waterfall Tab outputs ───────────────────────────────────────────────────
NR_GP_TOTAL = "GP_Total"
NR_LP_TOTAL = "LP_Total"
NR_GP_IRR = "GP_IRR"
NR_LP_IRR = "LP_IRR"
NR_GP_EM = "GP_EM"
NR_LP_EM = "LP_EM"
NR_GP_CATCHUP = "GP_Catchup"

# ─── Output-Only Named Ranges (formula-driven, populated by later tabs) ──────
# These are referenced by the parity test harness. The Assumptions tab does NOT
# create these — they are produced by Returns / Operating / Debt Schedule tabs.
NR_PROJECT_IRR = "Project_IRR"
NR_PROJECT_EM = "Project_EM"
NR_NOI_YEAR1_STABILIZED = "NOI_Year1_Stabilized"
NR_DSCR_YEAR1_STABILIZED = "DSCR_Year1_Stabilized"
NR_EXIT_VALUE = "Exit_Value"
NR_PERM_LOAN_AMOUNT = "Perm_Loan_Amount"
NR_CONST_LOAN_AMOUNT = "Const_Loan_Amount"
NR_TOTAL_BUDGET = "Total_Budget"
NR_STABILIZED_NOI = "Stabilized_NOI"
NR_STABILIZED_PGI_ANNUAL = "Stabilized_PGI_Annual"

# ═══════════════════════════════════════════════════════════════════════════════
# Refinance-specific named ranges
# ═══════════════════════════════════════════════════════════════════════════════

# ─── Assumptions ────────────────────────────────────────────────────────────────
NR_REFI_VACANCY_RES = "Refi_Vacancy_Res"
NR_REFI_VACANCY_COM = "Refi_Vacancy_Com"
NR_REFI_VACANCY_OTHER = "Refi_Vacancy_Other"
NR_REFI_MGMT_FEE_PCT = "Refi_Mgmt_Fee_Pct"
NR_REFI_INTEREST_RATE = "Refi_Interest_Rate"
NR_REFI_AMORT_YEARS = "Refi_Amort_Years"
NR_REFI_TERM_YEARS = "Refi_Term_Years"
NR_REFI_CAP_RATE = "Refi_Cap_Rate"
NR_REFI_LTV = "Refi_LTV"
NR_REFI_DSCR = "Refi_DSCR"
NR_REFI_DEBT_YIELD = "Refi_Debt_Yield"
NR_REFI_IO_TOGGLE = "Refi_IO_Toggle"
NR_REFI_IO_MONTHS = "Refi_IO_Months"
NR_REFI_ORIGINATION_FEE_PCT = "Refi_Origination_Fee_Pct"
NR_REFI_ORIGINATION_FEE_AMOUNT = "Refi_Origination_Fee_Amount"

# ─── Expense line items ─────────────────────────────────────────────────────────
NR_REFI_EXP_TAXES = "Refi_Exp_Taxes"
NR_REFI_EXP_INSURANCE = "Refi_Exp_Insurance"
NR_REFI_EXP_UTILITIES = "Refi_Exp_Utilities"
NR_REFI_EXP_REPAIRS = "Refi_Exp_Repairs"
NR_REFI_EXP_RESERVES = "Refi_Exp_Reserves"

# ─── Other income line items ────────────────────────────────────────────────────
NR_REFI_OI_INTERNET = "Refi_OI_Internet"
NR_REFI_OI_LATE_FEES = "Refi_OI_Late_Fees"
NR_REFI_OI_PET_FEES = "Refi_OI_Pet_Fees"
NR_REFI_OI_RUBS = "Refi_OI_RUBS"
NR_REFI_OI_CLEANING = "Refi_OI_Cleaning"
NR_REFI_OI_STORAGE = "Refi_OI_Storage"
NR_REFI_OI_OTHER = "Refi_OI_Other"

# ─── Rent Roll outputs ──────────────────────────────────────────────────────────
NR_REFI_RES_GPR = "Refi_Res_GPR"
NR_REFI_COM_GPR = "Refi_Com_GPR"
NR_REFI_UNIT_FEES_ANNUAL = "Refi_Unit_Fees_Annual"

# ─── P&L outputs ────────────────────────────────────────────────────────────────
NR_REFI_NOI = "Refi_NOI"
NR_REFI_TOTAL_EGI = "Refi_Total_EGI"
NR_REFI_TOTAL_OPEX = "Refi_Total_OpEx"
NR_REFI_OI_GROSS = "Refi_OI_Gross"

# ─── Loan Sizing outputs ────────────────────────────────────────────────────────
NR_REFI_PROPERTY_VALUE = "Refi_Property_Value"
NR_REFI_FINAL_LOAN = "Refi_Final_Loan"
NR_REFI_ANNUAL_DS = "Refi_Annual_DS"
NR_REFI_MONTHLY_PMT = "Refi_Monthly_Pmt"
NR_REFI_Y1_CFADS = "Refi_Y1_CFADS"
NR_REFI_Y1_DSCR = "Refi_Y1_DSCR"
NR_REFI_BALLOON = "Refi_Balloon"

# ─── Disposition tab — editable inputs ──────────────────────────────────────────
NR_REFI_SELLING_COST_PCT = "Refi_Selling_Cost_Pct"
NR_REFI_BROKER_FEE_PCT = "Refi_Broker_Fee_Pct"
NR_REFI_LENDER_FEE_PCT = "Refi_Lender_Fee_Pct"
NR_REFI_PREPAY_PENALTY_PCT = "Refi_Prepay_Penalty_Pct"
NR_REFI_CURRENT_LOAN_BAL = "Refi_Current_Loan_Bal"
NR_REFI_LOAN_CLOSING_FEES = "Refi_Loan_Closing_Fees"
NR_REFI_TITLE_FEES = "Refi_Title_Fees"
NR_REFI_UNRETURNED_CAPITAL = "Refi_Unreturned_Capital"

# ─── Disposition tab — formula-driven outputs ───────────────────────────────────
NR_REFI_GROSS_SALE_PRICE = "Refi_Gross_Sale_Price"
NR_REFI_SELLING_COSTS = "Refi_Selling_Costs"
NR_REFI_NET_SALE_PRICE = "Refi_Net_Sale_Price"
NR_REFI_BROKER_FEE = "Refi_Broker_Fee"
NR_REFI_LENDER_FEE = "Refi_Lender_Fee"
NR_REFI_PREPAY_PENALTY = "Refi_Prepay_Penalty"
NR_REFI_NET_PROCEEDS = "Refi_Net_Proceeds"

# ═══════════════════════════════════════════════════════════════════════════════
# Fix-and-Flip named ranges
# ═══════════════════════════════════════════════════════════════════════════════

# ─── Property & Timing ──────────────────────────────────────────────────────────
NR_FF_PROPERTY_NAME = "FF_Property_Name"
NR_FF_ADDRESS = "FF_Address"
NR_FF_CITY = "FF_City"
NR_FF_STATE = "FF_State"
NR_FF_ZIP = "FF_Zip"
NR_FF_SF = "FF_SF"
NR_FF_BEDS = "FF_Beds"
NR_FF_BATHS = "FF_Baths"
NR_FF_HOLD = "FF_Hold"
NR_FF_CONST_START = "FF_Const_Start"
NR_FF_CONST_END = "FF_Const_End"
NR_FF_SALE_MONTH = "FF_Sale_Month"
NR_FF_START_DATE = "FF_Start_Date"

# ─── Purchase, ARV, Cost % Inputs ───────────────────────────────────────────────
NR_FF_PURCHASE = "FF_Purchase"
NR_FF_ARV_PSF = "FF_ARV_PSF"
NR_FF_CLOSING_PCT = "FF_Closing_Pct"
NR_FF_ACQ_FEE_PCT = "FF_Acq_Fee_Pct"
NR_FF_SELLING_PCT = "FF_Selling_Pct"

# ─── Financing Inputs ───────────────────────────────────────────────────────────
NR_FF_LTC_PCT = "FF_LTC_Pct"
NR_FF_LTV_PCT = "FF_LTV_Pct"
NR_FF_RATE = "FF_Rate"
NR_FF_FEE_PCT = "FF_Fee_Pct"
NR_FF_FUND_MONTH = "FF_Fund_Month"
NR_FF_PAYOFF_MONTH = "FF_Payoff_Month"

# ─── Partnership Inputs ─────────────────────────────────────────────────────────
NR_FF_SPONSOR_CONTRIB = "FF_Sponsor_Contrib"
NR_FF_SPONSOR_OWN = "FF_Sponsor_Own"
NR_FF_LP_CONTRIB = "FF_LP_Contrib"
NR_FF_LP_OWN = "FF_LP_Own"

# ─── Derived (Budget tab) ───────────────────────────────────────────────────────
NR_FF_USER_BUDGET_TOTAL = "FF_User_Budget_Total"
NR_FF_PURCHASE_CLOSING = "FF_Purchase_Closing"
NR_FF_ACQ_FEE = "FF_Acq_Fee"
NR_FF_BASE_PROJECT_COSTS = "FF_Base_Project_Costs"

# ─── Derived (Schedule tab) ─────────────────────────────────────────────────────
NR_FF_INTEREST_RESERVE = "FF_Interest_Reserve"

# ─── Derived (Sources & Uses tab) ───────────────────────────────────────────────
NR_FF_ARV = "FF_ARV"
NR_FF_SELLING_COSTS = "FF_Selling_Costs"
NR_FF_NET_SALE_PROCEEDS = "FF_Net_Sale_Proceeds"
NR_FF_LTC_LOAN = "FF_LTC_Loan"
NR_FF_LTV_LOAN = "FF_LTV_Loan"
NR_FF_LOAN_AMOUNT = "FF_Loan_Amount"
NR_FF_LOAN_FEES = "FF_Loan_Fees"
NR_FF_TOTAL_PROJECT_COSTS = "FF_Total_Project_Costs"
NR_FF_TOTAL_EQUITY = "FF_Total_Equity"
NR_FF_SPONSOR_EQUITY = "FF_Sponsor_Equity"
NR_FF_LP_EQUITY = "FF_LP_Equity"

# ─── Returns ────────────────────────────────────────────────────────────────────
NR_FF_NET_PROJECT_PROFIT = "FF_Net_Project_Profit"
NR_FF_PROFIT_MARGIN = "FF_Profit_Margin"
NR_FF_ANNUALIZED_MARGIN = "FF_Annualized_Margin"
NR_FF_EQUITY_MULTIPLE = "FF_Equity_Multiple"
NR_FF_LEVERED_IRR = "FF_Levered_IRR"

# ─── Partnership Split Outputs ──────────────────────────────────────────────────
NR_FF_SPONSOR_PROFIT = "FF_Sponsor_Profit"
NR_FF_SPONSOR_DIST = "FF_Sponsor_Dist"
NR_FF_LP_PROFIT = "FF_LP_Profit"
NR_FF_LP_DIST = "FF_LP_Dist"
