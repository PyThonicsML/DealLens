'use client'

import { useState, useEffect, useRef, useCallback, useMemo, Suspense } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { useForm, useFieldArray, type FieldErrors } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { PlusCircle, Trash2, Loader2, UploadCloud, ImagePlus, X, FileText } from 'lucide-react'
import { motion, AnimatePresence, useInView } from 'framer-motion'

import { dealFormSchema, defaultFormValues, type DealFormValues } from '@/lib/schemas/proforma'
import { mapFormToProformaModel } from '@/lib/utils/proformaMapper'
import { useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { fadeInUp, GOLD } from '@/lib/motion'
import { GlassInput } from '@/components/ui/GlassInput'
import { GoldButton } from '@/components/ui/GoldButton'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { toast } from 'sonner'
import { ModelSettingsSection, MODEL_SETTINGS_DEFAULTS, type ModelSettingsValues } from '@/components/ui/ModelSettingsSection'
import RefinanceForm from './refinance-form'
import AcquisitionForm from './acquisition-form'
import FixFlipForm from './fix-flip-form'

const SECTION_COUNT = 10

const sectionVariants = fadeInUp('precise')

function FormSection({
    number,
    title,
    children,
    onVisible,
    errorCount = 0,
}: {
    number: number
    title: string
    children: React.ReactNode
    onVisible?: (n: number) => void
    errorCount?: number
}) {
    const ref = useRef<HTMLDivElement>(null)
    const isInView = useInView(ref, { once: false, amount: 0.3 })
    const hasErrors = errorCount > 0

    useEffect(() => {
        if (isInView && onVisible) {
            onVisible(number)
        }
    }, [isInView, number, onVisible])

    return (
        <motion.section
            ref={ref}
            id={`form-section-${number}`}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.1 }}
            variants={sectionVariants}
            className="relative overflow-hidden rounded-xl border p-6 mb-6 transition-all duration-300"
            style={{
                background: hasErrors ? 'rgba(198,40,40,0.03)' : '#FFFFFF',
                borderColor: hasErrors ? 'rgba(198,40,40,0.25)' : '#E5E2DC',
                boxShadow: hasErrors ? '0 0 20px rgba(198,40,40,0.08)' : '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                borderRadius: 12,
            }}
        >
            {/* Top edge glow */}
            <div
                className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                style={{
                    background: hasErrors
                        ? 'linear-gradient(90deg, transparent 10%, rgba(198,40,40,0.4), transparent 90%)'
                        : 'linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.2), transparent 90%)',
                }}
            />
            {/* Section header */}
            <div className="flex items-center gap-3 mb-6">
                <div
                    className="rounded-full flex items-center justify-center text-sm font-mono font-medium shrink-0"
                    style={{
                        width: 30,
                        height: 30,
                        background: hasErrors ? 'rgba(198,40,40,0.12)' : '#C8A960',
                        color: hasErrors ? '#C62828' : '#FFFFFF',
                    }}
                >
                    {number}
                </div>
                <h2
                    className="font-display text-xl tracking-wide"
                    style={{ color: '#1A1A1A' }}
                >
                    {title}
                </h2>
                {hasErrors && (
                    <span
                        className="text-[10px] font-mono px-2 py-0.5 rounded-full"
                        style={{
                            background: 'rgba(198,40,40,0.12)',
                            color: '#C62828',
                            border: '1px solid rgba(198,40,40,0.2)',
                        }}
                    >
                        {errorCount} {errorCount === 1 ? 'issue' : 'issues'}
                    </span>
                )}
            </div>
            {children}
        </motion.section>
    )
}

function SubLabel({ children }: { children: React.ReactNode }) {
    return (
        <div className="flex items-center gap-3 mt-2 mb-4">
            <div className="w-1 h-1 rounded-full" style={{ background: '#c8a960' }} />
            <h3
                className="text-xs font-medium uppercase tracking-wider"
                style={{ color: '#8A8A8A' }}
            >
                {children}
            </h3>
            <div
                className="flex-1 h-px"
                style={{ background: 'linear-gradient(90deg, #E5E2DC, transparent)' }}
            />
        </div>
    )
}

function GlassToggle({
    label,
    checked,
    onChange,
}: {
    label: string
    checked: boolean
    onChange: (checked: boolean) => void
}) {
    return (
        <div className="flex items-center justify-between">
            {label && (
                <span
                    className="text-sm font-medium"
                    style={{ color: '#1A1A1A' }}
                >
                    {label}
                </span>
            )}
            <button
                type="button"
                role="switch"
                aria-checked={checked}
                onClick={() => onChange(!checked)}
                className="relative inline-flex items-center w-11 h-6 rounded-full transition-all duration-300 cursor-pointer"
                style={{
                    background: checked ? 'rgba(200,169,96,0.6)' : '#E5E2DC',
                    boxShadow: checked ? '0 0 12px rgba(200,169,96,0.3)' : 'none',
                }}
            >
                <span
                    className="absolute top-[2px] w-5 h-5 rounded-full bg-white transition-transform duration-300"
                    style={{ transform: checked ? 'translateX(22px)' : 'translateX(2px)' }}
                />
            </button>
        </div>
    )
}

const SECTION_NAMES = [
    'Calc Method',
    'Project Info',
    'Financials',
    'Schedule',
    'Rent Roll',
    'Income',
    'Budget',
    'Debt',
    'Mezzanine',
    'Equity',
]

function ProgressDots({ activeSection, total }: { activeSection: number; total: number }) {
    return (
        <div className="fixed right-6 top-1/2 -translate-y-1/2 z-30 hidden lg:flex flex-col gap-2.5">
            {Array.from({ length: total }).map((_, i) => {
                const isActive = i + 1 === activeSection
                const isPast = i + 1 < activeSection
                return (
                    <div key={i} className="relative group flex items-center justify-end">
                        {/* Tooltip */}
                        <div
                            className="absolute right-5 opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none whitespace-nowrap px-2 py-1 rounded text-[10px] font-body"
                            style={{
                                background: '#FFFFFF',
                                border: '1px solid #E5E2DC',
                                boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
                                color: isActive ? '#C8A960' : '#6B6B6B',
                            }}
                        >
                            {SECTION_NAMES[i] || `Section ${i + 1}`}
                        </div>
                        <div
                            className="w-2 h-2 rounded-full transition-all duration-300 cursor-pointer"
                            style={{
                                background: isActive
                                    ? '#c8a960'
                                    : isPast
                                    ? `${GOLD}0.5)`
                                    : '#D9D5CD',
                                boxShadow: isActive
                                    ? `0 0 8px ${GOLD}0.5)`
                                    : 'none',
                                transform: isActive ? 'scale(1.5)' : 'scale(1)',
                            }}
                        />
                    </div>
                )
            })}
        </div>
    )
}

