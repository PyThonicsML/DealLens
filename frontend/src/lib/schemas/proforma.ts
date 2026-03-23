import { z } from 'zod'

export const unitTypeSchema = z.object({
    type_name: z.string().min(1, 'Required'),
    type: z.enum(['residential', 'commercial']),
    units: z.coerce.number().min(1, 'Required'),
    sf_per_unit: z.coerce.number().min(1, 'Required'),
    rent_per_month: z.coerce.number().optional().default(0),
    rent_per_sf_per_year: z.coerce.number().optional().default(0),
    rent_growth_rate: z.coerce.number().default(3),
})

export const phaseTimelineSchema = z.object({
    phase_name: z.string().min(1, 'Required'),
    duration_months: z.coerce.number().min(0, 'Required'),
})

export const promoteHurdleSchema = z.object({
    name: z.string(),
    is_active: z.boolean(),
    irr_threshold: z.coerce.number(),
    promote_percent: z.coerce.number(),
    gp_percent: z.coerce.number(),
    lp_percent: z.coerce.number(),
})

export const dealFormSchema = z.object({
    // Project Info
    project_title: z.string().min(1, 'Project title is required'),
    address: z.string().optional().default(''),
    city: z.string().optional().default(''),
    state: z.string().optional().default(''),
    zip: z.string().optional().default(''),
    site_area_sf: z.coerce.number().default(0),
    gross_building_area_sf: z.coerce.number().default(0),
    sponsor_name: z.string().optional().default(''),
    sponsor_initials: z.string().max(3, 'Max 3 chars').optional().default(''),

    // Financial Assumptions
    acquisition_date: z.string().min(1, 'Acquisition date is required'),
    sale_date: z.string().min(1, 'Expected sale date is required'),
    exit_cap_rate: z.coerce.number().min(0.1, 'Required').default(5.5),
    vacancy_rate: z.coerce.number().default(5),
    sales_commission_base: z.coerce.number().default(5),
    closing_costs: z.coerce.number().default(2.5),
    am_fee: z.coerce.number().default(1),
    opex_growth_rate: z.coerce.number().default(3),
    rent_growth_rate: z.coerce.number().default(3),
    residential_opex_annual: z.coerce.number().default(0),
    res_opex_taxes: z.coerce.number().default(0),
    res_opex_insurance: z.coerce.number().default(0),
    res_opex_utilities: z.coerce.number().default(0),
    res_opex_payroll: z.coerce.number().default(0),
    res_opex_repairs: z.coerce.number().default(0),
    commercial_opex_annual: z.coerce.number().default(0),
    capex_reserve_per_unit_per_month: z.coerce.number().default(0),

    // Project Schedule
    phases: z.array(phaseTimelineSchema).min(1),

    // Rent Roll
    units: z.array(unitTypeSchema).min(1, 'At least one unit type is required'),

    // Other Income
    application_fees: z.coerce.number().default(0),
    rubs: z.coerce.number().default(0),
    additional_income: z.coerce.number().default(0),

    // Development Budget
    // Land
    land_purchase: z.coerce.number().default(0),
    carry_costs: z.coerce.number().default(0),
    broker_commission: z.coerce.number().default(0),
    // Soft
    architecture: z.coerce.number().default(0),
    engineering: z.coerce.number().default(0),
    permits: z.coerce.number().default(0),
    legal: z.coerce.number().default(0),
    accounting: z.coerce.number().default(0),
    developer_fee_percent: z.coerce.number().default(5),
    soft_cost_contingency_percent: z.coerce.number().default(10),
    // Hard
    demolition: z.coerce.number().default(0),
    site_clearing: z.coerce.number().default(0),
    construction_base: z.coerce.number().default(0),
    hard_cost_contingency_percent: z.coerce.number().default(5),
    // Finance
    interest_reserve: z.coerce.number().default(0),
    mezz_interest_reserve: z.coerce.number().default(0),

    // Construction Debt
    const_max_ltv: z.coerce.number().default(65),
    const_max_ltc: z.coerce.number().default(80),
    const_min_dscr: z.coerce.number().default(1.25),
    const_min_debt_yield: z.coerce.number().default(8.5),
    const_interest_rate: z.coerce.number().default(8),

    // Perm Debt
    perm_interest_rate: z.coerce.number().default(6),
    perm_amortization_years: z.coerce.number().default(30),
    perm_io_period_months: z.coerce.number().default(12),
    perm_loan_fees: z.coerce.number().default(1),
    perm_max_ltv: z.coerce.number().default(75),

    // Mezz Debt
    mezz_toggle: z.boolean().default(false),
    mezz_interest_rate: z.coerce.number().default(12),
    mezz_term_months: z.coerce.number().default(36),

    // Equity & Promote
    gp_ownership: z.coerce.number().default(35),
    lp_ownership: z.coerce.number().default(65),
    gp_capital_contribution: z.coerce.number().default(10),
    refi_proceeds_gp_share: z.coerce.number().default(10),

    hurdles: z.array(promoteHurdleSchema),
    catch_up_active: z.boolean().default(false),

    // --- Refinance / Acquisition Fields ---

    // Acquisition/Disposition toggle (false = acquisition, true = disposition)
    acq_disp_toggle: z.boolean().default(false),

    // Operating Expenses (annual $)
    refi_re_taxes_annual: z.coerce.number().default(0),
    refi_insurance_annual: z.coerce.number().default(0),
    refi_utilities_annual: z.coerce.number().default(0),
    refi_repairs_annual: z.coerce.number().default(0),
    refi_reserves_annual: z.coerce.number().default(0),

    // Other Income (annual $)
    refi_utility_reimbursement_annual: z.coerce.number().default(0),
    refi_cam_reimbursement_annual: z.coerce.number().default(0),
    refi_parking_annual: z.coerce.number().default(0),
    refi_bike_storage_annual: z.coerce.number().default(0),
    refi_storage_annual: z.coerce.number().default(0),
    refi_late_fees_annual: z.coerce.number().default(0),
    refi_pet_fees_annual: z.coerce.number().default(0),
    refi_nnn_reimbursements_annual: z.coerce.number().default(0),
    refi_other_income_annual: z.coerce.number().default(0),

    // Loan Assumptions
    refi_interest_rate: z.coerce.number().default(5.5),
    refi_amortization_years: z.coerce.number().default(30),
    refi_loan_term_years: z.coerce.number().default(5),
    refi_cap_rate: z.coerce.number().default(5.5),
    refi_io_toggle: z.boolean().default(false),
    refi_io_period_months: z.coerce.number().default(12),
    refi_max_ltv: z.coerce.number().default(75),
    refi_min_dscr: z.coerce.number().default(1.25),
    refi_max_debt_yield: z.coerce.number().default(8),

    // Disposition Inputs
    disp_unreturned_capital: z.coerce.number().default(0),
    disp_current_loan_balance: z.coerce.number().default(0),
    disp_broker_fee_pct: z.coerce.number().default(5),
    disp_lender_fee_pct: z.coerce.number().default(1),
    disp_closing_title_fees: z.coerce.number().default(0),
})

