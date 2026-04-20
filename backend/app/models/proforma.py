from enum import Enum
from pydantic import BaseModel, Field, model_validator
from typing import List, Literal, Optional, Any
from datetime import datetime


class DealType(str, Enum):
    ground_up = "ground_up"
    value_add = "value_add"
    refinance = "refinance"
    fix_and_flip = "fix_and_flip"
    existing_cashflow = "existing_cashflow"


# ─── Refinance Models ────────────────────────────────────────────────

class RefinanceResidentialUnit(BaseModel):
    unit_id: str
    beds: int = Field(default=1)
    baths: int = Field(default=1)
    sf: float = Field(default=0.0)
    monthly_rent: float = Field(default=0.0)
    monthly_utility_fee: float = Field(default=0.0)
    monthly_parking: float = Field(default=0.0)
    monthly_bike_parking: float = Field(default=0.0)


class RefinanceCommercialTenant(BaseModel):
    unit_id: str
    tenant_name: str = Field(default="")
    sf: float = Field(default=0.0)
    monthly_rent: float = Field(default=0.0)
    monthly_cam: float = Field(default=0.0)
    monthly_nnn: float = Field(default=0.0)


class RefinanceOtherIncome(BaseModel):
    internet: float = Field(default=0.0)
    late_fees: float = Field(default=0.0)
    pet_fees: float = Field(default=0.0)
    rubs: float = Field(default=0.0)
    cleaning_deposits: float = Field(default=0.0)
    storage: float = Field(default=0.0)
    other: float = Field(default=0.0)


class RefinanceExpenses(BaseModel):
    real_estate_taxes: float = Field(default=0.0)
    insurance: float = Field(default=0.0)
    utilities: float = Field(default=0.0)
    repairs_maintenance: float = Field(default=0.0)
    management_fee_percent: float = Field(default=0.045)
    reserves: float = Field(default=0.0)


class RefinanceLoanAssumptions(BaseModel):
    interest_rate: float = Field(default=0.055)
    amortization_years: int = Field(default=30)
    term_years: int = Field(default=5)
    cap_rate: float = Field(default=0.055)
    ltv: float = Field(default=0.75)
    dscr: float = Field(default=1.25)
    debt_yield: float = Field(default=0.08)
    current_loan_balance: float = Field(default=0.0)
    interest_only: bool = Field(default=False)
    io_period_months: int = Field(default=0)
    # One-time lender origination fee deducted from Year 1 CFADS. Default 0.0
    # preserves backward compat — existing persisted deals without this field
    # deserialize to 0% and keep their saved IRRs. New deals opt in via the
    # frontend form default of 1%.
    origination_fee_percent: float = Field(default=0.0)


class DispositionInputs(BaseModel):
    unreturned_capital: float = Field(default=0.0)
    current_loan_balance: float = Field(default=0.0)
    broker_fee_percent: float = Field(default=0.0)
    lender_fee_percent: float = Field(default=0.0)
    loan_closing_fees: float = Field(default=0.0)
    title_fees: float = Field(default=0.0)


class RefinanceGrowthRates(BaseModel):
    residential_rent_growth: List[float] = Field(default_factory=lambda: [0.03] * 5)
    commercial_rent_growth: List[float] = Field(default_factory=lambda: [0.03] * 5)
    expense_inflation: List[float] = Field(default_factory=lambda: [0.03] * 5)
    other_income_growth: List[float] = Field(default_factory=lambda: [0.03] * 5)


class RefinancePropertyInfo(BaseModel):
    property_name: str = Field(default="")
    address: str = Field(default="")
    city: str = Field(default="")
    state: str = Field(default="")
    zip_code: str = Field(default="")


class RefinanceInputs(BaseModel):
    mode: Literal["acquisition", "disposition"] = Field(default="acquisition")
    property_info: RefinancePropertyInfo = Field(default_factory=RefinancePropertyInfo)
    residential_units: List[RefinanceResidentialUnit] = Field(default_factory=list)
    commercial_tenants: List[RefinanceCommercialTenant] = Field(default_factory=list)
    residential_vacancy_rate: float = Field(default=0.05)
    commercial_vacancy_rate: float = Field(default=0.05)
    other_income_vacancy_rate: float = Field(default=0.05)
    other_income: RefinanceOtherIncome = Field(default_factory=RefinanceOtherIncome)
    expenses: RefinanceExpenses = Field(default_factory=RefinanceExpenses)
    loan_assumptions: RefinanceLoanAssumptions = Field(default_factory=RefinanceLoanAssumptions)
    growth_rates: RefinanceGrowthRates = Field(default_factory=RefinanceGrowthRates)
    disposition: Optional[DispositionInputs] = Field(default=None)
    model_settings: Optional["ModelSettings"] = None

