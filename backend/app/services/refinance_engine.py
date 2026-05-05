"""
Refinance Proforma Engine — Completely separate code path from the ground-up orchestrator.

Handles stabilized-property refinance analysis:
  - P&L: Residential + Commercial rent rolls → GPR → Vacancy → EGI → NOI
  - Loan Sizing: Value from cap rate, constrained by LTV / DSCR / Debt Yield
  - 5-Year Projection: Per-year growth rates, month-by-month amortization
"""

import math
from typing import Dict, Any, List
from app.models.proforma import RefinanceInputs, DebtSizingMethod
from app.models.engine_output import RefinanceOutput


def build_refinance_proforma(inputs: RefinanceInputs) -> RefinanceOutput:
    """Main entry point for refinance deal calculation."""

    _dsm = (
        inputs.model_settings.debt_sizing_method
        if inputs.model_settings is not None
        else DebtSizingMethod.dscr
    )

    pnl = _build_pnl(inputs)
    loan = _size_loan(pnl["noi"], inputs.loan_assumptions, debt_sizing_method=_dsm)
    projection = _build_5yr_projection(inputs, pnl, loan)

    disposition = None
    if inputs.mode == "disposition" and inputs.disposition:
        disposition = _build_disposition(loan["property_value"], inputs.disposition)

    return {
        "deal_type": "refinance",
        "mode": inputs.mode,
        "pnl": pnl,
        "loan_sizing": loan,
        "projection": projection,
        "disposition": disposition,
    }


# ─── P&L ─────────────────────────────────────────────────────────────

def _build_pnl(inputs: RefinanceInputs) -> Dict[str, Any]:
    # Residential GPR = rent only
    res_gpr = sum(u.monthly_rent * 12 for u in inputs.residential_units)
    res_vacancy = res_gpr * inputs.residential_vacancy_rate
    res_egi = res_gpr - res_vacancy

    # Commercial GPR = rent only
    comm_gpr = sum(t.monthly_rent * 12 for t in inputs.commercial_tenants)
    comm_vacancy = comm_gpr * inputs.commercial_vacancy_rate
    comm_egi = comm_gpr - comm_vacancy

    # Other Income: ancillary from rent rolls + standalone items
    # From residential units: utility fees, parking, bike parking
    res_utility_annual = sum(u.monthly_utility_fee * 12 for u in inputs.residential_units)
    res_parking_annual = sum(u.monthly_parking * 12 for u in inputs.residential_units)
    res_bike_parking_annual = sum(u.monthly_bike_parking * 12 for u in inputs.residential_units)
    # From commercial tenants: CAM, NNN
    comm_cam_annual = sum(t.monthly_cam * 12 for t in inputs.commercial_tenants)
    comm_nnn_annual = sum(t.monthly_nnn * 12 for t in inputs.commercial_tenants)
    # Standalone other income
    oi = inputs.other_income
    standalone_other = (
        oi.internet + oi.late_fees + oi.pet_fees + oi.rubs
        + oi.cleaning_deposits + oi.storage + oi.other
    )

    other_income_gross = (
        res_utility_annual + res_parking_annual + res_bike_parking_annual
        + comm_cam_annual + comm_nnn_annual + standalone_other
    )
    other_income_vacancy = other_income_gross * inputs.other_income_vacancy_rate
    other_income_net = other_income_gross - other_income_vacancy

    # Total Income
    total_egi = res_egi + comm_egi + other_income_net

    # Expenses — management fee based on rent-only GPR
    exp = inputs.expenses
    rent_gpr = res_gpr + comm_gpr
    management_fee = rent_gpr * exp.management_fee_percent
    total_opex = (
        exp.real_estate_taxes + exp.insurance + exp.utilities
        + exp.repairs_maintenance + management_fee + exp.reserves
    )

    noi = total_egi - total_opex

    return {
        "residential_gpr": res_gpr,
        "residential_vacancy": res_vacancy,
        "residential_egi": res_egi,
        "commercial_gpr": comm_gpr,
        "commercial_vacancy": comm_vacancy,
        "commercial_egi": comm_egi,
        "other_income_gross": other_income_gross,
        "other_income_vacancy": other_income_vacancy,
        "other_income_net": other_income_net,
        "rent_gpr": rent_gpr,
        "total_egi": total_egi,
        "management_fee": management_fee,
        "total_opex": total_opex,
        "noi": noi,
    }


# ─── Loan Sizing ─────────────────────────────────────────────────────

