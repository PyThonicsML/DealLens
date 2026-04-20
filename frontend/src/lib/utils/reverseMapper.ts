/**
 * Reverse mappers: API payload → form defaultValues
 * Used by the Edit Deal page to pre-populate forms with saved deal data.
 */

// ── Ground-Up / Value-Add ────────────────────────────────────

export function mapProformaToGroundUpForm(proforma: any) {
    const d = proforma.dashboard || {}
    const b = d.budget || {}
    const cd = d.construction_debt || {}
    const pd = d.permanent_debt || {}
    const md = d.mezzanine_debt || {}
    const ps = d.promote_structure || {}
    const rr = proforma.rent_roll?.units || []

    // Parse city/state/zip from "City, State ZIP"
    let city = '', state = '', zip = ''
    const csz = d.city_state_zip || ''
    const commaIdx = csz.indexOf(',')
    if (commaIdx > -1) {
        city = csz.substring(0, commaIdx).trim()
        const rest = csz.substring(commaIdx + 1).trim()
        const parts = rest.split(/\s+/)
        state = parts[0] || ''
        zip = parts[1] || ''
    }

    // Reconstruct sale_date from acquisition_date + hold_period
    const acqDate = d.acquisition_date ? new Date(d.acquisition_date).toISOString().split('T')[0] : new Date().toISOString().split('T')[0]
    const holdMonths = (d.hold_period_years || 10) * 12
    const acqDateObj = new Date(acqDate)
    acqDateObj.setMonth(acqDateObj.getMonth() + holdMonths)
    const saleDate = acqDateObj.toISOString().split('T')[0]

    const hasMezz = d.mezz_toggle ?? (md.interest_rate > 0)

    return {
        project_title: d.project_title || '',
        address: d.address || '',
        city,
        state,
        zip,
        site_area_sf: d.site_area_sf || 0,
        gross_building_area_sf: d.gross_building_area_sf || 0,
        sponsor_name: d.sponsor_name || '',
        sponsor_initials: d.sponsor_initials || '',

        acquisition_date: acqDate,
        sale_date: saleDate,

        exit_cap_rate: pct(d.exit_cap_rate),
        vacancy_rate: pct(d.vacancy_rate),
        sales_commission_base: pct(d.sales_commission_base),
        closing_costs: pct(d.closing_costs),
        am_fee: pct(d.am_fee),
        opex_growth_rate: pct(d.opex_growth_rate),
        rent_growth_rate: pct(d.rent_growth_rate),
        residential_opex_annual: d.residential_opex_annual || 0,
        res_opex_taxes: 0,
        res_opex_insurance: 0,
        res_opex_utilities: 0,
        res_opex_payroll: 0,
        res_opex_repairs: d.residential_opex_annual || 0, // fallback: lump sum into Repairs
        commercial_opex_annual: d.commercial_opex_annual || 0,
        capex_reserve_per_unit_per_month: d.capex_reserve_per_unit_per_month || 0,

        phases: (d.phases || []).map((p: any) => ({
            phase_name: p.phase_name,
            duration_months: p.duration_months,
        })),

        units: rr.map((u: any) => ({
            type_name: u.type_name || '',
            type: u.rent_per_sf_per_year ? 'commercial' : 'residential',
            units: u.units || 1,
            sf_per_unit: u.sf_per_unit || 0,
            rent_per_month: u.rent_per_month || 0,
            rent_per_sf_per_year: u.rent_per_sf_per_year || 0,
            rent_growth_rate: pct(u.rent_growth_rate),
        })),

        // Other income — stored as lump sum, put into additional_income
        application_fees: 0,
        rubs: 0,
        additional_income: d.other_income_annual || 0,

        // Budget
        land_purchase: b.land_purchase || 0,
        carry_costs: b.carry_costs || 0,
        broker_commission: b.broker_commission || 0,
        architecture: b.architecture || 0,
        engineering: b.engineering || 0,
        permits: b.permits || 0,
        legal: b.legal || 0,
        accounting: b.accounting || 0,
        developer_fee_percent: pct(b.developer_fee_percent),
        soft_cost_contingency_percent: pct(b.soft_cost_contingency_percent),
        demolition: b.demolition || 0,
        site_clearing: b.site_clearing || 0,
        construction_base: b.construction_base || 0,
        hard_cost_contingency_percent: pct(b.hard_cost_contingency_percent),
        interest_reserve: b.interest_reserve || 0,
        mezz_interest_reserve: b.mezz_interest_reserve || 0,

        // Construction debt
        const_max_ltv: pct(cd.max_ltv),
        const_max_ltc: pct(cd.max_ltc),
        const_min_dscr: cd.min_dscr || 1.25,
        const_min_debt_yield: pct(cd.min_debt_yield),
        const_interest_rate: pct(cd.interest_rate),

        // Permanent debt
        perm_interest_rate: pct(pd.interest_rate),
        perm_max_ltv: pct(pd.max_ltv),
        perm_amortization_years: pd.amortization_years || 30,
        perm_io_period_months: pd.io_period_months || 0,
        perm_loan_fees: pct(pd.loan_fees),

        // Mezzanine
        mezz_toggle: hasMezz,
        mezz_interest_rate: hasMezz ? pct(md.interest_rate) : 12,
        mezz_term_months: hasMezz ? (md.io_period_months || 36) : 36,

        // Equity & promote
        gp_capital_contribution: pct(d.gp_equity_percent),
        refi_proceeds_gp_share: pct(d.gp_refi_percent),
        gp_ownership: pct(d.gp_equity_percent),
        lp_ownership: pct(d.lp_equity_percent),

        hurdles: (ps.hurdles || []).map((h: any) => ({
            name: h.name || '',
            is_active: h.is_active ?? false,
            irr_threshold: pct(h.irr_threshold),
            promote_percent: pct(h.promote_percent),
            gp_percent: pct(h.gp_percent),
            lp_percent: pct(h.lp_percent),
        })),
        catch_up_active: ps.catch_up_active ?? false,
    }
}