# ─── Fix & Flip Models ───────────────────────────────────────────────

class FixFlipPropertyInfo(BaseModel):
    name: str = Field(default="")
    address: str = Field(default="")
    city: str = Field(default="")
    state: str = Field(default="")
    zip_code: str = Field(default="")
    year_built: int = Field(default=0)
    sf: float = Field(default=0.0)
    lot_size: float = Field(default=0.0)
    beds: int = Field(default=0)
    baths: int = Field(default=0)
    garage: int = Field(default=0)


class FixFlipTiming(BaseModel):
    start_date: str = Field(default="")
    hold_months: int = Field(default=24, le=36)
    purchase_month: int = Field(default=0)
    construction_start_month: int = Field(default=6)
    construction_end_month: int = Field(default=18)
    marketing_period_months: int = Field(default=6)
    sale_month: int = Field(default=24)


class FixFlipBudgetItem(BaseModel):
    name: str
    total: float = Field(default=0.0)
    start_month: int = Field(default=0)
    end_month: int = Field(default=0)
    fee_percent: Optional[float] = Field(default=None)
    per_sf: Optional[float] = Field(default=None)


class FixFlipFinancing(BaseModel):
    ltc_percent: float = Field(default=0.80)
    ltv_percent: float = Field(default=0.75)
    interest_rate: float = Field(default=0.095)
    loan_fees_percent: float = Field(default=0.02)
    interest_only: bool = Field(default=True)
    loan_fund_month: int = Field(default=0)
    loan_payoff_month: int = Field(default=24)


class FixFlipPartnership(BaseModel):
    sponsor_contribution_percent: float = Field(default=0.10)
    sponsor_ownership_percent: float = Field(default=0.40)
    lp_contribution_percent: float = Field(default=0.90)
    lp_ownership_percent: float = Field(default=0.60)


class FixAndFlipInputs(BaseModel):
    property_info: FixFlipPropertyInfo = Field(default_factory=FixFlipPropertyInfo)
    timing: FixFlipTiming = Field(default_factory=FixFlipTiming)
    purchase_price: float = Field(default=0.0)
    arv_per_sf: float = Field(default=0.0)
    closing_cost_percent: float = Field(default=0.025)
    acquisition_fee_percent: float = Field(default=0.02)
    selling_cost_percent: float = Field(default=0.07)
    budget_items: List[FixFlipBudgetItem] = Field(default_factory=list)
    financing: FixFlipFinancing = Field(default_factory=FixFlipFinancing)
    partnership: FixFlipPartnership = Field(default_factory=FixFlipPartnership)
    model_settings: Optional["ModelSettings"] = None


class BudgetInputs(BaseModel):
    # --- Land Costs ---
    land_purchase: float = Field(default=0.0)
    carry_costs: float = Field(default=0.0)
    broker_commission: float = Field(default=0.0)
    acquisition_fee: float = Field(default=0.0)
    land_closing_costs: float = Field(default=0.0)
    loan_broker_fee: float = Field(default=0.0)
    
    # --- Soft Costs ---
    architecture: float = Field(default=0.0)
    engineering: float = Field(default=0.0)
    permits: float = Field(default=0.0)
    dd_fees: float = Field(default=0.0)
    impact_fees: float = Field(default=0.0)
    legal: float = Field(default=0.0)
    accounting: float = Field(default=0.0)
    construction_insurance: float = Field(default=0.0)
    re_taxes_during_construction: float = Field(default=0.0)
    developer_fee_percent: float = Field(default=0.05, description="Percentage of hard costs")
    developer_overhead: float = Field(default=0.0)
    utilities: float = Field(default=0.0)
    marketing: float = Field(default=0.0)
    lease_up_costs: float = Field(default=0.0)
    soft_cost_contingency_percent: float = Field(default=0.10)
    
    # --- Hard Costs ---
    demolition: float = Field(default=0.0)
    environmental: float = Field(default=0.0)
    site_clearing: float = Field(default=0.0)
    off_site_improvements: float = Field(default=0.0)
    construction_base: float = Field(default=0.0, description="Usually raw construction scale * sf")
    tenant_improvements: float = Field(default=0.0)
    hard_cost_contingency_percent: float = Field(default=0.05)
    
    # --- Financing Costs ---
    loan_origination_fees: float = Field(default=0.0)
    lender_legal: float = Field(default=0.0)
    interest_reserve: float = Field(default=0.0)
    guarantor_fee: float = Field(default=0.0)
    mezz_interest_reserve: float = Field(default=0.0)
    financing_cost_upfront_ratio: float = Field(default=0.5, description="Ratio of financing costs paid upfront in Month 1")
    
    # --- Chronological Arrays ---
    hard_cost_draws: List[float] = Field(default_factory=list, description="Exact expected array of raw weights or amounts from Excel for construction hard cost deployment.")
    mezz_draws: List[float] = Field(default_factory=list, description="Exact array of amounts from Excel for mezzanine draws.")

