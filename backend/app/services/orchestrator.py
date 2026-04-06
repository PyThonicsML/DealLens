import datetime
import logging
import math
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

from app.models.proforma import ProformaModel, DebtSizingMethod, WaterfallStructure, ExitValuation, ConstructionDraws, RentGrowthModel
from app.models.engine_output import GroundUpOutput
from app.services.calculations import calculate_egi, calculate_opex
from app.services.budget import calculate_budget
from app.services.loans import calculate_construction_loan, calculate_permanent_loan, calculate_mezzanine_loan
from app.services.returns import calculate_sale_proceeds, calculate_equity_multiple, calculate_xirr, generate_annual_dates

def get_next_month(dt: datetime.date) -> datetime.date:
    m = dt.month + 1
    y = dt.year
    if m > 12:
        m = 1
        y += 1
    return datetime.date(y, m, 1)

def build_120_month_cash_flow(proforma: ProformaModel) -> GroundUpOutput:
    # 1. Base Variables
    db = proforma.dashboard
    # hold_period_months from model_settings overrides dashboard.hold_period_years when explicitly set
    if proforma.model_settings is not None and proforma.model_settings.hold_period_months != 120:
        total_months = proforma.model_settings.hold_period_months
    else:
        total_months = int(db.hold_period_years * 12)
    sale_month = db.sale_month if db.sale_month > 0 else total_months
    
    # Analyze phases
    phase_dict = {p.phase_name.lower(): p for p in db.phases}
    
    acq_phase = phase_dict.get("acquisition")
    design_phase = phase_dict.get("design")
    const_phase = phase_dict.get("construction")
    lease_phase = phase_dict.get("lease-up")
    stab_phase = phase_dict.get("stabilization")
    
    # Fallback bounds if not explicitly provided
    acq_m = int(acq_phase.start_month) if acq_phase else 1
    design_m_start = int(design_phase.start_month) if design_phase else 2
    design_m_end = int(design_phase.end_month) if design_phase else 2
    const_m_start = int(const_phase.start_month) if const_phase else 3
    const_m_end = int(const_phase.end_month) if const_phase else 20
    lease_m_start = int(lease_phase.start_month) if lease_phase else -1
    if lease_m_start == -1:
        raise ValueError("Missing 'lease-up' phase definition in payload.")
        
    lease_m_end = int(lease_phase.end_month) if lease_phase else -1
    if lease_m_end == -1:
        raise ValueError("Missing 'lease-up' end_month definition in payload.")
    
    stab_m_start = int(stab_phase.start_month) if stab_phase else -1
    if stab_m_start == -1:
        raise ValueError("Missing 'stabilization' phase definition in payload.")
    perm_funding_month = db.perm_debt_start_month if db.perm_debt_start_month else stab_m_start
    
    # Phase mapping
    # Maple Avenue test might not have all these explicitly, so fallback handles it
    
    # 2. Budget
    budget_res = calculate_budget(db.budget, db)
    total_uses = budget_res["total_budget"]
    
    land_costs = budget_res["land_costs"]
    hard_costs = budget_res["hard_costs"]
    soft_costs = budget_res["soft_costs"]
    
    # 3. Financing Sizing
    # Max debt limits require NOI. We must calculate Stabilized NOI.
    # Stabilized NOI is Year 3 NOI (m=25-36)
    egi_base = calculate_egi(proforma.rent_roll, db)
    opex_base = calculate_opex(proforma.rent_roll, db, egi_base)
    
    # Let's project stabilized NOI at year 0 (in-place)
    stab_egi = egi_base["egi"]
    stab_opex = - opex_base["total_opex"]
    stabilized_noi = stab_egi + stab_opex
    
    # Let's project exit value
    exit_cap_rate = db.exit_cap_rate if db.exit_cap_rate > 0 else 0.05
    projected_value = stabilized_noi / exit_cap_rate
    
    _dsm = (
        proforma.model_settings.debt_sizing_method
        if proforma.model_settings is not None
        else DebtSizingMethod.dscr
    )
    const_loan_total, const_c = calculate_construction_loan(
        db.construction_debt, total_uses, stabilized_noi, projected_value,
        debt_sizing_method=_dsm,
    )
    perm_loan_total, perm_c = calculate_permanent_loan(
        db.permanent_debt, stabilized_noi, projected_value,
        debt_sizing_method=_dsm,
    )

    perm_loan_fee_percent = db.permanent_debt.loan_fees if db.permanent_debt.loan_fees else 0.01
    mezz_loan_total = 0.0
    if db.mezz_toggle:
        mezz_loan_total, mezz_c = calculate_mezzanine_loan(
            db.mezzanine_debt, const_loan_total, perm_loan_total,
            perm_loan_fee_percent, total_uses, projected_value
        )

    logger.debug("Loan sizing: NOI=%.2f Cap=%.4f Val=%.2f Perm=%.2f Mezz=%.2f",
                 stabilized_noi, exit_cap_rate, projected_value, perm_loan_total, mezz_loan_total)
    
    equity_total = total_uses - const_loan_total
    
    # 4. Monthly 120 Setup
    m_egi = [0.0] * total_months
    m_opex = [0.0] * total_months
    m_noi = [0.0] * total_months
    m_soft_costs = [0.0] * total_months
    m_hard_costs = [0.0] * total_months
    m_dev_costs = [0.0] * total_months
    
    m_const_draws = [0.0] * total_months
    m_const_interest = [0.0] * total_months
    m_const_payoff = [0.0] * total_months
    m_const_balance = [0.0] * total_months
    
    m_perm_fund = [0.0] * total_months
    m_perm_service = [0.0] * total_months
    m_perm_payoff = [0.0] * total_months
    m_mezz_payoff = [0.0] * total_months
    m_perm_balance = [0.0] * total_months
    m_mezz_fund = [0.0] * total_months
    
    m_unlevered_cf = [0.0] * total_months
    m_levered_cf = [0.0] * total_months
    
    m_gp_dist = [0.0] * total_months
    m_lp_dist = [0.0] * total_months
    
    dates_120 = []
    start_date = datetime.date(2025, 1, 1)
    cur_date = start_date
    
    # Debt tracking
    const_loan_balance = 0.0
    perm_loan_balance = 0.0
    equity_remaining = equity_total
    
    # Trackers for GP/LP Waterfall
    cum_lp_contrib = 0.0
    cum_lp_dist = 0.0
    
    const_rate = db.construction_debt.interest_rate
    perm_rate = db.permanent_debt.interest_rate
    amort_years = db.permanent_debt.amortization_years if db.permanent_debt.amortization_years else 30
    io_months = db.permanent_debt.io_period_months if db.permanent_debt.io_period_months else 0
    
    def pmt(rate, nper, pv):
        if rate == 0: return 0
        return (rate * pv) / (1 - (1 + rate)**(-nper))
    
    perm_pmt = pmt(perm_rate/12, amort_years*12, perm_loan_total)

    # Pre-calculate unit count for CapEx (assumes non-commercial types are residential)
    total_residential_units = sum(u.units for u in proforma.rent_roll.units if u.type_name.lower() != 'commercial')
    total_commercial_units = sum(u.units for u in proforma.rent_roll.units if u.type_name.lower() == 'commercial')
    total_units = total_residential_units + total_commercial_units

    # Extract waterfall structure from model settings
    _wf = (
        proforma.model_settings.waterfall_structure
        if proforma.model_settings is not None
        else WaterfallStructure.two_tier
    )

    # Extract waterfall splits from PromoteStructure
    active_hurdles = [h for h in db.promote_structure.hurdles if h.is_active]
    if _wf == WaterfallStructure.one_tier:
        # 1-tier: flat split, no return-of-capital gate
        tier1_gp = db.gp_equity_percent
        tier1_lp = db.lp_equity_percent
        tier2_gp = db.gp_equity_percent
        tier2_lp = db.lp_equity_percent
        tier3_gp = db.gp_equity_percent
        tier3_lp = db.lp_equity_percent
    elif _wf == WaterfallStructure.three_tier and len(active_hurdles) >= 2:
        active_hurdles.sort(key=lambda h: h.irr_threshold)
        tier1_gp = active_hurdles[0].gp_percent
        tier1_lp = active_hurdles[0].lp_percent
        mid = len(active_hurdles) // 2
        tier2_gp = active_hurdles[mid].gp_percent
        tier2_lp = active_hurdles[mid].lp_percent
        tier3_gp = active_hurdles[-1].gp_percent
        tier3_lp = active_hurdles[-1].lp_percent
    else:
        # two_tier (default) and custom — current behavior
        if active_hurdles:
            active_hurdles.sort(key=lambda h: h.irr_threshold)
            tier1_gp = active_hurdles[0].gp_percent
            tier1_lp = active_hurdles[0].lp_percent
            tier2_gp = active_hurdles[-1].gp_percent
            tier2_lp = active_hurdles[-1].lp_percent
        else:
            tier1_gp = db.gp_equity_percent
            tier1_lp = db.lp_equity_percent
            tier2_gp = db.gp_equity_percent
            tier2_lp = db.lp_equity_percent
        tier3_gp = tier2_gp
        tier3_lp = tier2_lp

    # Loop over 120 months
    for m_idx in range(total_months):
        m = m_idx + 1
        year_idx = m_idx // 12
        dates_120.append(cur_date)
        
        # --- A. Operations ---
        ramp = 0.0
        opex_ramp = 0.0
        if m >= stab_m_start:
            ramp = 1.0
            opex_ramp = 1.0
        elif lease_m_start <= m <= lease_m_end:
            total_lease_months = lease_m_end - lease_m_start + 1
            current_lease_month = m - lease_m_start + 1
            ramp = current_lease_month / total_lease_months
            opex_ramp = 1.0 # OpEx operates at 100% capacity from day 1 of lease up
            
        if opex_ramp > 0:
            _rgm = (
                proforma.model_settings.rent_growth_model
                if proforma.model_settings is not None
                else RentGrowthModel.blended
            )
            if _rgm == RentGrowthModel.per_unit:
                # Per-unit growth: each unit type grows at its own rent_growth_rate
                cur_res = 0.0
                cur_com = 0.0
                for unit in proforma.rent_roll.units:
                    unit_annual = unit.units * unit.rent_per_month * 12.0
                    unit_growth = (1 + unit.rent_growth_rate) ** year_idx
                    if 'commercial' in unit.type_name.lower():
                        cur_com += unit_annual * unit_growth * ramp
                    else:
                        cur_res += unit_annual * unit_growth * ramp
                cur_oth = egi_base["other_income"] * ((1 + db.rent_growth_rate) ** year_idx)
            else:
                # blended (default) — single growth rate for all units (current behavior)
                growth = (1 + db.rent_growth_rate) ** year_idx
                cur_res = egi_base["residential_pgi"] * growth * ramp
                cur_com = egi_base["commercial_pgi"] * growth * ramp
                cur_oth = egi_base["other_income"] * growth

            cur_pgi = cur_res + cur_com + cur_oth
            current_egi = cur_pgi * (1 - db.vacancy_rate)
        else:
            current_egi = 0.0
            
        current_opex = - (opex_base["total_opex"] * ((1 + db.opex_growth_rate) ** year_idx)) * opex_ramp
        
        m_egi[m_idx] = current_egi / 12.0
        m_opex[m_idx] = current_opex / 12.0
        m_noi[m_idx] = m_egi[m_idx] + m_opex[m_idx]
        
        # --- B. Dev Costs ---
        total_fin_costs = (db.budget.loan_origination_fees + 
                           db.budget.lender_legal + 
                           db.budget.interest_reserve + 
                           db.budget.guarantor_fee + 
                           db.budget.mezz_interest_reserve)
                           
        if m == acq_m:
            m_soft_costs[m_idx] += land_costs
            m_soft_costs[m_idx] += total_fin_costs * db.budget.financing_cost_upfront_ratio
            m_soft_costs[m_idx] += soft_costs * 0.05
            
        if m == acq_m + 1:
            m_soft_costs[m_idx] += soft_costs * 0.05
        
        if const_m_start <= m <= const_m_end:
            const_dur = const_m_end - const_m_start + 1
            _cd = (
                proforma.model_settings.construction_draws
                if proforma.model_settings is not None
                else ConstructionDraws.s_curve
            )

            if _cd == ConstructionDraws.straight_line:
                weight = 1.0 / const_dur if const_dur > 0 else 0.0
            else:
                # s_curve / custom — use payload's hard_cost_draws array (current behavior)
                if not db.budget.hard_cost_draws:
                    raise ValueError("Missing 'hard_cost_draws' array in BudgetInputs payload. Dynamic curve generation is strictly prohibited.")
                raw_weights = db.budget.hard_cost_draws
                total_raw = sum(raw_weights)
                c_idx = m - const_m_start
                if c_idx < len(raw_weights):
                    weight = raw_weights[c_idx] / total_raw if total_raw > 0 else 0.0
                else:
                    weight = 0.0
                
            m_soft_costs[m_idx] += (soft_costs * 0.90) * weight
            m_soft_costs[m_idx] += (total_fin_costs * (1.0 - db.budget.financing_cost_upfront_ratio)) * weight
            hc_draw = hard_costs * weight
            m_hard_costs[m_idx] += hc_draw
            
        m_dev_costs[m_idx] = m_soft_costs[m_idx] + m_hard_costs[m_idx]
            
        # --- C. Debt & Equity Draw Logic ---
        unlevered = m_noi[m_idx] - m_dev_costs[m_idx]
        
        # Stabilized Deductions (Below NOI)
        if m >= stab_m_start: # Apply AM Fee and CapEx Reserve during stabilized period
            am_fee_amount = m_noi[m_idx] * db.am_fee
            capex_amount = total_units * db.capex_reserve_per_unit_per_month
            unlevered -= (am_fee_amount + capex_amount)
            
        if m < perm_funding_month:
            # Construction period
            hard_need = m_hard_costs[m_idx]
            
            # The interest reserve carve-out derived from budget inputs
            int_reserve = db.budget.interest_reserve
            loan_avail = const_loan_total - const_loan_balance - int_reserve
            
            # The hard cost loan draw ratio computed per deal
            total_construction_costs = hard_costs + soft_costs
            draw_ratio = hard_costs / total_construction_costs if total_construction_costs > 0 else 0.0
            
            if m == const_m_end:
                # In the final construction month, drain the remaining available loan capacity dedicated to hard costs
                loan_draw = max(0.0, loan_avail)
            else:
                target_draw = hard_need * draw_ratio
                loan_draw = min(target_draw, max(0.0, loan_avail))
            
            # The draw hits the loan balance exactly once.
            const_loan_balance += loan_draw
            m_const_draws[m_idx] = loan_draw
            
            # Interest is calculated on the ENDING balance
            interest_due = const_loan_balance * (const_rate / 12.0)
            m_const_interest[m_idx] = -interest_due
            
            # In Excel, interest is paid directly from cash flow (out of pocket / equity)
            # NOT capitalized to the loan balance.
            
            # Total unmet uses that Equity must fund
            unmet_hard = hard_need - loan_draw
            soft_need = m_soft_costs[m_idx] # Handled entirely by Equity
            funding_need = unmet_hard + soft_need + interest_due - m_noi[m_idx]
            
            if db.mezz_toggle:
                if not db.budget.mezz_draws:
                    raise ValueError("Mezzanine draw schedule is missing from the payload.")
                mezz_amt = db.budget.mezz_draws[m_idx] if m_idx < len(db.budget.mezz_draws) else 0.0
                m_mezz_fund[m_idx] = mezz_amt
                funding_need -= mezz_amt
            
            if funding_need > 0:
                equity_drawn = min(funding_need, equity_remaining)
                equity_remaining -= equity_drawn
                
                # Any unmet forces out of pocket
                if funding_need > equity_drawn:
                    equity_drawn += (funding_need - equity_drawn)
                    
        elif m == perm_funding_month:
            # Refi (M25)
            # Payoff const
            m_const_payoff[m_idx] = -const_loan_balance
            const_loan_balance = 0.0
            
            m_perm_fund[m_idx] = perm_loan_total
            perm_loan_balance = perm_loan_total
            
            # Service perm in same month
            # Excel deducts a 1.00% origination fee and the first month's Interest-Only Pmt
            # in the same month as funding, before regular PB&I starts in M26.
            perm_orig_fee = perm_loan_total * perm_loan_fee_percent
            interest_due = perm_loan_balance * (perm_rate / 12.0)
            m_perm_service[m_idx] = -interest_due
            
            if db.mezz_toggle and mezz_loan_total > 0:
                m_mezz_payoff[m_idx] = -mezz_loan_total
            
        else:
            # Perm service
            interest_due = perm_loan_balance * (perm_rate / 12.0)
            
            # Check Interest-Only Period
            months_into_perm = m - perm_funding_month
            if months_into_perm < io_months:
                principal_due = 0.0
                m_perm_service[m_idx] = -interest_due
            else:
                principal_due = perm_pmt - interest_due
                m_perm_service[m_idx] = -perm_pmt
                perm_loan_balance -= principal_due
            
        # --- D. Sale ---
        if m == sale_month:
            _ev = (
                proforma.model_settings.exit_valuation
                if proforma.model_settings is not None
                else ExitValuation.cap_rate
            )
            current_yr_noi = egi_base["egi"] * ((1 + db.rent_growth_rate) ** year_idx) - (opex_base["total_opex"] * ((1 + db.opex_growth_rate) ** year_idx))

            if _ev == ExitValuation.price_per_unit and total_units > 0:
                exit_price_per_unit = getattr(proforma.model_settings, 'exit_price_per_unit', 0) or 0
                gross_proceeds = exit_price_per_unit * total_units
                commission = gross_proceeds * (db.sales_commission_base or 0.05)
                closing = gross_proceeds * (db.closing_costs or 0.025)
                sale_res = {"gross_proceeds": gross_proceeds, "net_proceeds": gross_proceeds - commission - closing}
            elif _ev == ExitValuation.price_per_sf:
                total_sf = sum(u.sf_per_unit * u.units for u in proforma.rent_roll.units)
                exit_price_per_sf = getattr(proforma.model_settings, 'exit_price_per_sf', 0) or 0
                gross_proceeds = exit_price_per_sf * total_sf
                commission = gross_proceeds * (db.sales_commission_base or 0.05)
                closing = gross_proceeds * (db.closing_costs or 0.025)
                sale_res = {"gross_proceeds": gross_proceeds, "net_proceeds": gross_proceeds - commission - closing}
            else:
                # cap_rate (default) — current behavior
                sale_res = calculate_sale_proceeds(current_yr_noi, exit_cap_rate, commission_rate=db.sales_commission_base, closing_costs_rate=db.closing_costs)

            exit_value = sale_res["gross_proceeds"]
            exit_net = sale_res["net_proceeds"]
            
            unlevered += exit_net
            m_perm_payoff[m_idx] = -perm_loan_balance
            
        
        m_const_balance[m_idx] = const_loan_balance
        m_perm_balance[m_idx] = perm_loan_balance

        m_unlevered_cf[m_idx] = unlevered
        
        # Levered CF
        levered = unlevered + m_const_draws[m_idx] + m_perm_fund[m_idx] + m_mezz_fund[m_idx] \
                  + m_const_interest[m_idx] + m_perm_service[m_idx] \
                  + m_const_payoff[m_idx] + m_perm_payoff[m_idx] + m_mezz_payoff[m_idx]
                      
        m_levered_cf[m_idx] = levered
        
        # --- E. GP / LP Waterfall ---
        if levered < 0:
            gp_slice = levered * db.gp_equity_percent
            lp_slice = levered * db.lp_equity_percent
            m_gp_dist[m_idx] = gp_slice
            m_lp_dist[m_idx] = lp_slice
            cum_lp_contrib += abs(lp_slice)
        elif _wf == WaterfallStructure.one_tier:
            # 1-tier: flat split on all positive cash flows, no return-of-capital gate
            gp_slice = levered * tier1_gp
            lp_slice = levered * tier1_lp
            m_gp_dist[m_idx] = gp_slice
            m_lp_dist[m_idx] = lp_slice
            cum_lp_dist += lp_slice
        elif _wf == WaterfallStructure.three_tier:
            # 3-tier: tier1 until LP return-of-capital, tier2 until LP 2x, tier3 after
            lp_2x = cum_lp_contrib * 2.0
            if cum_lp_dist < cum_lp_contrib:
                # Tier 1 — before LP return-of-capital
                lp_needs = cum_lp_contrib - cum_lp_dist
                total_to_make_whole = lp_needs / tier1_lp if tier1_lp > 0 else levered
                if levered <= total_to_make_whole:
                    m_gp_dist[m_idx] = levered * tier1_gp
                    m_lp_dist[m_idx] = levered * tier1_lp
                    cum_lp_dist += levered * tier1_lp
                else:
                    gp_t1 = total_to_make_whole * tier1_gp
                    lp_t1 = total_to_make_whole * tier1_lp
                    cum_lp_dist += lp_t1
                    remainder = levered - total_to_make_whole
                    m_gp_dist[m_idx] = gp_t1 + remainder * tier2_gp
                    m_lp_dist[m_idx] = lp_t1 + remainder * tier2_lp
                    cum_lp_dist += remainder * tier2_lp
            elif cum_lp_dist < lp_2x:
                # Tier 2 — after return-of-capital, before 2x
                lp_needs_2x = lp_2x - cum_lp_dist
                total_to_2x = lp_needs_2x / tier2_lp if tier2_lp > 0 else levered
                if levered <= total_to_2x:
                    m_gp_dist[m_idx] = levered * tier2_gp
                    m_lp_dist[m_idx] = levered * tier2_lp
                    cum_lp_dist += levered * tier2_lp
                else:
                    gp_t2 = total_to_2x * tier2_gp
                    lp_t2 = total_to_2x * tier2_lp
                    cum_lp_dist += lp_t2
                    remainder = levered - total_to_2x
                    m_gp_dist[m_idx] = gp_t2 + remainder * tier3_gp
                    m_lp_dist[m_idx] = lp_t2 + remainder * tier3_lp
                    cum_lp_dist += remainder * tier3_lp
            else:
                # Tier 3 — after 2x
                m_gp_dist[m_idx] = levered * tier3_gp
                m_lp_dist[m_idx] = levered * tier3_lp
                cum_lp_dist += levered * tier3_lp
        else:
            # two_tier / custom — current behavior
            if cum_lp_dist < cum_lp_contrib:
                # Tier 1 (Before LP return-of-capital met)
                lp_needs = cum_lp_contrib - cum_lp_dist
                total_to_make_whole = lp_needs / tier1_lp if tier1_lp > 0 else levered

                if levered <= total_to_make_whole:
                    gp_slice = levered * tier1_gp
                    lp_slice = levered * tier1_lp
                    m_gp_dist[m_idx] = gp_slice
                    m_lp_dist[m_idx] = lp_slice
                    cum_lp_dist += lp_slice
                else:
                    gp_slice_t1 = total_to_make_whole * tier1_gp
                    lp_slice_t1 = total_to_make_whole * tier1_lp
                    cum_lp_dist += lp_slice_t1

                    remainder = levered - total_to_make_whole
                    gp_slice_t2 = remainder * tier2_gp
                    lp_slice_t2 = remainder * tier2_lp
                    cum_lp_dist += lp_slice_t2

                    m_gp_dist[m_idx] = gp_slice_t1 + gp_slice_t2
                    m_lp_dist[m_idx] = lp_slice_t1 + lp_slice_t2
            else:
                # Tier 2 (After LP return-of-capital met)
                gp_slice = levered * tier2_gp
                lp_slice = levered * tier2_lp
                m_gp_dist[m_idx] = gp_slice
                m_lp_dist[m_idx] = lp_slice
                cum_lp_dist += lp_slice
            
        cur_date = get_next_month(cur_date)
        
    # --- 5. Roll up into 10 Annual arrays ---
    years = (total_months // 12)
    a_egi = [0.0] * years
    a_opex = [0.0] * years
    a_noi = [0.0] * years
    a_unlev = [0.0] * years
    a_lev = [0.0] * years
    a_dev = [0.0] * years
    
    for y in range(years):
        start = y * 12
        end = start + 12
        a_egi[y] = sum(m_egi[start:end])
        a_opex[y] = sum(m_opex[start:end])
        a_noi[y] = sum(m_noi[start:end])
        a_unlev[y] = sum(m_unlevered_cf[start:end])
        a_lev[y] = sum(m_levered_cf[start:end])
        a_dev[y] = sum(m_dev_costs[start:end])
        
    # --- 6. XIRRs ---
    project_irr = calculate_xirr(dates_120, m_levered_cf)
    gp_irr = calculate_xirr(dates_120, m_gp_dist)
    lp_irr = calculate_xirr(dates_120, m_lp_dist)
    
    project_em = calculate_equity_multiple(m_levered_cf)
    gp_em = calculate_equity_multiple(m_gp_dist)
    lp_em = calculate_equity_multiple(m_lp_dist)

    # --- 6b. Multi-tier waterfall override ---
    waterfall_breakdown = None
    _wf_mode = (
        proforma.model_settings.waterfall_mode
        if proforma.model_settings is not None
        else "simple"
    )
    if _wf_mode == "multi_tier":
        from app.services.waterfall import WaterfallConfig, WaterfallTier, calculate_waterfall
        from app.models.proforma import DEFAULT_WATERFALL_TIERS

        ms = proforma.model_settings
        tiers_raw = ms.waterfall_tiers or DEFAULT_WATERFALL_TIERS
        tiers = [WaterfallTier(irr_hurdle=t.irr_hurdle, gp_promote_pct=t.gp_promote_pct) for t in tiers_raw]

        gp_eq = ms.gp_equity_share if ms.gp_equity_share is not None else db.gp_equity_percent
        lp_eq = ms.lp_equity_share if ms.lp_equity_share is not None else db.lp_equity_percent

        wf_config = WaterfallConfig(
            tiers=tiers, gp_equity_share=gp_eq, lp_equity_share=lp_eq,
            gp_catchup=ms.gp_catchup, residual_gp_promote_pct=ms.residual_gp_promote_pct,
        )
        wf_result = calculate_waterfall(dates_120, m_levered_cf, wf_config)
        waterfall_breakdown = wf_result.model_dump()

        gp_irr = wf_result.gp_irr
        lp_irr = wf_result.lp_irr
        gp_em = wf_result.gp_equity_multiple
        lp_em = wf_result.lp_equity_multiple

    return {
        "base_pgi": egi_base["total_pgi"],
        "base_egi": egi_base["egi"],
        "base_noi": egi_base["egi"] - opex_base["total_opex"],
        "exit_value": exit_value if 'exit_value' in locals() else 0.0,
        "net_sale_proceeds": exit_net if 'exit_net' in locals() else 0.0,
        "egi": a_egi,
        "opex": a_opex,
        "noi": a_noi,
        "unlevered_cf": a_unlev,
        "levered_cf": a_lev,
        "project_irr": project_irr,
        "gp_irr": gp_irr,
        "lp_irr": lp_irr,
        "project_em": project_em,
        "gp_em": gp_em,
        "lp_em": lp_em,
        "m_egi": m_egi,
        "m_opex": m_opex,
        "m_noi": m_noi,
        "m_dev_costs": m_dev_costs,
        "m_soft_costs": m_soft_costs,
        "m_hard_costs": m_hard_costs,
        "m_const_draws": m_const_draws,
        "m_const_interest": m_const_interest,
        "m_const_payoff": m_const_payoff,
        "m_const_balance": m_const_balance,
        "m_perm_fund": m_perm_fund,
        "m_perm_service": m_perm_service,
        "m_perm_balance": m_perm_balance,
        "m_mezz_fund": m_mezz_fund,
        "m_mezz_payoff": m_mezz_payoff,
        "m_unlevered_cf": m_unlevered_cf,
        "m_levered_cf": m_levered_cf,
        "m_gp_dist": m_gp_dist,
        "m_lp_dist": m_lp_dist,
        "const_loan_total": const_loan_total,
        "perm_loan_total": perm_loan_total,
        "total_development_budget": total_uses,
        "waterfall_breakdown": waterfall_breakdown,
    }
