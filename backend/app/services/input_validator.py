"""
Input Validator — catches bad data before it reaches the engine.

Hard errors: values that crash the engine or produce impossible math.
Warnings: unusual values that the user should double-check.
"""

from typing import Dict, Any, List, Optional
from app.models.proforma import ProformaModel, DealType


def _err(field: str, value: Any, message: str, section: int = 0) -> Dict[str, Any]:
    return {"field": field, "value": value, "message": message, "section": section, "level": "error"}


def _warn(field: str, value: Any, message: str, section: int = 0) -> Dict[str, Any]:
    return {"field": field, "value": value, "message": message, "section": section, "level": "warning"}


def validate_inputs(proforma: ProformaModel) -> Dict[str, List[Dict[str, Any]]]:
    """
    Validate proforma inputs before engine execution.
    Returns {"errors": [...], "warnings": [...]}.
    Empty errors list = safe to run.
    """
    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    deal_type = proforma.deal_type

    if deal_type in (DealType.ground_up, DealType.value_add):
        _validate_ground_up(proforma, errors, warnings)
    elif deal_type == DealType.refinance and proforma.refinance:
        _validate_refinance(proforma, errors, warnings)
    elif deal_type == DealType.fix_and_flip and proforma.fix_and_flip:
        _validate_fix_and_flip(proforma, errors, warnings)

    return {"errors": errors, "warnings": warnings}


def _validate_ground_up(proforma: ProformaModel, errors: list, warnings: list):
    db = proforma.dashboard
    if db is None:
        errors.append(_err("dashboard", None, "Dashboard inputs are required"))
        return

    # --- HARD ERRORS (engine will crash) ---

    # Cap rate = 0 → divide by zero in projected_value and exit valuation
    if db.exit_cap_rate == 0:
        errors.append(_err("exit_cap_rate", 0, "Exit cap rate cannot be 0% — causes divide-by-zero in valuation", section=3))

    # Purchase price / land cost
    land = db.budget.land_purchase if db.budget else 0
    construction = db.budget.construction_base if db.budget else 0
    if land <= 0 and construction <= 0:
        errors.append(_err("land_purchase", land, "Land purchase or construction cost must be greater than $0", section=7))

    # Empty or zero hard cost draws → divide-by-zero in S-curve calculation
    draws = db.budget.hard_cost_draws if db.budget else []
    if not draws or sum(draws) <= 0:
        errors.append(_err("hard_cost_draws", len(draws) if draws else 0,
                          "Construction budget must include at least one draw amount greater than zero", section=7))

    # Total units = 0 with rent roll
    if proforma.rent_roll and proforma.rent_roll.units:
        total_units = sum(u.units for u in proforma.rent_roll.units)
        has_rent = any(u.rent_per_month > 0 or (u.rent_per_sf_per_year or 0) > 0 for u in proforma.rent_roll.units)
        if total_units == 0 and has_rent:
            errors.append(_err("total_units", 0, "Total units cannot be 0 when rent roll has entries", section=5))

    # GP + LP != 100%
    gp_lp_sum = round(db.gp_equity_percent + db.lp_equity_percent, 4)
    if abs(gp_lp_sum - 1.0) > 0.01:
        errors.append(_err("gp_equity_percent", f"{db.gp_equity_percent*100:.1f}% + {db.lp_equity_percent*100:.1f}%",
                          f"GP + LP equity must equal 100% (currently {gp_lp_sum*100:.1f}%)", section=10))

    # Sale date before acquisition date
    if db.acquisition_date and hasattr(db, 'hold_period_years') and db.hold_period_years <= 0:
        errors.append(_err("hold_period_years", db.hold_period_years,
                          "Hold period must be positive — sale date must be after acquisition date", section=3))

    # --- WARNINGS (unusual but technically possible) ---

    # Cap rate
    if db.exit_cap_rate > 0.15:
        warnings.append(_warn("exit_cap_rate", f"{db.exit_cap_rate*100:.1f}%",
                              f"Exit cap rate of {db.exit_cap_rate*100:.1f}% is unusually high — typical range is 3-10%", section=3))
    elif 0 < db.exit_cap_rate < 0.01:
        warnings.append(_warn("exit_cap_rate", f"{db.exit_cap_rate*100:.2f}%",
                              f"Exit cap rate of {db.exit_cap_rate*100:.2f}% is unusually low — did you mean {db.exit_cap_rate*100*100:.1f}%?", section=3))

    # Vacancy
    if db.vacancy_rate > 0.40:
        warnings.append(_warn("vacancy_rate", f"{db.vacancy_rate*100:.0f}%",
                              f"Vacancy rate of {db.vacancy_rate*100:.0f}% is unusually high — typical stabilized range is 3-10%", section=3))

    # Rent growth
    if db.rent_growth_rate > 0.10:
        warnings.append(_warn("rent_growth_rate", f"{db.rent_growth_rate*100:.1f}%",
                              f"Rent growth of {db.rent_growth_rate*100:.1f}% annually is very aggressive", section=3))
    elif db.rent_growth_rate < -0.05:
        warnings.append(_warn("rent_growth_rate", f"{db.rent_growth_rate*100:.1f}%",
                              f"Rent decline of {abs(db.rent_growth_rate)*100:.1f}% annually is severe", section=3))

    # OpEx growth
    if db.opex_growth_rate > 0.08:
        warnings.append(_warn("opex_growth_rate", f"{db.opex_growth_rate*100:.1f}%",
                              f"OpEx growth of {db.opex_growth_rate*100:.1f}% is unusually high", section=3))

    # Interest rates
    for label, debt, sec in [
        ("Construction", db.construction_debt, 8),
        ("Permanent", db.permanent_debt, 8),
    ]:
        if debt.interest_rate > 0.20:
            warnings.append(_warn(f"{label.lower()}_interest_rate", f"{debt.interest_rate*100:.1f}%",
                                  f"{label} interest rate of {debt.interest_rate*100:.1f}% is very high — did you mean {debt.interest_rate*100:.1f}%?", section=sec))
        if debt.max_ltv > 0.95:
            warnings.append(_warn(f"{label.lower()}_max_ltv", f"{debt.max_ltv*100:.0f}%",
                                  f"{label} LTV of {debt.max_ltv*100:.0f}% exceeds typical max of 80-90%", section=sec))
        if debt.max_ltc > 0.95:
            warnings.append(_warn(f"{label.lower()}_max_ltc", f"{debt.max_ltc*100:.0f}%",
                                  f"{label} LTC of {debt.max_ltc*100:.0f}% exceeds typical max of 80-90%", section=sec))
        if 0 < debt.min_dscr < 1.0:
            warnings.append(_warn(f"{label.lower()}_min_dscr", debt.min_dscr,
                                  f"{label} DSCR of {debt.min_dscr:.2f}x is below breakeven (1.0x)", section=sec))

    # Closing costs / sales commission
    if db.closing_costs > 0.10:
        warnings.append(_warn("closing_costs", f"{db.closing_costs*100:.1f}%",
                              f"Closing costs of {db.closing_costs*100:.1f}% is unusually high", section=3))
    if db.sales_commission_base > 0.10:
        warnings.append(_warn("sales_commission", f"{db.sales_commission_base*100:.1f}%",
                              f"Sales commission of {db.sales_commission_base*100:.1f}% is unusually high", section=3))


