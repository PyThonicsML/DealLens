import pytest
from app.models.proforma import RentRollInput, UnitTypeInput
from app.services.calculations import gross_potential_income

def test_gross_potential_income():
    rent_roll = RentRollInput(
        units=[
            UnitTypeInput(type_name="Studio", units=20, sf_per_unit=500, rent_per_month=1650),
            UnitTypeInput(type_name="1 Bedroom", units=116, sf_per_unit=710, rent_per_month=1882),
            UnitTypeInput(type_name="Commercial", units=4, sf_per_unit=3167.5, rent_per_sf_per_year=25)
        ]
    )
    
    res_pgi, com_pgi = gross_potential_income(rent_roll)
    
    # Calculate expected
    # Res: (20 * 1650 * 12) + (116 * 1882 * 12) = 396000 + 2619744 = 3015744
    expected_res = (20 * 1650 * 12) + (116 * 1882 * 12)
    
    # Com: 4 * 3167.5 * 25 = 316750
    expected_com = 4 * 3167.5 * 25
    
    assert res_pgi == pytest.approx(expected_res)
    assert com_pgi == pytest.approx(expected_com)

def test_validator_derived_rent():
    # Verify that commercial sf per year calculates the correct monthly per-unit rent
    commercial_unit = UnitTypeInput(
        type_name="Commercial", 
        units=1, 
        sf_per_unit=1200, 
        rent_per_sf_per_year=30
    )
    # Expected rent per month = (30 * 1200) / 12 = 3000
    assert commercial_unit.rent_per_month == pytest.approx(3000.0)
