from app.models.proforma import RentRollInput, DashboardInputs
from typing import Tuple, Dict, Any

def gross_potential_income(rent_roll: RentRollInput) -> Tuple[float, float]:
    """
    Calculates the Gross Potential Income (PGI) from the Rent Roll.
    Returns a tuple of (annual_residential_pgi, annual_commercial_pgi).
    """
    res_pgi = 0.0
    com_pgi = 0.0
    
    for unit in rent_roll.units:
        annual_rent = unit.units * unit.rent_per_month * 12.0
        
        if 'commercial' in unit.type_name.lower():
            com_pgi += annual_rent
        else:
            res_pgi += annual_rent
            
    return res_pgi, com_pgi

def calculate_egi(rent_roll: RentRollInput, dashboard: DashboardInputs) -> Dict[str, float]:
    """
    Calculates Effective Gross Income (EGI).
    EGI = (Residential PGI + Commercial PGI + Other Income) * (1 - Vacancy Rate)
    """
    res_pgi, com_pgi = gross_potential_income(rent_roll)
    total_pgi = res_pgi + com_pgi + dashboard.other_income_annual
    
    vacancy_loss = total_pgi * dashboard.vacancy_rate
    egi = total_pgi - vacancy_loss
    
    return {
        "residential_pgi": res_pgi,
        "commercial_pgi": com_pgi,
        "other_income": dashboard.other_income_annual,
        "total_pgi": total_pgi,
        "vacancy_loss": -vacancy_loss,
        "egi": egi
    }

def calculate_opex(rent_roll: RentRollInput, dashboard: DashboardInputs, egi_data: Dict[str, float]) -> Dict[str, float]:
    """
    Calculates Total Operating Expenses (OpEx).
    Includes base residential and commercial opex, plus the derived management fee (4.5% of Residential EGI).
    """
    # Specifically calculate Res EGI to apply management fee correctly
    res_total_pgi = egi_data["residential_pgi"] + egi_data["other_income"]
    res_vacancy_loss = res_total_pgi * dashboard.vacancy_rate
    res_egi = res_total_pgi - res_vacancy_loss
    
    management_fee = res_egi * dashboard.management_fee_percent
    
    total_opex = dashboard.residential_opex_annual + dashboard.commercial_opex_annual + management_fee
    
    return {
        "residential_opex_base": dashboard.residential_opex_annual,
        "commercial_opex_base": dashboard.commercial_opex_annual,
        "management_fee": management_fee,
        "total_opex": total_opex
    }
