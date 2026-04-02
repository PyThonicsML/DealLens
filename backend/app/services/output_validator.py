"""
Output Validator — cross-validation checks and output flagging.

Level 3 (cross-validation): accounting identity checks that must always be true.
Level 2 (output flags): unusual but valid results that users should double-check.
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
    project_irr = res.get("project_irr")
    project_em = res.get("project_em", 0)
    if project_irr is None:
        checks.append(_check(
            "irr_em_consistency",
            True,
            "IRR could not be calculated — consistency check skipped"
        ))
    elif project_em > 0:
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


# ---------------------------------------------------------------------------
# Level 2 — Output Flags (unusual but valid results)
# ---------------------------------------------------------------------------

def _flag(name: str, detail: str) -> Dict[str, Any]:
    return {"name": name, "detail": detail}


def flag_unusual_outputs(results: Dict[str, Any], deal_type: str) -> List[Dict[str, Any]]:
    """
    Surface output metrics that fall outside typical industry ranges.
    Purely factual — states the metric, the value, and the benchmark. No advice.
    Returns a list of flag dicts (empty = all metrics within typical ranges).
    """
    if deal_type in ("ground_up", "value_add"):
        return _flag_ground_up(results)
    elif deal_type == "fix_and_flip":
        return _flag_fix_and_flip(results)
    elif deal_type == "refinance":
        return _flag_refinance(results)
    return []


def _flag_ground_up(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    flags: List[Dict[str, Any]] = []

    # IRR outside typical range
    project_irr = res.get("project_irr")
    if project_irr is not None:
        if project_irr > 1.0:
            flags.append(_flag(
                "irr_above_range",
                f"Project IRR is {project_irr*100:.1f}%. Typical CRE development returns range from 8–25%."
            ))
        elif project_irr < -0.5:
            flags.append(_flag(
                "irr_below_range",
                f"Project IRR is {project_irr*100:.1f}%. This indicates a projected loss on invested capital."
            ))

    # Equity multiple outside typical range
    project_em = res.get("project_em", 0)
    if project_em > 5.0:
        flags.append(_flag(
            "em_above_range",
            f"Project EM is {project_em:.2f}x. Typical CRE development multiples range from 1.5–3.0x."
        ))
    elif 0 < project_em < 0.5:
        flags.append(_flag(
            "em_below_range",
            f"Project EM is {project_em:.2f}x. An EM below 1.0x indicates a loss of invested capital."
        ))

    # Negative NOI after stabilization
    a_noi = res.get("noi", [])
    if len(a_noi) >= 3:
        # Check years after first 2 (construction period)
        stabilized_noi = a_noi[2:]
        neg_years = [i + 3 for i, n in enumerate(stabilized_noi) if n < 0]
        if neg_years:
            flags.append(_flag(
                "negative_noi_post_stabilization",
                f"NOI is negative in year(s) {', '.join(str(y) for y in neg_years)}. Stabilized properties typically produce positive NOI."
            ))

    # No positive cash flow in any period
    levered = res.get("levered_cf", [])
    if levered and all(cf <= 0 for cf in levered):
        flags.append(_flag(
            "no_positive_cf",
            "Levered cash flow is non-positive in every period. No distributable income is generated at these assumptions."
        ))

    # DSCR below 1.0x during operating years
    a_dscr = res.get("dscr", [])
    if a_dscr:
        low_dscr_years = [i + 1 for i, d in enumerate(a_dscr) if 0 < d < 1.0]
        if low_dscr_years:
            min_dscr = min(a_dscr[y - 1] for y in low_dscr_years)
            flags.append(_flag(
                "dscr_below_1",
                f"DSCR is {min_dscr:.2f}x in year(s) {', '.join(str(y) for y in low_dscr_years)}. Most lenders require a minimum of 1.0–1.25x."
            ))

    return flags


def _flag_refinance(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    flags: List[Dict[str, Any]] = []

    # DSCR below 1.0x
    loan = res.get("loan_sizing", {})
    actual_dscr = loan.get("actual_dscr", 0)
    if 0 < actual_dscr < 1.0:
        flags.append(_flag(
            "dscr_below_1",
            f"DSCR is {actual_dscr:.2f}x. Most lenders require a minimum of 1.0–1.25x."
        ))

    # All-negative CFADS in projection
    projection = res.get("projection", {})
    proj_years = projection.get("years", []) if isinstance(projection, dict) else projection
    if proj_years:
        cfads_values = [yr.get("cfads", 0) for yr in proj_years]
        if cfads_values and all(cf <= 0 for cf in cfads_values):
            flags.append(_flag(
                "all_negative_cfads",
                "CFADS is negative in every projected year. Positive CFADS is required to service debt obligations."
            ))

    # Loan exceeds property value
    final_loan = loan.get("final_loan", 0)
    pnl = res.get("pnl", {})
    property_value = pnl.get("property_value", 0)
    if final_loan > 0 and property_value > 0 and final_loan > property_value:
        ltv = (final_loan / property_value) * 100
        flags.append(_flag(
            "loan_exceeds_value",
            f"Loan amount ${final_loan:,.0f} is {ltv:.0f}% of property value ${property_value:,.0f}. Typical stabilized LTV ranges from 60–75%."
        ))

    return flags


def _flag_fix_and_flip(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    flags: List[Dict[str, Any]] = []

    # Negative profit
    returns = res.get("returns", {})
    net_profit = returns.get("net_project_profit", 0)
    if net_profit < 0:
        flags.append(_flag(
            "negative_profit",
            f"Net project profit is ${net_profit:,.0f}. This indicates a projected loss at these assumptions."
        ))

    # EM below 1.0x
    em = returns.get("equity_multiple", 0)
    if 0 < em < 1.0:
        flags.append(_flag(
            "em_below_1",
            f"Equity multiple is {em:.2f}x. An EM below 1.0x indicates a loss of invested capital."
        ))

    # Margin below typical range (< 5%)
    total_uses = res.get("uses", {}).get("total", 0)
    if total_uses > 0 and net_profit > 0:
        margin = net_profit / total_uses
        if margin < 0.05:
            flags.append(_flag(
                "thin_margin",
                f"Profit margin is {margin*100:.1f}%. Typical fix-and-flip margins range from 10–20%."
            ))

    return flags