def _size_loan(noi: float, loan: Any, debt_sizing_method: DebtSizingMethod = DebtSizingMethod.dscr) -> Dict[str, Any]:
    # Property value from cap rate
    value = noi / loan.cap_rate if loan.cap_rate > 0 else 0.0

    # LTV constraint
    ltv_loan = value * loan.ltv

    # DSCR constraint: find max PV where annual debt service / DSCR <= NOI
    monthly_rate = loan.interest_rate / 12
    total_months = loan.amortization_years * 12
    if monthly_rate > 0 and total_months > 0:
        # PMT factor per dollar of principal
        pmt_factor = monthly_rate / (1 - (1 + monthly_rate) ** (-total_months))
        annual_ds_per_dollar = pmt_factor * 12
        dscr_loan = noi / (loan.dscr * annual_ds_per_dollar) if loan.dscr > 0 else 0.0
    else:
        pmt_factor = 0.0
        annual_ds_per_dollar = 0.0
        dscr_loan = 0.0

    # Debt yield constraint
    dy_loan = noi / loan.debt_yield if loan.debt_yield > 0 else 0.0

    # Apply debt sizing method
    if debt_sizing_method == DebtSizingMethod.ltv:
        raw_min = ltv_loan
    else:
        # dscr / min_both: use min of all three (current behavior)
        raw_min = min(ltv_loan, dscr_loan, dy_loan)
    final_loan = math.floor(raw_min / 10000) * 10000

    # Annual debt service on final loan
    annual_debt_service = final_loan * annual_ds_per_dollar if annual_ds_per_dollar > 0 else 0.0
    actual_dscr = noi / annual_debt_service if annual_debt_service > 0 else 0.0
    actual_ltv = final_loan / value if value > 0 else 0.0
    actual_dy = noi / final_loan if final_loan > 0 else 0.0

    # One-time origination fee paid at close — a Year 1 CFADS deduction, not a
    # loan-sizing constraint. Sized off the final loan amount.
    origination_fee_percent = getattr(loan, "origination_fee_percent", 0.0) or 0.0
    origination_fee = final_loan * origination_fee_percent

    return {
        "property_value": value,
        "ltv_loan": ltv_loan,
        "dscr_loan": dscr_loan,
        "dy_loan": dy_loan,
        "final_loan": final_loan,
        "annual_debt_service": annual_debt_service,
        "monthly_payment": annual_debt_service / 12 if annual_debt_service > 0 else 0.0,
        "actual_dscr": actual_dscr,
        "actual_ltv": actual_ltv,
        "actual_dy": actual_dy,
        "constraining_factor": (
            "LTV" if raw_min == ltv_loan else
            "DSCR" if raw_min == dscr_loan else
            "Debt Yield"
        ),
        "interest_only": loan.interest_only,
        "io_period_months": loan.io_period_months,
        "origination_fee_percent": origination_fee_percent,
        "origination_fee": origination_fee,
    }


# ─── 5-Year Projection ───────────────────────────────────────────────