export type DealFormValues = z.infer<typeof dealFormSchema>

export const defaultFormValues: Partial<DealFormValues> = {
    project_title: '',
    address: '',
    city: '',
    state: '',
    zip: '',
    site_area_sf: 0,
    gross_building_area_sf: 0,
    sponsor_name: '',
    sponsor_initials: '',

    acquisition_date: new Date().toISOString().split('T')[0],
    sale_date: new Date(new Date().setFullYear(new Date().getFullYear() + 10)).toISOString().split('T')[0],

    exit_cap_rate: 5.5,
    vacancy_rate: 5,
    sales_commission_base: 5,
    closing_costs: 2.5,
    am_fee: 1,
    opex_growth_rate: 3,
    rent_growth_rate: 3,
    residential_opex_annual: 0,
    res_opex_taxes: 0,
    res_opex_insurance: 0,
    res_opex_utilities: 0,
    res_opex_payroll: 0,
    res_opex_repairs: 0,
    commercial_opex_annual: 0,
    capex_reserve_per_unit_per_month: 0,

    phases: [
        { phase_name: 'Acquisition', duration_months: 1 },
        { phase_name: 'Design', duration_months: 6 },
        { phase_name: 'Construction', duration_months: 18 },
        { phase_name: 'Lease-Up', duration_months: 12 },
        { phase_name: 'Stabilization', duration_months: 83 },
    ],

    units: [
        { type_name: '1 Bedroom', type: 'residential', units: 10, sf_per_unit: 800, rent_per_month: 2000, rent_per_sf_per_year: 0, rent_growth_rate: 3 },
    ],

    application_fees: 0,
    rubs: 0,
    additional_income: 0,

    land_purchase: 0,
    carry_costs: 0,
    broker_commission: 0,

    architecture: 0,
    engineering: 0,
    permits: 0,
    legal: 0,
    accounting: 0,
    developer_fee_percent: 5,
    soft_cost_contingency_percent: 10,

    demolition: 0,
    site_clearing: 0,
    construction_base: 0,
    hard_cost_contingency_percent: 5,

    interest_reserve: 0,
    mezz_interest_reserve: 0,

    const_max_ltv: 65,
    const_max_ltc: 80,
    const_min_dscr: 1.25,
    const_min_debt_yield: 8.5,
    const_interest_rate: 8,

    perm_interest_rate: 6,
    perm_amortization_years: 30,
    perm_io_period_months: 12,
    perm_loan_fees: 1,
    perm_max_ltv: 75,

    mezz_toggle: false,
    mezz_interest_rate: 12,
    mezz_term_months: 36,

    gp_ownership: 35,
    lp_ownership: 65,
    gp_capital_contribution: 10,
    refi_proceeds_gp_share: 10,

    hurdles: [
        { name: 'H1: Pref Return', is_active: true, irr_threshold: 10, promote_percent: 0, gp_percent: 10, lp_percent: 90 },
        { name: 'H2: 15% IRR', is_active: false, irr_threshold: 15, promote_percent: 20, gp_percent: 30, lp_percent: 70 },
        { name: 'H3: 20% IRR', is_active: false, irr_threshold: 20, promote_percent: 30, gp_percent: 40, lp_percent: 60 },
    ],
    catch_up_active: false,

    // Refinance defaults
    acq_disp_toggle: false,
    refi_re_taxes_annual: 0,
    refi_insurance_annual: 0,
    refi_utilities_annual: 0,
    refi_repairs_annual: 0,
    refi_reserves_annual: 0,
    refi_utility_reimbursement_annual: 0,
    refi_cam_reimbursement_annual: 0,
    refi_parking_annual: 0,
    refi_bike_storage_annual: 0,
    refi_storage_annual: 0,
    refi_late_fees_annual: 0,
    refi_pet_fees_annual: 0,
    refi_nnn_reimbursements_annual: 0,
    refi_other_income_annual: 0,
    refi_interest_rate: 5.5,
    refi_amortization_years: 30,
    refi_loan_term_years: 5,
    refi_cap_rate: 5.5,
    refi_io_toggle: false,
    refi_io_period_months: 12,
    refi_max_ltv: 75,
    refi_min_dscr: 1.25,
    refi_max_debt_yield: 8,
    disp_unreturned_capital: 0,
    disp_current_loan_balance: 0,
    disp_broker_fee_pct: 5,
    disp_lender_fee_pct: 1,
    disp_closing_title_fees: 0,
}