export default function NewDealPage() {
    return (
        <Suspense fallback={null}>
            <FormRouter />
        </Suspense>
    )
}

function FormRouter() {
    const searchParams = useSearchParams()
    const dealType = searchParams.get('type') || 'ground_up'
    if (dealType === 'refinance') return <RefinanceForm />
    if (dealType === 'acquisition') return <AcquisitionForm />
    if (dealType === 'fix_flip') return <FixFlipForm />
    return <NewDealForm />
}

export function NewDealForm({ editData, editDealId }: { editData?: any; editDealId?: string } = {}) {
    const router = useRouter()
    const searchParams = useSearchParams()
    const dealType = editData ? (editData._dealType || 'ground_up') : (searchParams.get('type') || 'ground_up')
    const isValueAdd = dealType === 'value_add'
    const dealTypeLabels: Record<string, string> = {
        ground_up: 'Ground-Up Development',
        value_add: 'Value-Add Deal',
        refinance: 'Stabilized Refinance',
        acquisition: 'Acquisition Deal',
    }
    const queryClient = useQueryClient()
    const [globalError, setGlobalError] = useState<string | null>(null)
    const [activeSection, setActiveSection] = useState(1)
    const [propertyImages, setPropertyImages] = useState<{ file?: File; preview: string; url?: string }[]>([])
    const imageInputRef = useRef<HTMLInputElement>(null)
    const [isExtracting, setIsExtracting] = useState(false)
    const [omFile, setOmFile] = useState<File | null>(null)
    const [extractionStats, setExtractionStats] = useState<{ total: number; filled: number } | null>(null)
    const [modelSettings, setModelSettings] = useState<ModelSettingsValues>({ ...MODEL_SETTINGS_DEFAULTS })
    const omInputRef = useRef<HTMLInputElement>(null)

    const { register, control, handleSubmit, watch, setValue, formState: { errors, isSubmitting } } = useForm<DealFormValues>({
        resolver: zodResolver(dealFormSchema) as any,
        defaultValues: editData ? { ...defaultFormValues, ...editData } : defaultFormValues,
    })

    const { fields: phaseFields } = useFieldArray({ control, name: 'phases' })
    const { fields: unitFields, append: appendUnit, remove: removeUnit } = useFieldArray({ control, name: 'units' })
    const { fields: hurdleFields } = useFieldArray({ control, name: 'hurdles' })

    const mezzToggle = watch('mezz_toggle')
    const watchedPhases = watch('phases')

    let currentStart = 0
    const cascadedPhases = watchedPhases.map(p => {
        const s = currentStart
        const e = s + (Number(p.duration_months) || 0)
        currentStart = e
        return { start: s, end: e }
    })

    const watchedUnits = watch('units')
    const totalUnits = watchedUnits.reduce((acc, curr) => acc + (Number(curr.units) || 0), 0)

    // Bug 8: Auto-calculate Construction Interest Reserve
    const watchedLandPurchase = watch('land_purchase')
    const watchedConstructionBase = watch('construction_base')
    const watchedConstMaxLtc = watch('const_max_ltc')
    const watchedConstRate = watch('const_interest_rate')
    const constPhase = watchedPhases.find(p => p.phase_name.toLowerCase() === 'construction')
    const constMonths = constPhase ? Number(constPhase.duration_months) || 0 : 0

    useEffect(() => {
        const totalBudgetEstimate = (Number(watchedLandPurchase) || 0) + (Number(watchedConstructionBase) || 0)
        const loanAmount = totalBudgetEstimate * ((Number(watchedConstMaxLtc) || 0) / 100)
        const monthlyRate = ((Number(watchedConstRate) || 0) / 100) / 12
        const reserve = Math.round(loanAmount * monthlyRate * constMonths * 0.5)
        setValue('interest_reserve', reserve)
    }, [watchedLandPurchase, watchedConstructionBase, watchedConstMaxLtc, watchedConstRate, constMonths, setValue])

    // Feature 1: Auto-sum expanded OpEx line items into residential_opex_annual
    const resOpexTaxes = watch('res_opex_taxes')
    const resOpexInsurance = watch('res_opex_insurance')
    const resOpexUtilities = watch('res_opex_utilities')
    const resOpexPayroll = watch('res_opex_payroll')
    const resOpexRepairs = watch('res_opex_repairs')
    const resOpexTotal = (Number(resOpexTaxes) || 0) + (Number(resOpexInsurance) || 0) +
        (Number(resOpexUtilities) || 0) + (Number(resOpexPayroll) || 0) + (Number(resOpexRepairs) || 0)

    useEffect(() => {
        setValue('residential_opex_annual', resOpexTotal)
    }, [resOpexTotal, setValue])

    const handleSectionVisible = useCallback((n: number) => {
        setActiveSection(n)
    }, [])

    // Map field names to section numbers for error counting & scroll-to
    const FIELD_SECTION_MAP: Record<string, number> = useMemo(() => ({
        project_title: 1, address: 1, city: 1, state: 1, zip: 1,
        site_area_sf: 1, gross_building_area_sf: 1, sponsor_name: 1, sponsor_initials: 1,
        acquisition_date: 2, sale_date: 2, exit_cap_rate: 2, vacancy_rate: 2,
        sales_commission_base: 2, closing_costs: 2, am_fee: 2, rent_growth_rate: 2,
        opex_growth_rate: 2, residential_opex_annual: 2, commercial_opex_annual: 2,
        res_opex_taxes: 2, res_opex_insurance: 2, res_opex_utilities: 2, res_opex_payroll: 2, res_opex_repairs: 2,
        capex_reserve_per_unit_per_month: 2,
        phases: 3,
        units: 4,
        application_fees: 5, rubs: 5, additional_income: 5,
        land_purchase: 6, carry_costs: 6, broker_commission: 6, architecture: 6,
        engineering: 6, permits: 6, legal: 6, accounting: 6, developer_fee_percent: 6,
        soft_cost_contingency_percent: 6, demolition: 6, site_clearing: 6,
        construction_base: 6, hard_cost_contingency_percent: 6,
        interest_reserve: 6, mezz_interest_reserve: 6,
        const_max_ltv: 7, const_max_ltc: 7, const_min_dscr: 7, const_min_debt_yield: 7,
        const_interest_rate: 7, perm_interest_rate: 7, perm_max_ltv: 7,
        perm_amortization_years: 7, perm_io_period_months: 7, perm_loan_fees: 7,
        mezz_toggle: 8, mezz_interest_rate: 8, mezz_term_months: 8,
        gp_ownership: 9, lp_ownership: 9, gp_capital_contribution: 9,
        refi_proceeds_gp_share: 9, hurdles: 9, catch_up_active: 9,
    }), [])

    // Count errors per section
    const sectionErrors = useMemo(() => {
        const counts: Record<number, number> = {}
        const flatErrors = (errs: FieldErrors<DealFormValues>, prefix = '') => {
            for (const [key, val] of Object.entries(errs)) {
                if (!val) continue
                const fullKey = prefix ? `${prefix}.${key}` : key
                const rootKey = key.split('.')[0]
                const section = FIELD_SECTION_MAP[rootKey]
                if (section) {
                    if (val && typeof val === 'object' && 'message' in val) {
                        counts[section] = (counts[section] || 0) + 1
                    } else if (Array.isArray(val)) {
                        val.forEach(item => { if (item) flatErrors(item as any, fullKey) })
                    } else if (typeof val === 'object') {
                        // Nested errors count as 1 per root field
                        counts[section] = (counts[section] || 0) + 1
                    }
                }
            }
        }
        flatErrors(errors)
        return counts
    }, [errors, FIELD_SECTION_MAP])

    // Scroll to first error field on validation failure
    const onInvalid = useCallback((fieldErrors: FieldErrors<DealFormValues>) => {
        const firstKey = Object.keys(fieldErrors)[0]
        if (!firstKey) return

        // Try to find the DOM element by name attribute
        const el = document.querySelector(`[name="${firstKey}"]`) as HTMLElement
            || document.querySelector(`[name^="${firstKey}."]`) as HTMLElement
            || document.querySelector(`[name^="${firstKey}["]`) as HTMLElement

        if (el) {
            el.scrollIntoView({ behavior: 'smooth', block: 'center' })
            // Focus the element after scroll
            setTimeout(() => el.focus(), 400)
        } else {
            // Fallback: scroll to the section
            const section = FIELD_SECTION_MAP[firstKey]
            if (section) {
                document.getElementById(`form-section-${section}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }
        }

        setGlobalError(null) // Don't show generic error for validation — inline messages are enough
    }, [FIELD_SECTION_MAP])

    const populateFormFromOM = (data: any) => {
        // Section 1 — Project Info
        if (data.project_name) setValue('project_title', data.project_name)
        if (data.address) setValue('address', data.address)
        if (data.city) setValue('city', data.city)
        if (data.state) setValue('state', data.state)
        if (data.zip_code) setValue('zip', data.zip_code)
        if (data.site_area_sf) setValue('site_area_sf', data.site_area_sf)
        if (data.gross_building_area_sf) setValue('gross_building_area_sf', data.gross_building_area_sf)
        if (data.sponsor_name) setValue('sponsor_name', data.sponsor_name)
        // Section 2 — Timeline & Assumptions
        if (data.exit_cap_rate) setValue('exit_cap_rate', data.exit_cap_rate)
        if (data.vacancy_rate) setValue('vacancy_rate', data.vacancy_rate)
        if (data.rent_growth_rate) setValue('rent_growth_rate', data.rent_growth_rate)
        // Section 3 — OpEx
        if (data.operating_expenses) {
            const ox = data.operating_expenses
            if (ox.real_estate_taxes != null) setValue('res_opex_taxes', ox.real_estate_taxes)
            if (ox.insurance != null) setValue('res_opex_insurance', ox.insurance)
            if (ox.utilities != null) setValue('res_opex_utilities', ox.utilities)
            if (ox.payroll != null) setValue('res_opex_payroll', ox.payroll)
            if (ox.repairs_maintenance != null) setValue('res_opex_repairs', ox.repairs_maintenance)
            if (ox.commercial_opex != null) setValue('commercial_opex_annual', ox.commercial_opex)
            if (ox.opex_growth_rate != null) setValue('opex_growth_rate', ox.opex_growth_rate)
            if (ox.capex_reserve != null) setValue('capex_reserve_per_unit_per_month', ox.capex_reserve)
        }
        // Rent roll units
        if (data.units?.length) {
            setValue('units', data.units.map((u: any) => ({
                unit_type: u.unit_type || '',
                units: u.units || 0,
                sf_per_unit: u.sf_per_unit || 0,
                base_rent: u.base_rent || 0,
            })))
        }
        // Other Income
        if (data.other_income) {
            const oi = data.other_income
            if (oi.application_fees != null) setValue('application_fees', oi.application_fees)
            if (oi.rubs != null) setValue('rubs', oi.rubs)
            if (oi.additional_income != null) setValue('additional_income', oi.additional_income)
        }
        // Budget — Land
        if (data.land_purchase) setValue('land_purchase', data.land_purchase)
        if (data.carry_costs) setValue('carry_costs', data.carry_costs)
        if (data.broker_commission) setValue('broker_commission', data.broker_commission)
        // Budget — Soft Costs
        if (data.soft_costs) {
            const sc = data.soft_costs
            if (sc.architecture != null) setValue('architecture', sc.architecture)
            if (sc.engineering != null) setValue('engineering', sc.engineering)
            if (sc.permits != null) setValue('permits', sc.permits)
            if (sc.legal != null) setValue('legal', sc.legal)
            if (sc.accounting != null) setValue('accounting', sc.accounting)
        }
        // Budget — Hard Costs
        if (data.construction_base) setValue('construction_base', data.construction_base)
        if (data.demolition) setValue('demolition', data.demolition)
        if (data.site_clearing) setValue('site_clearing', data.site_clearing)
        // Financing
        if (data.construction_loan) {
            const cl = data.construction_loan
            if (cl.max_ltv != null) setValue('const_max_ltv', cl.max_ltv)
            if (cl.max_ltc != null) setValue('const_max_ltc', cl.max_ltc)
            if (cl.interest_rate != null) setValue('const_interest_rate', cl.interest_rate)
            if (cl.min_dscr != null) setValue('const_min_dscr', cl.min_dscr)
            if (cl.min_debt_yield != null) setValue('const_min_debt_yield', cl.min_debt_yield)
        }
        if (data.permanent_loan) {
            const pl = data.permanent_loan
            if (pl.interest_rate != null) setValue('perm_interest_rate', pl.interest_rate)
            if (pl.max_ltv != null) setValue('perm_max_ltv', pl.max_ltv)
            if (pl.amortization_years != null) setValue('perm_amortization_years', pl.amortization_years)
            if (pl.io_period_months != null) setValue('perm_io_period_months', pl.io_period_months)
        }
    }

    const handleOMUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return
        e.target.value = ''

        setIsExtracting(true)
        setExtractionStats(null)

        try {
            const result = await api.extractOM(file, dealType === 'value_add' ? 'value_add' : 'ground_up')

            if (result.extracted_data) {
                populateFormFromOM(result.extracted_data)
                setOmFile(file)
                setExtractionStats({ total: result.stats.total_fields, filled: result.stats.filled_fields })
                if (result.warning) {
                    toast.warning(result.warning, { duration: 8000 })
                } else {
                    toast.success(`Extracted ${result.stats.filled_fields} of ${result.stats.total_fields} fields from your OM`)
                }
            }
        } catch (err: any) {
            toast.error(err.message || 'Failed to extract data from PDF')
        } finally {
            setIsExtracting(false)
        }
    }

    const onSubmit = async (data: DealFormValues) => {
        setGlobalError(null)

        // Pre-flight checks: catch incomplete deals before hitting the API
        const warnings: string[] = []
        const isConstructionDeal = dealType === 'ground_up' || dealType === 'value_add'

        if (isConstructionDeal) {
            const hasStabilization = data.phases.some(p => p.phase_name.toLowerCase() === 'stabilization' && p.duration_months > 0)
            const hasLeaseUp = data.phases.some(p => p.phase_name.toLowerCase() === 'lease-up' && p.duration_months > 0)
            const hasConstruction = data.phases.some(p => p.phase_name.toLowerCase() === 'construction' && p.duration_months > 0)
            const hasBudget = data.land_purchase > 0 || data.construction_base > 0

            if (!hasStabilization) warnings.push('Stabilization phase')
            if (!hasLeaseUp) warnings.push('Lease-Up phase')
            if (!hasConstruction) warnings.push('Construction phase')
            if (!hasBudget) warnings.push('land purchase or construction cost')
        }

        const hasRent = data.units.some(u => u.units > 0 && (u.rent_per_month > 0 || (u.rent_per_sf_per_year ?? 0) > 0))
        if (!hasRent) warnings.push('at least one unit with rent > $0')

        if (warnings.length > 0) {
            setGlobalError(`Cannot calculate — missing: ${warnings.join(', ')}. Please complete these fields to generate results.`)
            return
        }

        try {
            const payload = mapFormToProformaModel(data, dealType, modelSettings)
            let dealId = editDealId
            if (dealId) {
                // Update existing deal — create new version (POST creates, engine recalculates)
                const dealResponse = await api.post('/api/v1/deals', {
                    name: data.project_title,
                    proforma_data: payload
                })
                dealId = dealResponse.id
            } else {
                const dealResponse = await api.post('/api/v1/deals', {
                    name: data.project_title,
                    proforma_data: payload
                })
                dealId = dealResponse.id
            }
            // Upload any pending property images
            for (const img of propertyImages) {
                if (img.file) {
                    try {
                        await api.uploadFile(`/api/v1/deals/${dealId}/photos`, img.file)
                    } catch (e) {
                        console.warn('Failed to upload image:', e)
                    }
                }
            }
            // Auto-save OM to deal documents
            if (omFile) {
                try {
                    await api.uploadFile(`/api/v1/deals/${dealId}/documents`, omFile)
                } catch (e) {
                    console.warn('Failed to auto-save OM to documents:', e)
                }
            }
            await api.post(`/api/v1/deals/${dealId}/calculate`, {})
            queryClient.invalidateQueries({ queryKey: ['deals'] })
            router.push(`/deals/${dealId}/results`)
        } catch (err: any) {
            const msg = err.message || ''
            // Check for validation errors (422 response)
            try {
                const parsed = JSON.parse(msg.replace('API Error: ', ''))
                if (parsed.errors && Array.isArray(parsed.errors)) {
                    const errorMessages = parsed.errors.map((e: any) => e.message).join('\n• ')
                    const warningMessages = parsed.warnings?.map((w: any) => w.message).join('\n• ') || ''
                    setGlobalError(`${parsed.errors.length} validation error(s):\n• ${errorMessages}${warningMessages ? `\n\nWarnings:\n• ${warningMessages}` : ''}`)
                    return
                }
            } catch {
                // Not a validation error JSON — fall through to standard handling
            }
            // Parse engine errors into user-friendly guidance
            if (msg.includes('stabilization')) {
                setGlobalError('Missing Stabilization phase. Please add a Stabilization phase in the Project Schedule section.')
            } else if (msg.includes('hard_cost_draws')) {
                setGlobalError('Construction cost data is missing. Ensure the Construction phase has a duration greater than 0.')
            } else if (msg.includes('Calculation engine failed')) {
                setGlobalError('Some required fields are incomplete. Please fill in the budget, rent roll, and all schedule phases before calculating.')
            } else {
                setGlobalError(msg || 'An error occurred. Please check all fields and try again.')
            }
        }
    }

    const saveDraft = async () => {
        const data = watch()
        try {
            const payload = mapFormToProformaModel(data, dealType, modelSettings)
            await api.post('/api/v1/deals', {
                name: data.project_title || 'Untitled Draft',
                proforma_data: payload,
            })
            queryClient.invalidateQueries({ queryKey: ['deals'] })
            toast.success('Draft saved!')
        } catch {
            toast.error('Failed to save draft')
        }
    }

    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.4 }}
            className="pb-32"
        >
            <ProgressDots activeSection={activeSection} total={SECTION_COUNT} />

            {/* Page Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: 0.1 }}
                className="mb-8"
            >
                <h1
                    className="font-display text-4xl tracking-wide"
                    style={{
                        color: '#c8a960',
                    }}
                >
                    {dealTypeLabels[dealType] || 'New Deal'}
                </h1>
                <p
                    className="font-body mt-1 text-sm"
                    style={{ color: '#6B6B6B' }}
                >
                    Configure underwriting assumptions below.
                </p>
                <GoldDivider width="60px" delay={0.3} className="mt-3 !mx-0" />

                {/* Upload OM */}
                <div className="flex items-center gap-3 mt-4">
                    <button
                        type="button"
                        onClick={() => omInputRef.current?.click()}
                        disabled={isExtracting}
                        className="flex items-center gap-2 px-4 py-2.5 rounded-xl border text-sm font-medium transition-all duration-200 cursor-pointer"
                        style={{
                            color: isExtracting ? '#999999' : '#c8a960',
                            borderColor: isExtracting ? '#E5E2DC' : '#c8a960',
                            background: isExtracting ? '#F8F7F4' : 'rgba(200,169,96,0.06)',
                        }}
                    >
                        <FileText size={16} />
                        {isExtracting ? 'Analyzing document...' : 'Upload OM'}
                    </button>
                    {isExtracting && (
                        <div className="w-4 h-4 border-2 border-t-transparent rounded-full animate-spin" style={{ borderColor: '#c8a960', borderTopColor: 'transparent' }} />
                    )}
                    {extractionStats && !isExtracting && (
                        <span className="text-xs font-mono" style={{ color: '#8A8A8A' }}>
                            Extracted {extractionStats.filled} of {extractionStats.total} fields
                        </span>
                    )}
                </div>
                <input
                    ref={omInputRef}
                    type="file"
                    accept="application/pdf"
                    className="hidden"
                    onChange={handleOMUpload}
                />
                <p className="text-[11px] font-body mt-2" style={{ color: '#999999' }}>
                    * AI-extracted data is approximate. Always review all fields before calculating.
                </p>
            </motion.div>

            {/* Global Error */}
            <AnimatePresence>
                {globalError && (
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -10 }}
                        className="p-4 rounded-xl mb-6 font-body text-sm border"
                        style={{
                            background: 'rgba(198,40,40,0.06)',
                            borderColor: 'rgba(198,40,40,0.2)',
                            color: '#C62828',
                        }}
                    >
                        {globalError}
                    </motion.div>
                )}
            </AnimatePresence>

            <form onSubmit={handleSubmit(onSubmit, onInvalid)}>

                {/* 1. MODEL SETTINGS */}
                <ModelSettingsSection
                    dealType={dealType}
                    values={modelSettings}
                    onChange={setModelSettings}
                    onVisible={handleSectionVisible}
                />

                {/* 2. PROJECT INFO */}
                <FormSection number={2} title="Project Info" onVisible={handleSectionVisible} errorCount={sectionErrors[2] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        <GlassInput label="Project Name" {...register('project_title')} error={errors.project_title?.message} />
                        <div>
                            <SubLabel>Property Photos</SubLabel>
                            <div className="flex flex-wrap gap-3 mb-3">
                                {propertyImages.map((img, idx) => (
                                    <div
                                        key={idx}
                                        className="relative w-24 h-24 rounded-lg overflow-hidden border group"
                                        style={{ borderColor: '#E5E2DC' }}
                                    >
                                        <img
                                            src={img.preview}
                                            alt={`Property ${idx + 1}`}
                                            className="w-full h-full object-cover"
                                        />
                                        <button
                                            type="button"
                                            onClick={async () => {
                                                if (img.file) {
                                                    URL.revokeObjectURL(img.preview)
                                                }
                                                setPropertyImages(prev => prev.filter((_, i) => i !== idx))
                                            }}
                                            className="absolute top-1 right-1 w-5 h-5 rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity duration-150 cursor-pointer"
                                            style={{ background: 'rgba(0,0,0,0.6)', color: '#FFFFFF' }}
                                        >
                                            <X size={12} />
                                        </button>
                                    </div>
                                ))}
                                {propertyImages.length < 10 && (
                                    <button
                                        type="button"
                                        onClick={() => imageInputRef.current?.click()}
                                        className="w-24 h-24 rounded-lg border-2 border-dashed flex flex-col items-center justify-center gap-1 transition-all duration-200 cursor-pointer"
                                        style={{ borderColor: '#D9D5CD', color: '#999999' }}
                                        onMouseEnter={(e) => {
                                            ;(e.currentTarget as HTMLElement).style.borderColor = '#C8A960'
                                            ;(e.currentTarget as HTMLElement).style.color = '#C8A960'
                                        }}
                                        onMouseLeave={(e) => {
                                            ;(e.currentTarget as HTMLElement).style.borderColor = '#D9D5CD'
                                            ;(e.currentTarget as HTMLElement).style.color = '#999999'
                                        }}
                                    >
                                        <ImagePlus size={20} />
                                        <span className="text-[10px] font-body">Add Photo</span>
                                    </button>
                                )}
                            </div>
                            <input
                                ref={imageInputRef}
                                type="file"
                                accept="image/*"
                                multiple
                                className="hidden"
                                onChange={(e) => {
                                    const files = Array.from(e.target.files || [])
                                    const remaining = 10 - propertyImages.length
                                    const newImages = files.slice(0, remaining).map(file => ({
                                        file,
                                        preview: URL.createObjectURL(file),
                                    }))
                                    setPropertyImages(prev => [...prev, ...newImages])
                                    e.target.value = ''
                                }}
                            />
                            <p className="text-[11px] font-body" style={{ color: '#999999' }}>
                                Upload property photos. JPG, PNG, or HEIC. Max 10 images per deal.
                            </p>
                            {propertyImages.length >= 10 && (
                                <p className="text-[11px] font-body mt-1" style={{ color: '#c8a960' }}>
                                    Maximum 10 images reached. Remove an image to upload a new one.
                                </p>
                            )}
                        </div>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
                        <div className="md:col-span-2">
                            <GlassInput label="Address" {...register('address')} error={errors.address?.message} />
                        </div>
                        <GlassInput label="City" {...register('city')} />
                        <div className="flex gap-4">
                            <div className="w-1/2"><GlassInput label="State" {...register('state')} /></div>
                            <div className="w-1/2"><GlassInput label="Zip" {...register('zip')} /></div>
                        </div>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                        <GlassInput label="Total Units" type="number" readOnly value={totalUnits} hint="Auto-calculated from Rent Roll" />
                        <GlassInput label="Site Area SF" type="number" {...register('site_area_sf')} error={errors.site_area_sf?.message} />
                        <GlassInput label="Gross Building SF" type="number" {...register('gross_building_area_sf')} />
                        <div className="flex gap-4">
                            <div className="w-2/3"><GlassInput label="Sponsor" {...register('sponsor_name')} /></div>
                            <div className="w-1/3"><GlassInput label="Initials" {...register('sponsor_initials')} error={errors.sponsor_initials?.message} /></div>
                        </div>
                    </div>
                </FormSection>

                {/* 2. FINANCIAL ASSUMPTIONS */}
                <FormSection number={3} title="Financial Assumptions" onVisible={handleSectionVisible} errorCount={sectionErrors[3] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        <div className="flex flex-col">
                            <label
                                className="text-[11px] mb-1.5 font-body uppercase tracking-wider"
                                style={{ color: '#8A8A8A' }}
                            >
                                Acquisition Date
                            </label>
                            <input
                                type="date"
                                className="bg-transparent outline-none py-2.5 font-body text-[15px] transition-all duration-300 w-full focus:border-[#c8a960]"
                                style={{
                                    color: '#1A1A1A',
                                    borderBottom: `1px solid ${errors.acquisition_date ? '#C62828' : '#E5E2DC'}`,
                                }}
                                {...register('acquisition_date')}
                            />
                            {errors.acquisition_date && (
                                <span className="text-xs mt-1 font-body" style={{ color: '#C62828' }}>
                                    {errors.acquisition_date.message}
                                </span>
                            )}
                        </div>
                        <div className="flex flex-col">
                            <label
                                className="text-[11px] mb-1.5 font-body uppercase tracking-wider"
                                style={{ color: '#8A8A8A' }}
                            >
                                Expected Sale Date
                            </label>
                            <input
                                type="date"
                                className="bg-transparent outline-none py-2.5 font-body text-[15px] transition-all duration-300 w-full focus:border-[#c8a960]"
                                style={{
                                    color: '#1A1A1A',
                                    borderBottom: `1px solid ${errors.sale_date ? '#C62828' : '#E5E2DC'}`,
                                }}
                                {...register('sale_date')}
                            />
                            {errors.sale_date && (
                                <span className="text-xs mt-1 font-body" style={{ color: '#C62828' }}>
                                    {errors.sale_date.message}
                                </span>
                            )}
                        </div>
                        <GlassInput type="number" label="Exit Cap Rate" {...register('exit_cap_rate')} error={errors.exit_cap_rate?.message} suffix="%" />
                        <GlassInput type="number" label="Sales Commission" {...register('sales_commission_base')} suffix="%" />
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        <GlassInput type="number" label="Vacancy Rate" {...register('vacancy_rate')} suffix="%" />
                        <GlassInput type="number" label="Closing Costs" {...register('closing_costs')} suffix="%" />
                        <GlassInput type="number" label="Asset Mgmt Fee" {...register('am_fee')} suffix="%" />
                        <GlassInput type="number" label="Rent Growth Rate" {...register('rent_growth_rate')} suffix="%" />
                    </div>

                    <SubLabel>Residential Operating Expenses</SubLabel>
                    <div className="grid grid-cols-2 md:grid-cols-5 gap-6">
                        <GlassInput type="number" label="RE Taxes / Yr" {...register('res_opex_taxes')} prefix="$" />
                        <GlassInput type="number" label="Insurance / Yr" {...register('res_opex_insurance')} prefix="$" />
                        <GlassInput type="number" label="Utilities / Yr" {...register('res_opex_utilities')} prefix="$" />
                        <GlassInput type="number" label="Payroll / Yr" {...register('res_opex_payroll')} prefix="$" />
                        <GlassInput type="number" label="Repairs & Maint / Yr" {...register('res_opex_repairs')} prefix="$" />
                    </div>
                    <div
                        className="flex items-center justify-between mt-3 px-3 py-2 rounded-lg"
                        style={{ background: '#FAF8F3', border: '1px solid #E8E0C8' }}
                    >
                        <span className="text-xs font-body" style={{ color: '#8A8A8A' }}>Total Residential OpEx / Yr</span>
                        <span className="font-mono text-sm" style={{ color: '#C8A960' }}>
                            ${resOpexTotal.toLocaleString()}
                        </span>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-6">
                        <GlassInput type="number" label="Commercial OpEx / Yr" {...register('commercial_opex_annual')} prefix="$" />
                        <GlassInput type="number" label="OpEx Growth Rate" {...register('opex_growth_rate')} suffix="%" />
                        <GlassInput type="number" label="CapEx Rsv / Unit / Mo" {...register('capex_reserve_per_unit_per_month')} prefix="$" />
                    </div>
                </FormSection>

                {/* 3. PROJECT SCHEDULE */}
                <FormSection number={4} title="Project Schedule" onVisible={handleSectionVisible} errorCount={sectionErrors[4] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                        {phaseFields.map((field, index) => (
                            <div
                                key={field.id}
                                className="rounded-lg p-4 border transition-all duration-200"
                                style={{
                                    background: '#F8F7F4',
                                    borderColor: '#E5E2DC',
                                }}
                            >
                                <GlassInput
                                    type="number"
                                    label={`${field.phase_name} (Months)`}
                                    {...register(`phases.${index}.duration_months` as const)}
                                />
                                <div
                                    className="text-right text-[10px] mt-2 font-mono"
                                    style={{ color: '#999999' }}
                                >
                                    M{cascadedPhases[index].start + 1} – M{cascadedPhases[index].end}
                                </div>
                            </div>
                        ))}
                    </div>
                </FormSection>

                {/* 4. RENT ROLL */}
                <FormSection number={5} title="Rent Roll" onVisible={handleSectionVisible} errorCount={sectionErrors[5] || 0}>
                    <div className="space-y-4 mb-4">
                        <AnimatePresence>
                            {unitFields.map((field, index) => {
                                const uType = watch(`units.${index}.type` as const)
                                return (
                                    <motion.div
                                        key={field.id}
                                        initial={{ opacity: 0, scale: 0.95, y: 8 }}
                                        animate={{ opacity: 1, scale: 1, y: 0 }}
                                        exit={{ opacity: 0, scale: 0.95, y: -8 }}
                                        transition={{ duration: 0.25 }}
                                        className="grid grid-cols-12 gap-4 items-end p-4 rounded-lg border"
                                        style={{
                                            background: '#F8F7F4',
                                            borderColor: '#E5E2DC',
                                        }}
                                    >
                                        <div className="col-span-3">
                                            <GlassInput label="Name" {...register(`units.${index}.type_name` as const)} error={errors.units?.[index]?.type_name?.message} />
                                        </div>
                                        <div className="col-span-2">
                                            <label
                                                className="text-xs mb-1.5 font-body block"
                                                style={{ color: '#8A8A8A' }}
                                            >
                                                Type
                                            </label>
                                            <select
                                                className="w-full bg-transparent py-2.5 outline-none font-body text-[15px]"
                                                style={{
                                                    color: '#1A1A1A',
                                                    borderBottom: '1px solid #E5E2DC',
                                                }}
                                                {...register(`units.${index}.type` as const)}
                                            >
                                                <option value="residential" style={{ background: '#FFFFFF', color: '#1A1A1A' }}>Res</option>
                                                <option value="commercial" style={{ background: '#FFFFFF', color: '#1A1A1A' }}>Com</option>
                                            </select>
                                        </div>
                                        <div className="col-span-2">
                                            <GlassInput type="number" label="Count" {...register(`units.${index}.units` as const)} error={errors.units?.[index]?.units?.message} />
                                        </div>
                                        <div className="col-span-2">
                                            <GlassInput type="number" label="SF / Unit" {...register(`units.${index}.sf_per_unit` as const)} error={errors.units?.[index]?.sf_per_unit?.message} />
                                        </div>
                                        <div className="col-span-2">
                                            {uType === 'commercial' ? (
                                                <div className="flex gap-3 items-end">
                                                    <div className="flex-1">
                                                        <GlassInput type="number" label="Rent $/SF/Yr" {...register(`units.${index}.rent_per_sf_per_year` as const)} prefix="$" />
                                                    </div>
                                                    <div className="flex flex-col pb-1">
                                                        <span className="text-[10px] font-body" style={{ color: '#999999' }}>Mo Rent</span>
                                                        <span className="font-mono text-xs" style={{ color: 'rgba(200,169,96,0.7)' }}>
                                                            ${(() => {
                                                                const sf = Number(watch(`units.${index}.sf_per_unit` as const)) || 0
                                                                const rpsfy = Number(watch(`units.${index}.rent_per_sf_per_year` as const)) || 0
                                                                const mo = Math.round(rpsfy * sf / 12)
                                                                return mo > 0 ? mo.toLocaleString() : '—'
                                                            })()}
                                                        </span>
                                                    </div>
                                                </div>
                                            ) : (
                                                <GlassInput type="number" label="Rent / Mo" {...register(`units.${index}.rent_per_month` as const)} prefix="$" />
                                            )}
                                        </div>
                                        <div className="col-span-1 flex justify-center pb-2">
                                            <button
                                                type="button"
                                                onClick={() => removeUnit(index)}
                                                className="transition-all duration-200"
                                                style={{ color: 'rgba(198,40,40,0.3)' }}
                                                onMouseEnter={(e) => {
                                                    ;(e.currentTarget as HTMLElement).style.color = '#C62828'
                                                }}
                                                onMouseLeave={(e) => {
                                                    ;(e.currentTarget as HTMLElement).style.color = 'rgba(198,40,40,0.3)'
                                                }}
                                            >
                                                <Trash2 size={18} />
                                            </button>
                                        </div>
                                    </motion.div>
                                )
                            })}
                        </AnimatePresence>
                    </div>
                    <GoldButton
                        variant="ghost"
                        size="sm"
                        onClick={() => appendUnit({ type_name: 'New Type', type: 'residential', units: 1, sf_per_unit: 1000, rent_per_month: 2000, rent_per_sf_per_year: 0, rent_growth_rate: 3 })}
                    >
                        <PlusCircle size={16} />
                        <span className="ml-2">Add Unit Type</span>
                    </GoldButton>
                </FormSection>

                {/* 5. OTHER INCOME */}
                <FormSection number={6} title="Other Income" onVisible={handleSectionVisible} errorCount={sectionErrors[6] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <GlassInput type="number" label="App Fees (Unit/Yr)" {...register('application_fees')} prefix="$" />
                        <GlassInput type="number" label="RUBS (Unit/Mo)" {...register('rubs')} prefix="$" />
                        <GlassInput type="number" label="Additional / Yr" {...register('additional_income')} prefix="$" />
                    </div>
                </FormSection>

                {/* 6. DEVELOPMENT BUDGET */}
                <FormSection number={7} title="Development Budget" onVisible={handleSectionVisible} errorCount={sectionErrors[7] || 0}>
                    <SubLabel>Land Costs</SubLabel>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                        <GlassInput type="number" label="Purchase Price" {...register('land_purchase')} prefix="$" />
                        <GlassInput type="number" label="Carry Costs" {...register('carry_costs')} prefix="$" />
                        <GlassInput type="number" label="Broker Commission" {...register('broker_commission')} prefix="$" />
                    </div>

                    <SubLabel>Soft Costs</SubLabel>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        <GlassInput type="number" label="Architecture" {...register('architecture')} prefix="$" />
                        <GlassInput type="number" label="Engineering" {...register('engineering')} prefix="$" />
                        <GlassInput type="number" label="Permits" {...register('permits')} prefix="$" />
                        <GlassInput type="number" label="Legal" {...register('legal')} prefix="$" />
                        <GlassInput type="number" label="Accounting" {...register('accounting')} prefix="$" />
                        <GlassInput type="number" label="Developer Fee" {...register('developer_fee_percent')} suffix="%" />
                        <GlassInput type="number" label="Soft Contingency" {...register('soft_cost_contingency_percent')} suffix="%" />
                    </div>

                    <SubLabel>{isValueAdd ? 'Renovation Costs' : 'Hard Costs'}</SubLabel>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        <GlassInput type="number" label="Demolition" {...register('demolition')} prefix="$" />
                        <GlassInput type="number" label="Site Clearing" {...register('site_clearing')} prefix="$" />
                        <GlassInput type="number" label={isValueAdd ? 'Renovation Budget' : 'Base Construction'} {...register('construction_base')} prefix="$" />
                        <GlassInput type="number" label="Hard Contingency" {...register('hard_cost_contingency_percent')} suffix="%" />
                    </div>

                    <SubLabel>Financing Costs</SubLabel>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <GlassInput type="number" label="Const. Interest Reserve (auto)" {...register('interest_reserve')} prefix="$" readOnly />
                        {mezzToggle && (
                            <GlassInput type="number" label="Mezz. Interest Reserve" {...register('mezz_interest_reserve')} prefix="$" />
                        )}
                    </div>
                </FormSection>

                {/* 7. DEBT ASSUMPTIONS */}
                <FormSection number={8} title="Debt Assumptions" onVisible={handleSectionVisible} errorCount={sectionErrors[8] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        <div>
                            <SubLabel>Construction</SubLabel>
                            <div className="grid grid-cols-2 gap-4">
                                <GlassInput type="number" label="Max LTV" {...register('const_max_ltv')} suffix="%" />
                                <GlassInput type="number" label="Max LTC" {...register('const_max_ltc')} suffix="%" />
                                <GlassInput type="number" label="Min DSCR" {...register('const_min_dscr')} />
                                <GlassInput type="number" label="Min Debt Yield" {...register('const_min_debt_yield')} suffix="%" />
                                <div className="col-span-2">
                                    <GlassInput type="number" label="Interest Rate" {...register('const_interest_rate')} suffix="%" />
                                </div>
                            </div>
                        </div>

                        <div>
                            <SubLabel>Permanent</SubLabel>
                            <div className="grid grid-cols-2 gap-4">
                                <GlassInput type="number" label="Interest Rate" {...register('perm_interest_rate')} suffix="%" />
                                <GlassInput type="number" label="Max LTV" {...register('perm_max_ltv')} suffix="%" />
                                <GlassInput type="number" label="Amortization" {...register('perm_amortization_years')} suffix="Yrs" />
                                <GlassInput type="number" label="I/O Period" {...register('perm_io_period_months')} suffix="Mo" />
                                <div className="col-span-2">
                                    <GlassInput type="number" label="Loan Fees" {...register('perm_loan_fees')} suffix="%" />
                                </div>
                            </div>
                        </div>
                    </div>
                </FormSection>

                {/* 8. MEZZANINE DEBT */}
                <FormSection number={9} title="Mezzanine Debt" onVisible={handleSectionVisible} errorCount={sectionErrors[9] || 0}>
                    <GlassToggle label="Activate Mezzanine Constraint?" checked={!!mezzToggle} onChange={(v) => setValue('mezz_toggle', v)} />
                    {mezzToggle && (
                        <p className="text-[11px] font-body mt-2 ml-1" style={{ color: '#C8A960' }}>
                            Adds a secondary loan between senior debt and equity. Higher rate, but increases total leverage and reduces equity required.
                        </p>
                    )}

                    <AnimatePresence>
                        {mezzToggle && (
                            <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                transition={{ duration: 0.3 }}
                                className="overflow-hidden"
                            >
                                <GoldDivider width="100%" className="my-4" delay={0} animated={false} />
                                <div className="grid grid-cols-2 gap-6">
                                    <GlassInput type="number" label="Mezz Interest Rate" {...register('mezz_interest_rate')} suffix="%" />
                                    <GlassInput type="number" label="Mezz Term" {...register('mezz_term_months')} suffix="mo" />
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </FormSection>

                {/* 9. EQUITY & PROMOTE */}
                <FormSection number={10} title="Equity & Promote" onVisible={handleSectionVisible} errorCount={sectionErrors[10] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        <GlassInput type="number" label="GP Capital %" {...register('gp_capital_contribution')} suffix="%" />
                        <GlassInput type="number" label="GP Refi Share %" {...register('refi_proceeds_gp_share')} suffix="%" />
                        <div className="flex items-center gap-4 col-span-2 pt-2 text-sm">
                            <span
                                className="px-3 py-1.5 rounded-lg font-mono text-xs"
                                style={{
                                    background: '#F8F7F4',
                                    border: '1px solid #E5E2DC',
                                    color: '#6B6B6B',
                                }}
                            >
                                GP Split: {watch('gp_ownership')}%
                            </span>
                            <span
                                className="px-3 py-1.5 rounded-lg font-mono text-xs"
                                style={{
                                    background: '#F8F7F4',
                                    border: '1px solid #E5E2DC',
                                    color: '#6B6B6B',
                                }}
                            >
                                LP Split: {watch('lp_ownership')}%
                            </span>
                        </div>
                    </div>

                    <SubLabel>Promote Hurdles</SubLabel>

                    <div className="space-y-3">
                        {hurdleFields.map((field, index) => {
                            const isActive = watch(`hurdles.${index}.is_active` as const)
                            return (
                                <div
                                    key={field.id}
                                    className="rounded-lg p-4 flex flex-col gap-4 border transition-all duration-300"
                                    style={{
                                        background: isActive ? 'rgba(200,169,96,0.04)' : '#F8F7F4',
                                        borderColor: isActive ? 'rgba(200,169,96,0.2)' : '#E5E2DC',
                                        boxShadow: isActive ? '0 0 20px rgba(200,169,96,0.05)' : 'none',
                                    }}
                                >
                                    <div className="flex items-center justify-between">
                                        <span
                                            className="font-display text-xl"
                                            style={{ color: isActive ? '#C8A960' : '#999999' }}
                                        >
                                            Hurdle {index + 1}
                                        </span>
                                        <GlassToggle label="" checked={!!isActive} onChange={(v) => setValue(`hurdles.${index}.is_active` as const, v)} />
                                    </div>

                                    <AnimatePresence>
                                        {isActive && (
                                            <motion.div
                                                initial={{ height: 0, opacity: 0 }}
                                                animate={{ height: 'auto', opacity: 1 }}
                                                exit={{ height: 0, opacity: 0 }}
                                                transition={{ duration: 0.25 }}
                                                className="grid grid-cols-1 md:grid-cols-4 gap-4 overflow-hidden pt-2"
                                            >
                                                <GlassInput type="number" label="IRR Threshold" {...register(`hurdles.${index}.irr_threshold` as const)} suffix="%" />
                                                <GlassInput type="number" label="Promote Allocation" {...register(`hurdles.${index}.promote_percent` as const)} suffix="%" />
                                                <GlassInput type="number" label="GP Split" {...register(`hurdles.${index}.gp_percent` as const)} suffix="%" />
                                                <GlassInput type="number" label="LP Split" {...register(`hurdles.${index}.lp_percent` as const)} suffix="%" />
                                            </motion.div>
                                        )}
                                    </AnimatePresence>
                                </div>
                            )
                        })}
                    </div>

                    <div className="mt-6">
                        <div
                            className="flex items-center justify-between p-4 rounded-lg border"
                            style={{
                                background: '#F8F7F4',
                                borderColor: '#E5E2DC',
                            }}
                        >
                            <div className="flex-1">
                                <GlassToggle label="Catch-Up Provision" checked={!!watch('catch_up_active')} onChange={(v) => setValue('catch_up_active', v)} />
                            </div>
                        </div>
                        {watch('catch_up_active') && (
                            <p className="text-[11px] font-body mt-2 ml-1" style={{ color: '#C8A960' }}>
                                When active, the GP receives 100% of distributions above the preferred return until their promote share is fully caught up, before resuming the standard GP/LP split.
                            </p>
                        )}
                    </div>
                </FormSection>

                {/* BOTTOM ACTION BAR */}
                <motion.div
                    initial={{ y: 40, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.6, duration: 0.4 }}
                    className="fixed bottom-0 left-0 right-0 md:left-64 z-40 py-3.5 px-8 flex items-center justify-between"
                    style={{
                        background: 'rgba(255,255,255,0.95)',
                        boxShadow: '0 -4px 20px rgba(0,0,0,0.08)',
                    }}
                >
                    {/* Top gold gradient line */}
                    <div
                        className="absolute top-0 left-0 right-0 h-px"
                        style={{
                            background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.3), transparent 90%)`,
                        }}
                    />

                    {/* Section indicator */}
                    <span
                        className="text-[11px] font-mono hidden md:block"
                        style={{ color: '#999999' }}
                    >
                        Section {activeSection} of {SECTION_COUNT}
                    </span>

                    <div className="flex gap-3 ml-auto">
                        <GoldButton variant="ghost" size="sm" type="button" onClick={saveDraft}>
                            Save as Draft
                        </GoldButton>

                        <GoldButton
                            type="submit"
                            disabled={isSubmitting}
                            loading={isSubmitting}
                        >
                            {isSubmitting ? 'Running Engine...' : 'Calculate Deal'}
                        </GoldButton>
                    </div>
                </motion.div>

            </form>
        </motion.div>
    )
}
