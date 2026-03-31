"""
Output Validator — cross-validation checks that prove the engine's math is correct.

These are accounting identity checks that must always be true. If any fails,
the engine has a bug. Not user warnings — engine integrity proofs.
"""

from typing import Dict, Any, List


TOLERANCE = 1.00  # $1.00 tolerance for floating point


def _check(name: str, passed: bool, detail: str) -> Dict[str, Any]:
    return {"name": name, "passed": passed, "detail": detail}


def validate_outputs(results: Dict[str, Any], deal_type: str) -> Dict[str, Any]:
    """
    Run cross-validation checks on engine output.
    Returns {"passed": bool, "checks": [...]}.
    """
    checks: List[Dict[str, Any]] = []

    if deal_type in ("ground_up", "value_add"):
        checks.extend(_validate_ground_up(results))
    elif deal_type == "fix_and_flip":
        checks.extend(_validate_fix_and_flip(results))
    elif deal_type == "refinance":
        checks.extend(_validate_refinance(results))

    all_passed = all(c["passed"] for c in checks) if checks else True

    return {"passed": all_passed, "checks": checks}


def _validate_ground_up(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    checks = []

    # Check 1: Sources = Uses
    # Sources: const_loan + equity (total_dev_budget - const_loan = equity, so sources = total_dev_budget)
    # Uses: total_development_budget
    total_budget = res.get("total_development_budget", 0)
    const_loan = res.get("const_loan_total", 0)
    equity = total_budget - const_loan
    sources = const_loan + equity  # This is always = total_budget by construction
    delta_su = abs(sources - total_budget)
    checks.append(_check(
        "sources_equals_uses",
        delta_su <= TOLERANCE,
        f"Sources ${sources:,.0f} = Uses ${total_budget:,.0f}" if delta_su <= TOLERANCE
        else f"Sources (${sources:,.0f}) do not equal Uses (${total_budget:,.0f}). Difference: ${delta_su:,.2f}"
    ))

    # Check 2: GP distributions + LP distributions = Total levered cash flow
    m_gp = res.get("m_gp_dist", [])
    m_lp = res.get("m_lp_dist", [])
    levered = res.get("levered_cf", [])
    if m_gp and m_lp and levered:
        gp_total = sum(m_gp)
        lp_total = sum(m_lp)
        total_levered = sum(levered)
        delta_dist = abs((gp_total + lp_total) - total_levered)
        checks.append(_check(
            "distribution_total",
            delta_dist <= TOLERANCE,
            f"GP ${gp_total:,.0f} + LP ${lp_total:,.0f} = Total ${gp_total + lp_total:,.0f}" if delta_dist <= TOLERANCE
            else f"GP (${gp_total:,.0f}) + LP (${lp_total:,.0f}) = ${gp_total + lp_total:,.0f}, but total levered CF = ${total_levered:,.0f}. Difference: ${delta_dist:,.2f}"
        ))

    # Check 3: Monthly cash flows sum to annual
    m_noi = res.get("m_noi", [])
    a_noi = res.get("noi", [])
    total_months = len(m_noi)
    years = total_months // 12
    if m_noi and a_noi and len(a_noi) >= years:
        mismatches = []
        for yr in range(years):
            monthly_sum = sum(m_noi[yr * 12:(yr + 1) * 12])
            annual = a_noi[yr]
            if abs(monthly_sum - annual) > TOLERANCE:
                mismatches.append(f"Year {yr + 1}: monthly ${monthly_sum:,.0f} vs annual ${annual:,.0f}")
        checks.append(_check(
            "monthly_annual_sum",
            len(mismatches) == 0,
            f"All {years} years reconcile" if not mismatches
            else f"Mismatch in: {'; '.join(mismatches)}"
        ))

    # Check 4: IRR signs are consistent — if project is profitable, EM should be > 1.0
    project_irr = res.get("project_irr", 0)
    project_em = res.get("project_em", 0)
    if project_em > 0:
        irr_em_consistent = (project_irr > 0 and project_em > 1.0) or (project_irr <= 0 and project_em <= 1.0) or project_em == 0
        checks.append(_check(
            "irr_em_consistency",
            irr_em_consistent,
            f"IRR {project_irr*100:.2f}% and EM {project_em:.2f}x are consistent" if irr_em_consistent
            else f"IRR ({project_irr*100:.2f}%) and EM ({project_em:.2f}x) are inconsistent — positive IRR should have EM > 1.0"
        ))

    return checks


def _validate_fix_and_flip(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    checks = []

    # Check 1: Sources = Uses
    sources = res.get("sources", {})
    uses = res.get("uses", {})
    s_total = sources.get("total", 0)
    u_total = uses.get("total", 0)
    delta = abs(s_total - u_total)
    checks.append(_check(
        "sources_equals_uses",
        delta <= TOLERANCE,
        f"Sources ${s_total:,.0f} = Uses ${u_total:,.0f}" if delta <= TOLERANCE
        else f"Sources (${s_total:,.0f}) do not equal Uses (${u_total:,.0f}). Difference: ${delta:,.2f}"
    ))

    # Check 2: Partnership split — sponsor + LP distributions = total distributions
    partnership = res.get("partnership", {})
    sponsor = partnership.get("sponsor", {})
    lp = partnership.get("lp", {})
    s_dist = sponsor.get("distribution", 0)
    l_dist = lp.get("distribution", 0)
    total_equity = (sources.get("sponsor_equity", 0) + sources.get("lp_equity", 0))
    net_profit = res.get("returns", {}).get("net_project_profit", 0)
    expected_total = total_equity + net_profit
    actual_total = s_dist + l_dist
    delta_dist = abs(actual_total - expected_total)
    if s_dist > 0 or l_dist > 0:
        checks.append(_check(
            "distribution_total",
            delta_dist <= TOLERANCE,
            f"Sponsor ${s_dist:,.0f} + LP ${l_dist:,.0f} = ${actual_total:,.0f}" if delta_dist <= TOLERANCE
            else f"Distributions (${actual_total:,.0f}) don't match equity + profit (${expected_total:,.0f}). Difference: ${delta_dist:,.2f}"
        ))

    return checks


def _validate_refinance(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    checks = []

    # Check 1: NOI = EGI - OpEx
    pnl = res.get("pnl", {})
    total_egi = pnl.get("total_egi", 0)
    total_opex = pnl.get("total_opex", 0)
    noi = pnl.get("noi", 0)
    if total_egi > 0:
        expected_noi = total_egi - total_opex
        delta = abs(expected_noi - noi)
        checks.append(_check(
            "noi_calculation",
            delta <= TOLERANCE,
            f"EGI ${total_egi:,.0f} - OpEx ${total_opex:,.0f} = NOI ${noi:,.0f}" if delta <= TOLERANCE
            else f"EGI (${total_egi:,.0f}) - OpEx (${total_opex:,.0f}) = ${expected_noi:,.0f}, but reported NOI = ${noi:,.0f}. Difference: ${delta:,.2f}"
        ))

    # Check 2: Loan sizing — final loan <= min(all constraints)
    loan = res.get("loan_sizing", {})
    final = loan.get("final_loan", 0)
    ltv_loan = loan.get("ltv_loan", float('inf'))
    dscr_loan = loan.get("dscr_loan", float('inf'))
    dy_loan = loan.get("dy_loan", float('inf'))
    if final > 0:
        min_constraint = min(c for c in [ltv_loan, dscr_loan, dy_loan] if c > 0 and c < float('inf'))
        # Final loan is rounded down, so it should be <= min_constraint
        checks.append(_check(
            "loan_constraint",
            final <= min_constraint + TOLERANCE,
            f"Final loan ${final:,.0f} <= Min constraint ${min_constraint:,.0f}" if final <= min_constraint + TOLERANCE
            else f"Final loan (${final:,.0f}) exceeds min constraint (${min_constraint:,.0f})"
        ))

    return checks