def _build_5yr_projection(
    inputs: RefinanceInputs,
    base_pnl: Dict[str, Any],
    loan: Dict[str, Any],
) -> Dict[str, Any]:
    """Build 5-year projection with per-year growth rates and amortization schedule."""

    gr = inputs.growth_rates
    la = inputs.loan_assumptions
    exp = inputs.expenses

    years: List[Dict[str, Any]] = []

    # Track running values for growth
    res_gpr = base_pnl["residential_gpr"]
    comm_gpr = base_pnl["commercial_gpr"]
    other_gross = base_pnl["other_income_gross"]

    # Expense components (grow individually)
    re_taxes = exp.real_estate_taxes
    insurance = exp.insurance
    utilities = exp.utilities
    repairs = exp.repairs_maintenance
    reserves = exp.reserves

    # Loan state
    monthly_rate = la.interest_rate / 12
    total_amort_months = la.amortization_years * 12
    loan_balance = float(loan["final_loan"])

    # I/O state — track global month counter across all years
    io_active = loan.get("interest_only", False) and loan.get("io_period_months", 0) > 0
    io_period = loan.get("io_period_months", 0)
    month_counter = 0

    term_years = la.term_years

    for yr in range(term_years):
        # Year 1 uses base values; Year 2+ applies growth from previous year
        if yr > 0:
            # Safe index: fall back to last available rate if array is shorter than term
            gi = min(yr - 1, len(gr.residential_rent_growth) - 1)
            res_gpr *= (1 + gr.residential_rent_growth[gi])
            gi_c = min(yr - 1, len(gr.commercial_rent_growth) - 1)
            comm_gpr *= (1 + gr.commercial_rent_growth[gi_c])
            gi_o = min(yr - 1, len(gr.other_income_growth) - 1)
            other_gross *= (1 + gr.other_income_growth[gi_o])
            gi_e = min(yr - 1, len(gr.expense_inflation) - 1)
            re_taxes *= (1 + gr.expense_inflation[gi_e])
            insurance *= (1 + gr.expense_inflation[gi_e])
            utilities *= (1 + gr.expense_inflation[gi_e])
            repairs *= (1 + gr.expense_inflation[gi_e])
            reserves *= (1 + gr.expense_inflation[gi_e])

        # P&L for this year
        rent_gpr = res_gpr + comm_gpr
        res_vacancy = res_gpr * inputs.residential_vacancy_rate
        comm_vacancy = comm_gpr * inputs.commercial_vacancy_rate
        other_vacancy = other_gross * inputs.other_income_vacancy_rate
        other_net = other_gross - other_vacancy
        total_egi = (res_gpr - res_vacancy) + (comm_gpr - comm_vacancy) + other_net

        mgmt_fee = rent_gpr * exp.management_fee_percent
        total_opex = re_taxes + insurance + utilities + repairs + mgmt_fee + reserves
        noi = total_egi - total_opex

        # Month-by-month debt service for this year
        year_interest = 0.0
        year_principal = 0.0
        balance_start = loan_balance

        for _ in range(12):
            if loan_balance <= 0 or monthly_rate <= 0:
                break
            month_counter += 1
            interest_payment = loan_balance * monthly_rate

            if io_active and month_counter <= io_period:
                # I/O month: interest only, no principal paydown
                year_interest += interest_payment
            else:
                # Amortizing month: full PMT
                monthly_pmt = loan["monthly_payment"]
                principal_payment = monthly_pmt - interest_payment
                if principal_payment > loan_balance:
                    principal_payment = loan_balance
                loan_balance -= principal_payment
                year_interest += interest_payment
                year_principal += principal_payment

        annual_ds = year_interest + year_principal
        # Origination fee is a one-time close cost — deducted from Year 1 CFADS
        # only. DSCR ignores it (it's a capital-structure cost, not an operating
        # obligation).
        year_origination_fee = loan.get("origination_fee", 0.0) if yr == 0 else 0.0
        cfads = noi - annual_ds - year_origination_fee
        dscr = noi / annual_ds if annual_ds > 0 else 0.0

        years.append({
            "year": yr + 1,
            "residential_gpr": res_gpr,
            "commercial_gpr": comm_gpr,
            "rent_gpr": rent_gpr,
            "other_income_net": other_net,
            "total_egi": total_egi,
            "management_fee": mgmt_fee,
            "total_opex": total_opex,
            "noi": noi,
            "debt_service": annual_ds,
            "interest": year_interest,
            "principal": year_principal,
            "origination_fee": year_origination_fee,
            "cfads": cfads,
            "dscr": dscr,
            "ending_balance": loan_balance,
        })

    balloon_payment = years[-1]["ending_balance"] if years else 0.0
    return {"years": years, "balloon_payment": balloon_payment}


# ─── Disposition ─────────────────────────────────────────────────────

def _build_disposition(property_value: float, disposition: Any) -> Dict[str, Any]:
    """Calculate net sale proceeds for a property disposition."""
    selling_cost_rate = 0.07  # 7% selling costs per the reference Excel model
    gross_sale_price = property_value
    selling_costs = gross_sale_price * selling_cost_rate
    net_sale_price = gross_sale_price - selling_costs

    broker_fee = gross_sale_price * disposition.broker_fee_percent
    lender_fee = disposition.current_loan_balance * disposition.lender_fee_percent
    prepay_penalty = disposition.current_loan_balance * 0.01  # 1% per Excel

    net_proceeds = (
        net_sale_price
        - broker_fee
        - lender_fee
        - disposition.loan_closing_fees
        - disposition.title_fees
        - prepay_penalty
        - disposition.current_loan_balance
        - disposition.unreturned_capital
    )

    return {
        "gross_sale_price": gross_sale_price,
        "selling_costs": selling_costs,
        "net_sale_price": net_sale_price,
        "broker_fee": broker_fee,
        "lender_fee": lender_fee,
        "loan_closing_fees": disposition.loan_closing_fees,
        "title_fees": disposition.title_fees,
        "prepay_penalty": prepay_penalty,
        "current_loan_balance": disposition.current_loan_balance,
        "unreturned_capital": disposition.unreturned_capital,
        "net_proceeds": net_proceeds,
    }