// ── Refinance ────────────────────────────────────────────────

export function mapRefinancePayloadToForm(proforma: any) {
    const r = proforma.refinance || {}
    const pi = r.property_info || {}
    const oi = r.other_income || {}
    const ex = r.expenses || {}
    const la = r.loan_assumptions || {}

    return {
        property_name: pi.property_name || '',
        address: pi.address || '',
        city: pi.city || '',
        state: pi.state || '',
        zip_code: pi.zip_code || '',

        residential_units: (r.residential_units || []).map((u: any) => ({
            unit_label: u.unit_label || '',
            beds: u.beds || 1,
            baths: u.baths || 1,
            sf: u.sf || 0,
            monthly_rent: u.monthly_rent || 0,
            utility_reimbursement: u.utility_reimbursement || 0,
            parking_income: u.parking_income || 0,
            bike_storage: u.bike_storage || 0,
        })),

        commercial_tenants: (r.commercial_tenants || []).map((t: any) => ({
            tenant_name: t.tenant_name || '',
            sf: t.sf || 0,
            monthly_rent: t.monthly_rent || 0,
            cam_reimbursement: t.cam_reimbursement || 0,
            nnn_charges: t.nnn_charges || 0,
        })),

        residential_vacancy_rate: pct(r.residential_vacancy_rate),
        commercial_vacancy_rate: pct(r.commercial_vacancy_rate),
        other_income_vacancy_rate: pct(r.other_income_vacancy_rate),

        oi_internet: oi.internet || 0,
        oi_rubs: oi.rubs || 0,
        oi_storage: oi.storage || 0,
        oi_late_fees: oi.late_fees || 0,
        oi_pet_fees: oi.pet_fees || 0,
        oi_cleaning_deposits: oi.cleaning_deposits || 0,
        oi_other: oi.other || 0,

        exp_real_estate_taxes: ex.real_estate_taxes || 0,
        exp_insurance: ex.insurance || 0,
        exp_utilities: ex.utilities || 0,
        exp_repairs_maintenance: ex.repairs_maintenance || 0,
        exp_replacement_reserves: ex.replacement_reserves || 0,
        exp_management_fee_percent: pct(ex.management_fee_percent),

        loan_interest_rate: pct(la.interest_rate),
        loan_amortization_years: la.amortization_years || 30,
        loan_term_years: la.term_years || 5,
        loan_cap_rate: pct(la.cap_rate),
        loan_ltv: pct(la.ltv),
        loan_dscr: la.dscr || 1.25,
        loan_debt_yield: pct(la.debt_yield),
        // Preserve whatever the saved deal used (including 0% from pre-field
        // deals — don't overwrite with the form default of 1% or we'd silently
        // add cost to every old deal on edit).
        loan_origination_fee_percent: pct(la.origination_fee_percent),
        loan_interest_only: la.interest_only ?? false,
        loan_io_period_months: la.io_period_months || 0,
    }
}

// ── Acquisition/Disposition ──────────────────────────────────

export function mapAcquisitionPayloadToForm(proforma: any) {
    const base = mapRefinancePayloadToForm(proforma)
    const r = proforma.refinance || {}
    const disp = r.disposition || {}

    return {
        ...base,
        disposition_mode: r.mode === 'disposition',
        disp_unreturned_capital: disp.unreturned_capital || 0,
        disp_current_loan_balance: disp.current_loan_balance || 0,
        disp_broker_fee: pct(disp.broker_fee_percent),
        disp_lender_fee: pct(disp.lender_fee_percent),
        disp_closing_fees: disp.loan_closing_fees || 0,
        disp_title_fees: disp.title_fees || 0,
    }
}

// ── Helper ───────────────────────────────────────────────────

/** Convert decimal (0.05) to percent (5). Handles already-percent values gracefully. */
function pct(val: number | undefined): number {
    if (val === undefined || val === null) return 0
    // If value is already > 1 (like 5.5 for cap rate), it's already in percent form
    // But our forward mapper always divides by 100, so stored values are always decimals
    return val * 100
}
