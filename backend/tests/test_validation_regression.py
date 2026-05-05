import pytest
from app.models.proforma import ProformaModel
from app.services.orchestrator import build_120_month_cash_flow
from tests.riverside_payload import p_data
from tests.test_payloads import get_exact_maple_avenue_proforma

def test_riverside_regression():
    p_model = ProformaModel(**p_data)
    engine_res = build_120_month_cash_flow(p_model)
    irr = round(engine_res["project_irr"] * 100, 2)
    assert irr == 12.04, f"Riverside Crossing IRR drifted! Expected 12.04%, got {irr}%"

def test_maple_avenue_regression():
    h_data = get_exact_maple_avenue_proforma()
    
    # Baseline constraints confirmed
    h_data['dashboard']['budget']['interest_reserve'] = 0
    h_data['dashboard']['budget']['financing_cost_upfront_ratio'] = 0.5
    h_data['dashboard']['mezz_toggle'] = False
    
    h_model = ProformaModel(**h_data)
    engine_res = build_120_month_cash_flow(h_model)
    irr = round(engine_res["project_irr"] * 100, 2)
    assert irr == 10.99, f"Maple Avenue IRR drifted! Expected 10.99%, got {irr}%"
