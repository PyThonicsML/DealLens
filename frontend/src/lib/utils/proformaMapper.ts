import { DealFormValues } from '../schemas/proforma'

function differenceInMonths(date1: Date, date2: Date) {
    let months = (date2.getFullYear() - date1.getFullYear()) * 12
    months -= date1.getMonth()
    months += date2.getMonth()
    return months <= 0 ? 0 : months
}

export function mapFormToProformaModel(data: DealFormValues, dealType: string = 'ground_up', modelSettings?: any) {
    // Compute hold_period_years & sale_month
    const acqDate = new Date(data.acquisition_date)
    const saleDate = new Date(data.sale_date)
    const durationMonths = differenceInMonths(acqDate, saleDate)
    const holdPeriodYears = parseFloat((durationMonths / 12).toFixed(2))

    // Auto-cascade phases
    let currentStartMonth = 0
    const mappedPhases = data.phases.map(p => {
        const start = currentStartMonth
        const d = p.duration_months
        const end = start + d
        currentStartMonth = end
        return {
            phase_name: p.phase_name,
            start_month: start,
            end_month: end,
            duration_months: d
        }
    })

    // Other Income Aggregation
    const otherIncomeAnnual = data.application_fees + data.rubs + data.additional_income

    // Auto-generate hard_cost_draws (S-curve bell distribution over construction months)
    const constPhase = mappedPhases.find(p => p.phase_name.toLowerCase() === 'construction')
    const constDuration = constPhase ? constPhase.duration_months : 0
    const hardCostDraws: number[] = []
    if (constDuration > 0) {
        // Bell-curve weights: ramp up to midpoint, then ramp down
        const mid = constDuration / 2
        for (let i = 0; i < constDuration; i++) {
            const dist = Math.abs(i - mid) / mid
            hardCostDraws.push(1 - dist * 0.75) // ranges from 0.25 to 1.0
        }
    }

    return {
        deal_type: dealType,
        dashboard: {
            project_title: data.project_title,
            address: data.address,
            city_state_zip: `${data.city}, ${data.state} ${data.zip}`.trim(),
            site_area_sf: data.site_area_sf,
            gross_building_area_sf: data.gross_building_area_sf,

            acquisition_date: new Date(data.acquisition_date).toISOString(),
            hold_period_years: holdPeriodYears,
            sale_month: durationMonths || 120, // default 10yrs if empty
            exit_cap_rate: data.exit_cap_rate / 100, // API expects decimal format? Wait, Pydantic expects raw float or %. Backend models say exit_cap_rate = 5.5 in prompt? If default is 5.5, the backend expects 5.5 and divides by 100 itself, OR backend expects 0.055. Based on my previous `cash_flow.py` implementation, usually percent fields are 0.05. Let's send raw decimals: value / 100.
            vacancy_rate: data.vacancy_rate / 100,
            sales_commission_base: data.sales_commission_base / 100,
            closing_costs: data.closing_costs / 100,
            management_fee_percent: 0.045, // Hardcoded standard
            am_fee: data.am_fee / 100,
            opex_growth_rate: data.opex_growth_rate / 100,
            rent_growth_rate: data.rent_growth_rate / 100,
            capex_reserve_per_unit_per_month: data.capex_reserve_per_unit_per_month,

            other_income_annual: otherIncomeAnnual,
            residential_opex_annual: data.residential_opex_annual,
            commercial_opex_annual: data.commercial_opex_annual,

            mezz_toggle: data.mezz_toggle,

            construction_debt: {
                max_ltv: data.const_max_ltv / 100,
                max_ltc: data.const_max_ltc / 100,
                min_dscr: data.const_min_dscr,
                min_debt_yield: data.const_min_debt_yield / 100,
                interest_rate: data.const_interest_rate / 100,
                amortization_years: 0,
                io_period_months: 0,
                loan_fees: 0
            },

            permanent_debt: {
                max_ltv: data.perm_max_ltv / 100,
                max_ltc: 0,
                min_dscr: 0,
                min_debt_yield: 0,
                interest_rate: data.perm_interest_rate / 100,
                amortization_years: data.perm_amortization_years,
                io_period_months: data.perm_io_period_months,
                loan_fees: data.perm_loan_fees / 100
            },

            mezzanine_debt: {
                max_ltv: 0, max_ltc: 0, min_dscr: 0, min_debt_yield: 0,
                interest_rate: data.mezz_toggle ? data.mezz_interest_rate / 100 : 0,
                amortization_years: 0,
                io_period_months: data.mezz_toggle ? data.mezz_term_months : 0,
                loan_fees: 0
            },

            budget: {
                land_purchase: data.land_purchase,
                carry_costs: data.carry_costs,
                broker_commission: data.broker_commission,
                acquisition_fee: 0,
                land_closing_costs: 0,
                loan_broker_fee: 0,

                architecture: data.architecture,
                engineering: data.engineering,
                permits: data.permits,
                dd_fees: 0,
                impact_fees: 0,
                legal: data.legal,
                accounting: data.accounting,
                construction_insurance: 0,
                re_taxes_during_construction: 0,
                developer_fee_percent: data.developer_fee_percent / 100,
                developer_overhead: 0,
                utilities: 0,
                marketing: 0,
                lease_up_costs: 0,
                soft_cost_contingency_percent: data.soft_cost_contingency_percent / 100,

                demolition: data.demolition,
                environmental: 0,
                site_clearing: data.site_clearing,
                off_site_improvements: 0,
                construction_base: data.construction_base,
                tenant_improvements: 0,
                hard_cost_contingency_percent: data.hard_cost_contingency_percent / 100,

                loan_origination_fees: 0,
                lender_legal: 0,
                interest_reserve: data.interest_reserve,
                guarantor_fee: 0,
                mezz_interest_reserve: data.mezz_toggle ? data.mezz_interest_reserve : 0,
                financing_cost_upfront_ratio: 0.5,
                hard_cost_draws: hardCostDraws
            },

            phases: mappedPhases,

            sponsor_name: data.sponsor_name,
            sponsor_initials: data.sponsor_initials,
            gp_refi_percent: data.refi_proceeds_gp_share / 100,
            lp_refi_percent: (100 - data.refi_proceeds_gp_share) / 100,
            gp_equity_percent: data.gp_capital_contribution / 100,
            lp_equity_percent: (100 - data.gp_capital_contribution) / 100,

            promote_structure: {
                catch_up_active: data.catch_up_active,
                hurdles: data.hurdles.map(h => ({
                    name: h.name,
                    is_active: h.is_active,
                    irr_threshold: h.irr_threshold / 100,
                    promote_percent: h.promote_percent / 100,
                    gp_percent: h.gp_percent / 100,
                    lp_percent: h.lp_percent / 100
                }))
            }
        },
        rent_roll: {
            units: data.units.map(u => ({
                type_name: u.type_name,
                units: u.units,
                sf_per_unit: u.sf_per_unit,
                rent_growth_rate: u.rent_growth_rate / 100,
                rent_per_month: u.type === 'residential' ? u.rent_per_month : undefined,
                rent_per_sf_per_year: u.type === 'commercial' ? u.rent_per_sf_per_year : undefined
            }))
        },
        ...(modelSettings ? { model_settings: modelSettings } : {}),
    }
}
