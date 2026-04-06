"""
Typed output structures for DealLens calculation engines.

These TypedDicts document the exact shape each engine returns.
They don't restructure data — they type what already exists so
any future drift gets caught by static analysis or tests.
"""
from typing import Dict, List, Optional, TypedDict


# ---------------------------------------------------------------------------
# Ground-Up / Value-Add — orchestrator.py → build_120_month_cash_flow()
# ---------------------------------------------------------------------------

class GroundUpOutput(TypedDict):
    # Stabilized base metrics
    base_pgi: float
    base_egi: float
    base_noi: float
    exit_value: float
    net_sale_proceeds: float

    # Annual arrays (indexed by year, 0-based)
    egi: List[float]
    opex: List[float]
    noi: List[float]
    unlevered_cf: List[float]
    levered_cf: List[float]

    # Returns
    project_irr: Optional[float]
    gp_irr: Optional[float]
    lp_irr: Optional[float]
    project_em: float
    gp_em: float
    lp_em: float

    # Monthly arrays (indexed by month, 0-based, length = total_months)
    m_egi: List[float]
    m_opex: List[float]
    m_noi: List[float]
    m_dev_costs: List[float]
    m_soft_costs: List[float]
    m_hard_costs: List[float]
    m_const_draws: List[float]
    m_const_interest: List[float]
    m_const_payoff: List[float]
    m_const_balance: List[float]
    m_perm_fund: List[float]
    m_perm_service: List[float]
    m_perm_balance: List[float]
    m_mezz_fund: List[float]
    m_mezz_payoff: List[float]
    m_unlevered_cf: List[float]
    m_levered_cf: List[float]
    m_gp_dist: List[float]
    m_lp_dist: List[float]

    # Debt totals
    const_loan_total: float
    perm_loan_total: float
    total_development_budget: float

    # N-tier waterfall (None when waterfall_mode = "simple")
    waterfall_breakdown: Optional[dict]


# ---------------------------------------------------------------------------
# Refinance / Acquisition — refinance_engine.py → build_refinance_proforma()
# ---------------------------------------------------------------------------

class RefinancePnl(TypedDict):
    residential_gpr: float
    residential_vacancy: float
    residential_egi: float
    commercial_gpr: float
    commercial_vacancy: float
    commercial_egi: float
    other_income_gross: float
    other_income_vacancy: float
    other_income_net: float
    rent_gpr: float
    total_egi: float
    management_fee: float
    total_opex: float
    noi: float


class RefinanceLoanSizing(TypedDict):
    property_value: float
    ltv_loan: float
    dscr_loan: float
    dy_loan: float
    final_loan: float
    annual_debt_service: float
    monthly_payment: float
    actual_dscr: float
    actual_ltv: float
    actual_dy: float
    constraining_factor: str
    interest_only: bool
    io_period_months: int


class RefinanceYearProjection(TypedDict):
    year: int
    noi: float
    debt_service: float
    cfads: float
    dscr: float
    ending_balance: float


class RefinanceProjection(TypedDict):
    years: List[RefinanceYearProjection]
    balloon_payment: float


class DispositionOutput(TypedDict):
    gross_sale_price: float
    selling_costs: float
    net_sale_price: float
    broker_fee: float
    lender_fee: float
    loan_closing_fees: float
    title_fees: float
    prepay_penalty: float
    current_loan_balance: float
    unreturned_capital: float
    net_proceeds: float


class RefinanceOutput(TypedDict):
    deal_type: str  # "refinance"
    mode: str  # "acquisition" | "disposition"
    pnl: RefinancePnl
    loan_sizing: RefinanceLoanSizing
    projection: RefinanceProjection
    disposition: Optional[DispositionOutput]


# ---------------------------------------------------------------------------
# Fix & Flip — fix_and_flip_engine.py → build_fix_and_flip_proforma()
# ---------------------------------------------------------------------------

class FixFlipPropertyInfo(TypedDict):
    name: str
    address: str
    city: str
    state: str
    zip: str
    sf: float
    beds: int
    baths: float


class FixFlipTiming(TypedDict):
    hold_months: int
    construction_start: int
    construction_end: int
    sale_month: int


class FixFlipSourcesUses(TypedDict):
    name: str
    amount: float


class FixFlipFinancing(TypedDict):
    loan_amount: float
    loan_fees: float
    interest_rate: float
    interest_reserve: float
    ltc_percent: float
    ltv_percent: float
    ltc_actual: float
    ltv_actual: float
    arv_ltv_actual: float
    monthly_interest: List[float]
    loan_balance: List[float]


class FixFlipReturns(TypedDict):
    net_project_profit: float
    profit_margin: float
    annualized_margin: float
    equity_multiple: float
    levered_irr: Optional[float]


class FixFlipPartnerDetail(TypedDict):
    contribution: float
    distribution: float
    profit: float
    contribution_percent: float
    ownership_percent: float


class FixFlipPartnership(TypedDict):
    sponsor: FixFlipPartnerDetail
    lp: FixFlipPartnerDetail


class FixFlipOutput(TypedDict):
    deal_type: str  # "fix_and_flip"
    property_info: FixFlipPropertyInfo
    timing: FixFlipTiming
    purchase_price: float
    arv: float
    selling_costs: float
    net_sale_proceeds: float
    total_project_costs: float
    sources: List[FixFlipSourcesUses]
    uses: List[FixFlipSourcesUses]
    financing: FixFlipFinancing
    returns: FixFlipReturns
    partnership: FixFlipPartnership
    monthly_costs: List[float]
    monthly_project_cf: List[float]
    equity_cash_flow: List[float]