class UnitTypeInput(BaseModel):
    type_name: str = Field(..., description="e.g., Studio, 1 Bedroom, Commercial")
    units: int = Field(default=0)
    sf_per_unit: float = Field(default=0.0)
    rent_growth_rate: float = Field(default=0.03, description="Annual rent growth rate for this unit type")
    
    # Residential uses this
    rent_per_month: Optional[float] = Field(default=None, description="Monthly rent (per unit)")
    
    # Commercial uses this
    rent_per_sf_per_year: Optional[float] = Field(default=None, description="Annual rent per square foot")

    @model_validator(mode='after')
    def calculate_derived_rent(self) -> 'UnitTypeInput':
        # If it's a commercial unit with rent_per_sf_per_year, calculate rent_per_month
        if self.rent_per_sf_per_year is not None and self.rent_per_month is None:
            # Monthly rent per unit = (Annual rent per SF * SF per unit) / 12
            self.rent_per_month = (self.rent_per_sf_per_year * self.sf_per_unit) / 12.0
        elif self.rent_per_month is None:
            self.rent_per_month = 0.0
        return self

class RentRollInput(BaseModel):
    units: List[UnitTypeInput]

class DebtAssumptions(BaseModel):
    max_ltv: float = Field(default=0.0)
    max_ltc: float = Field(default=0.0)
    min_dscr: float = Field(default=0.0)
    min_debt_yield: float = Field(default=0.0)
    interest_rate: float = Field(default=0.0)
    amortization_years: Optional[float] = Field(default=None)
    io_period_months: Optional[float] = Field(default=None)
    loan_fees: Optional[float] = Field(default=None)
    lender_quoted_amount: Optional[float] = Field(default=None, description="Hard override for loan amount, bypassing LTV/DSCR sizing")

class DebtSizingMethod(str, Enum):
    dscr = "dscr"
    ltv = "ltv"
    min_both = "min_both"

class WaterfallStructure(str, Enum):
    two_tier = "two_tier"
    one_tier = "one_tier"
    three_tier = "three_tier"
    custom = "custom"

class ExitValuation(str, Enum):
    cap_rate = "cap_rate"
    price_per_unit = "price_per_unit"
    price_per_sf = "price_per_sf"

class ConstructionDraws(str, Enum):
    s_curve = "s_curve"
    straight_line = "straight_line"
    custom = "custom"

class RentGrowthModel(str, Enum):
    blended = "blended"
    per_unit = "per_unit"

class WaterfallTierConfig(BaseModel):
    irr_hurdle: float = 0.08
    gp_promote_pct: float = 0.0

DEFAULT_WATERFALL_TIERS = [
    WaterfallTierConfig(irr_hurdle=0.08, gp_promote_pct=0.0),
    WaterfallTierConfig(irr_hurdle=0.12, gp_promote_pct=0.20),
    WaterfallTierConfig(irr_hurdle=0.18, gp_promote_pct=0.40),
]

class ModelSettings(BaseModel):
    debt_sizing_method: DebtSizingMethod = DebtSizingMethod.dscr
    waterfall_structure: WaterfallStructure = WaterfallStructure.two_tier
    exit_valuation: ExitValuation = ExitValuation.cap_rate
    exit_price_per_unit: Optional[float] = None
    exit_price_per_sf: Optional[float] = None
    construction_draws: ConstructionDraws = ConstructionDraws.s_curve
    rent_growth_model: RentGrowthModel = RentGrowthModel.blended
    hold_period_months: int = 120
    waterfall_mode: str = "simple"
    waterfall_tiers: Optional[List[WaterfallTierConfig]] = None
    gp_catchup: bool = False
    gp_equity_share: Optional[float] = None
    lp_equity_share: Optional[float] = None
    residual_gp_promote_pct: float = 0.50

