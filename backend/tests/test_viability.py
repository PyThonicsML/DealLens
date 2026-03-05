import pytest
from app.services.viability import viability_flags, calculate_max_loan_amount
from app.models.proforma import DebtAssumptions

def test_viability_flags_fail():
    # Build to Cap: 6.0%, Exit Cap: 5.5% (Spread: 50 bps, FAIL)
    result = viability_flags(0.06, 0.055)
    
    assert result["is_viable"] is False
    assert len(result["flags"]) == 1
    assert result["flags"][0]["code"] == "LOW_SPREAD"

def test_viability_flags_pass():
    # Build to Cap: 7.0%, Exit Cap: 5.5% (Spread: 150 bps, PASS)
    result = viability_flags(0.07, 0.055)
    
    assert result["is_viable"] is True
    assert len(result["flags"]) == 0

def test_calculate_max_loan_amount():
    debt = DebtAssumptions(
        max_ltv=0.65,
        max_ltc=0.80,
        min_dscr=1.25,
        min_debt_yield=0.085,
        interest_rate=0.08
    )
    
    total_budget = 62_587_170
    stabilized_noi = 3_790_554
    exit_cap_rate = 0.055
    
    # Constraints Math:
    # 1. LTV = (NOI / Cap) * 0.65 = (3790554/0.055) * 0.65 = 44,797,456
    # 2. LTC = Budget * 0.80 = 62587170 * 0.80 = 50,069,736
    # 3. DSCR = (NOI/1.25)/0.08 = (3032443.2) / 0.08 = 37,905,540
    # 4. Debt Yield = NOI / 0.085 = 3790554 / 0.085 = 44,594,752
    
    # Min is DSCR = 37,905,540
    # Rounded down to nearest 10,000 = 37,900,000
    
    max_loan, constraints = calculate_max_loan_amount(
        debt, total_budget, stabilized_noi, exit_cap_rate
    )
    
    assert max_loan == 37_900_000.0
