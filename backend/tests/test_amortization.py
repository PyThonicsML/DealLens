import pytest
from app.services.amortization import calculate_const_loan_schedule, calculate_permanent_loan_schedule

def test_maple_avenue_const_loan_schedule():
    # Extracted exactly from Riverside Crossing/Maple Avenue Excel validation outputs earlier
    # Maple Avenue drawn balances (Month 1, 2, 3) 
    # Excel outputs showed interest in month 3 was -317.87
    # -317.87 / (0.08 / 12) = 47,680.50 drawn balance at start of Month 3
    drawn_balances = [0.0, 0.0, 47680.50, 119199.00, 214558.50]
    annual_rate = 0.08
    
    schedule = calculate_const_loan_schedule(drawn_balances, annual_rate)
    
    # Assert exact mappings
    assert schedule[0]["interest_payment"] == 0.0
    assert schedule[1]["interest_payment"] == 0.0
    assert schedule[2]["interest_payment"] == pytest.approx(-317.87, abs=0.01)
    assert schedule[3]["interest_payment"] == pytest.approx(-794.66, abs=0.01)
    assert schedule[4]["interest_payment"] == pytest.approx(-1430.39, abs=0.01)

def test_riverside_const_loan_schedule():
    # Excel outputs for Month 1 to 5 Interest: 0, 0, -5094.71, -12736.78, -22926.21
    # -5094.71 / (0.08 / 12) = 764,206.50
    drawn_balances = [0.0, 0.0, 764206.50, 1910517.00, 3438931.50]
    annual_rate = 0.08
    
    schedule = calculate_const_loan_schedule(drawn_balances, annual_rate)
    
    assert schedule[0]["interest_payment"] == 0.0
    assert schedule[1]["interest_payment"] == 0.0
    assert schedule[2]["interest_payment"] == pytest.approx(-5094.71, abs=0.01)
    assert schedule[3]["interest_payment"] == pytest.approx(-12736.78, abs=0.01)
    assert schedule[4]["interest_payment"] == pytest.approx(-22926.21, abs=0.01)

def test_maple_avenue_perm_loan_schedule():
    # Maple Avenue Perm Loan: $2,700,000 | 5.75% (0.0575) NOT 5.77% as Excel actually ran it directly at 5.75% 
    # We saw in the Python extraction that month 25 interest was -12937.5 ($2.7m * 0.0575 / 12)
    loan_amount = 2700000.0
    annual_rate = 0.0575
    amort_years = 30.0
    io_months = 12
    start_month = 25
    total_hold_months = 36 # Look at next year
    
    schedule = calculate_permanent_loan_schedule(
        loan_amount, annual_rate, amort_years, io_months, start_month, total_hold_months
    )
    
    # Month 1-24 are pre-perm
    assert schedule[0]["interest_payment"] == 0.0
    assert schedule[23]["interest_payment"] == 0.0
    
    # Month 25 is IO
    assert schedule[24]["interest_payment"] == pytest.approx(-12937.5)
    assert schedule[24]["principal_payment"] == 0.0
    
def test_riverside_perm_loan_schedule():
    # Riverside Crossing Perm Loan: $44,500,000 | 5.50% (0.055)
    # Month 25 IO interest should be: 44,500,000 * 0.055 / 12 = 203,958.33
    loan_amount = 44500000.0
    annual_rate = 0.055
    amort_years = 30.0
    io_months = 12
    start_month = 25
    total_hold_months = 40
    
    schedule = calculate_permanent_loan_schedule(
        loan_amount, annual_rate, amort_years, io_months, start_month, total_hold_months
    )
    
    # IO checks
    assert schedule[24]["interest_payment"] == pytest.approx(-203958.33, abs=0.01)
    assert schedule[24]["principal_payment"] == 0.0
    assert schedule[24]["total_payment"] == pytest.approx(-203958.33, abs=0.01)
    
    # Month 37 is first amortizing payment!
    # PMT(0.055/12, 30*12, 44500000) => 252666.11
    assert schedule[36]["total_payment"] == pytest.approx(-252666.11, abs=0.01)
    
    # Check interest allocation drops and principal increases slightly
    assert schedule[36]["interest_payment"] == pytest.approx(-203958.33, abs=0.01)
    assert schedule[36]["principal_payment"] == pytest.approx(-48707.78, abs=0.05)
    
    # Month 38 interest drops slightly
    expected_month_38_interest = -(44500000.0 - 48708.34) * (0.055 / 12)
    assert schedule[37]["interest_payment"] == pytest.approx(expected_month_38_interest, abs=0.01)