class PhaseTimeline(BaseModel):
    phase_name: str = Field(..., description="Acquisition, Design, Construction, Lease-Up, Stabilization, Sale")
    start_month: float
    end_month: float
    duration_months: float

class PromoteHurdle(BaseModel):
    name: str = Field(..., description="e.g., H1: Pref Return, H2: 20% IRR")
    is_active: bool
    irr_threshold: float
    promote_percent: float
    gp_percent: float
    lp_percent: float

class PromoteStructure(BaseModel):
    hurdles: List[PromoteHurdle]
    catch_up_active: bool

class DashboardInputs(BaseModel):
    # --- General Information ---
    project_title: str
    address: str
    city_state_zip: str
    site_area_sf: float
    gross_building_area_sf: float
    
    # --- Financial Assumptions ---
    acquisition_date: datetime
    hold_period_years: float
    sale_month: int = Field(default=120, description="The specific month the asset is sold")
    perm_debt_start_month: Optional[int] = Field(default=None, description="Month when perm debt starts")
    exit_cap_rate: float
    vacancy_rate: float
    sales_commission_base: float = Field(default=0.05, description="Default 5% residential scale, 1% if >= $20M")
    closing_costs: float
    management_fee_percent: float = Field(default=0.045, description="4.5% of residential EGI")
    am_fee: float
    opex_growth_rate: float
    rent_growth_rate: float
    capex_reserve_per_unit_per_month: float = Field(default=0.0, description="CapEx reserve per unit per month")
    
    # --- Operating Incomes & Expenses ---
    other_income_annual: float = Field(default=0.0)
    residential_opex_annual: float = Field(default=0.0)
    commercial_opex_annual: float = Field(default=0.0)

    # --- Debt Assumptions ---
    mezz_toggle: bool = Field(default=False, description="Whether mezzanine debt is active")
    construction_debt: DebtAssumptions
    permanent_debt: DebtAssumptions
    mezzanine_debt: DebtAssumptions
    
    # --- Budget ---
    budget: BudgetInputs

    # --- Schedule ---
    phases: List[PhaseTimeline]
    
    # --- Sponsor / Equity Info ---
    sponsor_name: str
    sponsor_initials: str
    gp_refi_percent: float
    lp_refi_percent: float
    gp_equity_percent: float
    lp_equity_percent: float
    
    # --- Promote ---
    promote_structure: PromoteStructure
    
class ProformaModel(BaseModel):
    deal_type: DealType = Field(default=DealType.ground_up)
    dashboard: Optional[DashboardInputs] = None
    rent_roll: Optional[RentRollInput] = None
    refinance: Optional[RefinanceInputs] = None
    fix_and_flip: Optional[FixAndFlipInputs] = None
    property_images: Optional[List[str]] = None
    model_settings: Optional[ModelSettings] = None

    @model_validator(mode='before')
    @classmethod
    def map_legacy_assumptions(cls, data: Any) -> Any:
        if isinstance(data, dict):
            assumptions = data.get("assumptions")
            dashboard = data.get("dashboard")

            # If both exist, merge assumptions into dashboard and remove the top-level block
            if isinstance(assumptions, dict) and isinstance(dashboard, dict):
                merged_dashboard = {**assumptions, **dashboard}
                data["dashboard"] = merged_dashboard
                data.pop("assumptions", None)

        return data

    @model_validator(mode='after')
    def validate_deal_type_fields(self) -> 'ProformaModel':
        dt = self.deal_type
        if dt in (DealType.ground_up, DealType.value_add):
            if self.dashboard is None or self.rent_roll is None:
                raise ValueError(f"deal_type '{dt.value}' requires 'dashboard' and 'rent_roll'")
        elif dt == DealType.refinance:
            if self.refinance is None:
                raise ValueError("deal_type 'refinance' requires 'refinance' field")
        elif dt == DealType.fix_and_flip:
            if self.fix_and_flip is None:
                raise ValueError("deal_type 'fix_and_flip' requires 'fix_and_flip' field")
        return self
