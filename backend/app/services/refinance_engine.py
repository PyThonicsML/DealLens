"""
Refinance Proforma Engine — Completely separate code path from the ground-up orchestrator.

Handles stabilized-property refinance analysis:
  - P&L: Residential + Commercial rent rolls → GPR → Vacancy → EGI → NOI
  - Loan Sizing: Value from cap rate, constrained by LTV / DSCR / Debt Yield
  - 5-Year Projection: Per-year growth rates, month-by-month amortization
"""

import math
from typing import Dict, Any, List
from app.models.proforma import RefinanceInputs


def build_refinance_proforma(inputs: RefinanceInputs) -> Dict[str, Any]:
    """Main entry point for refinance deal calculation."""

    pnl = _build_pnl(inputs)
    loan = _size_loan(pnl["noi"], inputs.loan_assumptions)
    projection = _build_5yr_projection(inputs, pnl, loan)

    return {
        "deal_type": "refinance",
        "pnl": pnl,
        "loan_sizing": loan,
        "projection": projection,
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

def _size_loan(noi: float, loan: Any) -> Dict[str, Any]:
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

    # Final loan = floor of min(all three) to nearest $10,000
    raw_min = min(ltv_loan, dscr_loan, dy_loan)
    final_loan = math.floor(raw_min / 10000) * 10000

    # Annual debt service on final loan
    annual_debt_service = final_loan * annual_ds_per_dollar if annual_ds_per_dollar > 0 else 0.0
    actual_dscr = noi / annual_debt_service if annual_debt_service > 0 else 0.0
    actual_ltv = final_loan / value if value > 0 else 0.0
    actual_dy = noi / final_loan if final_loan > 0 else 0.0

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

    for yr in range(5):
        # Year 1 uses base values; Year 2+ applies growth from previous year
        if yr > 0:
            growth_idx = yr - 1  # growth_rates[0] applies Y1→Y2 transition
            res_gpr *= (1 + gr.residential_rent_growth[growth_idx])
            comm_gpr *= (1 + gr.commercial_rent_growth[growth_idx])
            other_gross *= (1 + gr.other_income_growth[growth_idx])
            re_taxes *= (1 + gr.expense_inflation[growth_idx])
            insurance *= (1 + gr.expense_inflation[growth_idx])
            utilities *= (1 + gr.expense_inflation[growth_idx])
            repairs *= (1 + gr.expense_inflation[growth_idx])
            reserves *= (1 + gr.expense_inflation[growth_idx])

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

        # Month-by-month amortization for this year
        year_interest = 0.0
        year_principal = 0.0
        balance_start = loan_balance

        for _ in range(12):
            if loan_balance <= 0 or monthly_rate <= 0:
                break
            interest_payment = loan_balance * monthly_rate
            monthly_pmt = loan["monthly_payment"]
            principal_payment = monthly_pmt - interest_payment
            if principal_payment > loan_balance:
                principal_payment = loan_balance
            loan_balance -= principal_payment
            year_interest += interest_payment
            year_principal += principal_payment

        annual_ds = year_interest + year_principal
        cfads = noi - annual_ds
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
            "cfads": cfads,
            "dscr": dscr,
            "ending_balance": loan_balance,
        })

    return {"years": years}