def _validate_refinance(proforma: ProformaModel, errors: list, warnings: list):
    inputs = proforma.refinance

    # --- HARD ERRORS ---
    la = inputs.loan_assumptions
    if la.cap_rate == 0:
        errors.append(_err("cap_rate", 0, "Cap rate cannot be 0% — causes divide-by-zero in property valuation", section=7))

    # Must have at least one unit
    total_units = len(inputs.residential_units) + len(inputs.commercial_tenants)
    if total_units == 0:
        errors.append(_err("units", 0, "At least one residential unit or commercial tenant is required", section=2))

    # --- WARNINGS ---
    if la.cap_rate > 0.15:
        warnings.append(_warn("cap_rate", f"{la.cap_rate*100:.1f}%",
                              f"Cap rate of {la.cap_rate*100:.1f}% is unusually high", section=7))

    if la.interest_rate > 0.15:
        warnings.append(_warn("interest_rate", f"{la.interest_rate*100:.1f}%",
                              f"Interest rate of {la.interest_rate*100:.1f}% is very high", section=7))

    if la.ltv > 0.90:
        warnings.append(_warn("ltv", f"{la.ltv*100:.0f}%",
                              f"LTV of {la.ltv*100:.0f}% exceeds typical max of 75-80%", section=7))

    for unit in inputs.residential_units:
        if unit.monthly_rent <= 0:
            warnings.append(_warn("monthly_rent", unit.monthly_rent,
                                  f"Unit has $0 rent — this will reduce NOI", section=3))
            break  # Don't spam warnings for every unit


def _validate_fix_and_flip(proforma: ProformaModel, errors: list, warnings: list):
    inputs = proforma.fix_and_flip

    # --- HARD ERRORS ---
    if inputs.purchase_price <= 0:
        errors.append(_err("purchase_price", inputs.purchase_price,
                          "Purchase price must be greater than $0", section=4))

    if inputs.arv_per_sf <= 0 and inputs.purchase_price <= 0:
        errors.append(_err("arv_per_sf", inputs.arv_per_sf,
                          "ARV per SF must be greater than $0", section=4))

    sf = inputs.property_info.sf or 0
    if sf <= 0:
        errors.append(_err("sf", sf, "Property square footage must be greater than 0", section=2))

    # --- WARNINGS ---
    hold = inputs.timing.hold_months
    if hold > 36:
        warnings.append(_warn("hold_months", hold,
                              f"Hold period of {hold} months is unusual for a fix & flip — typical max is 24-36 months", section=3))

    if inputs.financing.ltc_percent > 0.90:
        warnings.append(_warn("ltc_percent", f"{inputs.financing.ltc_percent*100:.0f}%",
                              f"LTC of {inputs.financing.ltc_percent*100:.0f}% is very aggressive for a flip", section=6))

    if inputs.financing.interest_rate > 0.18:
        warnings.append(_warn("interest_rate", f"{inputs.financing.interest_rate*100:.1f}%",
                              f"Interest rate of {inputs.financing.interest_rate*100:.1f}% is very high", section=6))
