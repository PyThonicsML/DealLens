'use client'

import { useState, useEffect, useRef, useCallback, useMemo, Suspense } from 'react'
import { useRouter } from 'next/navigation'
import { useForm, useFieldArray, type FieldErrors } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { PlusCircle, Trash2, ImagePlus, X, FileText } from 'lucide-react'
import { motion, AnimatePresence, useInView } from 'framer-motion'
import { useQueryClient } from '@tanstack/react-query'

import { ModelSettingsSection, MODEL_SETTINGS_DEFAULTS, type ModelSettingsValues } from '@/components/ui/ModelSettingsSection'
import { api } from '@/lib/api'
import { fadeInUp, GOLD } from '@/lib/motion'
import { GlassInput } from '@/components/ui/GlassInput'
import { GoldButton } from '@/components/ui/GoldButton'
import { toast } from 'sonner'
import { GoldDivider } from '@/components/ui/GoldDivider'

// ─── Schema ───────────────────────────────────────────────────────────

const acqResUnitSchema = z.object({
    unit_id: z.string().min(1),
    beds: z.coerce.number().default(1),
    baths: z.coerce.number().default(1),
    sf: z.coerce.number().default(0),
    monthly_rent: z.coerce.number().default(0),
    monthly_utility_fee: z.coerce.number().default(0),
    monthly_parking: z.coerce.number().default(0),
    monthly_bike_parking: z.coerce.number().default(0),
})

const acqCommTenantSchema = z.object({
    unit_id: z.string().min(1),
    tenant_name: z.string().default(''),
    sf: z.coerce.number().default(0),
    monthly_rent: z.coerce.number().default(0),
    monthly_cam: z.coerce.number().default(0),
    monthly_nnn: z.coerce.number().default(0),
})

const acquisitionFormSchema = z.object({
    // Mode toggle
    disposition_mode: z.boolean().default(false),

    // Section 1 — Property Info
    property_name: z.string().min(1, 'Property name is required'),
    address: z.string().default(''),
    city: z.string().default(''),
    state: z.string().default(''),
    zip_code: z.string().default(''),

    // Section 2 & 3 — Rent Roll
    residential_units: z.array(acqResUnitSchema).default([]),
    commercial_tenants: z.array(acqCommTenantSchema).default([]),

    // Vacancy rates
    residential_vacancy_rate: z.coerce.number().default(5),
    commercial_vacancy_rate: z.coerce.number().default(5),
    other_income_vacancy_rate: z.coerce.number().default(5),

    // Section 4 — Other Income (annual $)
    oi_internet: z.coerce.number().default(0),
    oi_late_fees: z.coerce.number().default(0),
    oi_pet_fees: z.coerce.number().default(0),
    oi_rubs: z.coerce.number().default(0),
    oi_cleaning_deposits: z.coerce.number().default(0),
    oi_storage: z.coerce.number().default(0),
    oi_other: z.coerce.number().default(0),

    // Section 5 — Operating Expenses
    exp_real_estate_taxes: z.coerce.number().default(0),
    exp_insurance: z.coerce.number().default(0),
    exp_utilities: z.coerce.number().default(0),
    exp_repairs_maintenance: z.coerce.number().default(0),
    exp_management_fee_percent: z.coerce.number().default(4.5),
    exp_reserves: z.coerce.number().default(0),

    // Section 6 — Loan Assumptions
    loan_interest_rate: z.coerce.number().default(5.5),
    loan_amortization_years: z.coerce.number().default(30),
    loan_term_years: z.coerce.number().default(5),
    loan_cap_rate: z.coerce.number().default(5.5),
    loan_ltv: z.coerce.number().default(75),
    loan_dscr: z.coerce.number().default(1.25),
    loan_debt_yield: z.coerce.number().default(8),
    loan_interest_only: z.boolean().default(false),
    loan_io_period_months: z.coerce.number().default(0),

    // Section 7 — Disposition Inputs (conditional)
    disp_unreturned_capital: z.coerce.number().default(0),
    disp_current_loan_balance: z.coerce.number().default(0),
    disp_broker_fee: z.coerce.number().default(0),
    disp_lender_fee: z.coerce.number().default(0),
    disp_closing_fees: z.coerce.number().default(0),
    disp_title_fees: z.coerce.number().default(0),
})

type AcquisitionFormValues = z.infer<typeof acquisitionFormSchema>

const defaultAcqValues: Partial<AcquisitionFormValues> = {
    disposition_mode: false,
    property_name: '',
    address: '',
    city: '',
    state: '',
    zip_code: '',
    residential_units: [
        { unit_id: 'R-1', beds: 1, baths: 1, sf: 0, monthly_rent: 0, monthly_utility_fee: 0, monthly_parking: 0, monthly_bike_parking: 0 },
    ],
    commercial_tenants: [],
    residential_vacancy_rate: 5,
    commercial_vacancy_rate: 5,
    other_income_vacancy_rate: 5,
    oi_internet: 0, oi_late_fees: 0, oi_pet_fees: 0, oi_rubs: 0,
    oi_cleaning_deposits: 0, oi_storage: 0, oi_other: 0,
    exp_real_estate_taxes: 0, exp_insurance: 0, exp_utilities: 0,
    exp_repairs_maintenance: 0, exp_management_fee_percent: 4.5, exp_reserves: 0,
    loan_interest_rate: 5.5, loan_amortization_years: 30, loan_term_years: 5,
    loan_cap_rate: 5.5, loan_ltv: 75, loan_dscr: 1.25, loan_debt_yield: 8,
    loan_interest_only: false, loan_io_period_months: 0,
    disp_unreturned_capital: 0, disp_current_loan_balance: 0,
    disp_broker_fee: 0, disp_lender_fee: 0, disp_closing_fees: 0, disp_title_fees: 0,
}

// ─── Mapper ───────────────────────────────────────────────────────────

function mapAcquisitionFormToPayload(data: AcquisitionFormValues, modelSettings?: ModelSettingsValues) {
    const isDisposition = data.disposition_mode

    const payload: any = {
        deal_type: 'refinance',
        model_settings: modelSettings ?? MODEL_SETTINGS_DEFAULTS,
        refinance: {
            mode: isDisposition ? 'disposition' : 'acquisition',
            property_info: {
                property_name: data.property_name,
                address: data.address,
                city: data.city,
                state: data.state,
                zip_code: data.zip_code,
            },
            residential_units: data.residential_units.map(u => ({
                unit_id: u.unit_id,
                beds: u.beds,
                baths: u.baths,
                sf: u.sf,
                monthly_rent: u.monthly_rent,
                monthly_utility_fee: u.monthly_utility_fee,
                monthly_parking: u.monthly_parking,
                monthly_bike_parking: u.monthly_bike_parking,
            })),
            commercial_tenants: data.commercial_tenants.map(t => ({
                unit_id: t.unit_id,
                tenant_name: t.tenant_name,
                sf: t.sf,
                monthly_rent: t.monthly_rent,
                monthly_cam: t.monthly_cam,
                monthly_nnn: t.monthly_nnn,
            })),
            residential_vacancy_rate: data.residential_vacancy_rate / 100,
            commercial_vacancy_rate: data.commercial_vacancy_rate / 100,
            other_income_vacancy_rate: data.other_income_vacancy_rate / 100,
            other_income: {
                internet: data.oi_internet,
                late_fees: data.oi_late_fees,
                pet_fees: data.oi_pet_fees,
                rubs: data.oi_rubs,
                cleaning_deposits: data.oi_cleaning_deposits,
                storage: data.oi_storage,
                other: data.oi_other,
            },
            expenses: {
                real_estate_taxes: data.exp_real_estate_taxes,
                insurance: data.exp_insurance,
                utilities: data.exp_utilities,
                repairs_maintenance: data.exp_repairs_maintenance,
                management_fee_percent: data.exp_management_fee_percent / 100,
                reserves: data.exp_reserves,
            },
            loan_assumptions: {
                interest_rate: data.loan_interest_rate / 100,
                amortization_years: data.loan_amortization_years,
                term_years: data.loan_term_years,
                cap_rate: data.loan_cap_rate / 100,
                ltv: data.loan_ltv / 100,
                dscr: data.loan_dscr,
                debt_yield: data.loan_debt_yield / 100,
                current_loan_balance: 0,
                interest_only: data.loan_interest_only,
                io_period_months: data.loan_interest_only ? data.loan_io_period_months : 0,
            },
        },
    }

    if (isDisposition) {
        payload.refinance.disposition = {
            unreturned_capital: data.disp_unreturned_capital,
            current_loan_balance: data.disp_current_loan_balance,
            broker_fee_percent: data.disp_broker_fee / 100,
            lender_fee_percent: data.disp_lender_fee / 100,
            loan_closing_fees: data.disp_closing_fees,
            title_fees: data.disp_title_fees,
        }
    }

    return payload
}

// ─── Shared Inline Components ─────────────────────────────────────────

const SECTION_NAMES = [
    'Calc Method',
    'Property Info',
    'Residential',
    'Commercial',
    'Other Income',
    'Expenses',
    'Loan',
    'Disposition',
]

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
                borderColor: hasErrors ? 'rgba(198,40,40,0.15)' : '#E5E2DC',
                boxShadow: hasErrors ? '0 0 20px rgba(198,40,40,0.06)' : '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
            }}
        >
            <div
                className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                style={{
                    background: hasErrors
                        ? 'linear-gradient(90deg, transparent 10%, rgba(198,40,40,0.3), transparent 90%)'
                        : `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)`,
                }}
            />
            <div className="flex items-center gap-3 mb-6">
                <div
                    className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-mono font-medium shrink-0"
                    style={{
                        background: hasErrors ? 'rgba(198,40,40,0.1)' : `${GOLD}0.1)`,
                        color: hasErrors ? '#C62828' : '#c8a960',
                        border: `1px solid ${hasErrors ? 'rgba(198,40,40,0.2)' : `${GOLD}0.2)`}`,
                        boxShadow: hasErrors ? '0 0 12px rgba(198,40,40,0.1)' : `0 0 12px ${GOLD}0.1)`,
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
                            background: 'rgba(198,40,40,0.08)',
                            color: '#C62828',
                            border: '1px solid rgba(198,40,40,0.15)',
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
                style={{ color: '#6B6B6B' }}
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
                    style={{ color: '#6B6B6B' }}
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

function ProgressDots({ activeSection, total }: { activeSection: number; total: number }) {
    return (
        <div className="fixed right-6 top-1/2 -translate-y-1/2 z-30 hidden lg:flex flex-col gap-2.5">
            {Array.from({ length: total }).map((_, i) => {
                const isActive = i + 1 === activeSection
                const isPast = i + 1 < activeSection
                return (
                    <div key={i} className="relative group flex items-center justify-end">
                        <div
                            className="absolute right-5 opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none whitespace-nowrap px-2 py-1 rounded text-[10px] font-body"
                            style={{
                                background: '#FFFFFF',
                                border: '1px solid #E5E2DC',
                                color: isActive ? '#c8a960' : '#6B6B6B',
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
                                    : '#E5E2DC',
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

// ─── Main Component ───────────────────────────────────────────────────

export default function AcquisitionForm({ editData, editDealId }: { editData?: any; editDealId?: string } = {}) {
    const router = useRouter()
    const queryClient = useQueryClient()
    const [globalError, setGlobalError] = useState<string | null>(null)
    const [activeSection, setActiveSection] = useState(1)

    const { register, control, handleSubmit, watch, setValue, formState: { errors, isSubmitting } } = useForm<AcquisitionFormValues>({
        resolver: zodResolver(acquisitionFormSchema) as any,
        defaultValues: editData ? { ...defaultAcqValues, ...editData } : defaultAcqValues,
    })

    const { fields: resFields, append: appendRes, remove: removeRes } = useFieldArray({ control, name: 'residential_units' })
    const { fields: commFields, append: appendComm, remove: removeComm } = useFieldArray({ control, name: 'commercial_tenants' })

    const [modelSettings, setModelSettings] = useState<ModelSettingsValues>({ ...MODEL_SETTINGS_DEFAULTS })
    const [propertyImages, setPropertyImages] = useState<{ file?: File; preview: string; url?: string }[]>([])
    const imageInputRef = useRef<HTMLInputElement>(null)
    const [isExtracting, setIsExtracting] = useState(false)
    const [omFile, setOmFile] = useState<File | null>(null)
    const [extractionStats, setExtractionStats] = useState<{ total: number; filled: number } | null>(null)
    const omInputRef = useRef<HTMLInputElement>(null)

    const ioToggle = watch('loan_interest_only')
    const dispositionMode = watch('disposition_mode')

    const sectionCount = dispositionMode ? 8 : 7
    const totalUnits = resFields.length + commFields.length

    const handleSectionVisible = useCallback((n: number) => {
        setActiveSection(n)
    }, [])

    const FIELD_SECTION_MAP: Record<string, number> = useMemo(() => ({
        property_name: 2, address: 2, city: 2, state: 2, zip_code: 2,
        residential_units: 3, residential_vacancy_rate: 3,
        commercial_tenants: 4, commercial_vacancy_rate: 4,
        oi_internet: 5, oi_late_fees: 5, oi_pet_fees: 5, oi_rubs: 5,
        oi_cleaning_deposits: 5, oi_storage: 5, oi_other: 5, other_income_vacancy_rate: 5,
        exp_real_estate_taxes: 6, exp_insurance: 6, exp_utilities: 6,
        exp_repairs_maintenance: 6, exp_management_fee_percent: 6, exp_reserves: 6,
        loan_interest_rate: 7, loan_amortization_years: 7, loan_term_years: 7,
        loan_cap_rate: 7, loan_ltv: 7, loan_dscr: 7, loan_debt_yield: 7,
        loan_interest_only: 7, loan_io_period_months: 7,
        disp_unreturned_capital: 8, disp_current_loan_balance: 8,
        disp_broker_fee: 8, disp_lender_fee: 8,
        disp_closing_fees: 8, disp_title_fees: 8,
    }), [])

    const sectionErrors = useMemo(() => {
        const counts: Record<number, number> = {}
        const flatErrors = (errs: FieldErrors<AcquisitionFormValues>) => {
            for (const [key, val] of Object.entries(errs)) {
                if (!val) continue
                const rootKey = key.split('.')[0]
                const section = FIELD_SECTION_MAP[rootKey]
                if (section) {
                    if (val && typeof val === 'object' && 'message' in val) {
                        counts[section] = (counts[section] || 0) + 1
                    } else if (Array.isArray(val)) {
                        counts[section] = (counts[section] || 0) + 1
                    } else if (typeof val === 'object') {
                        counts[section] = (counts[section] || 0) + 1
                    }
                }
            }
        }
        flatErrors(errors)
        return counts
    }, [errors, FIELD_SECTION_MAP])

    const onInvalid = useCallback((fieldErrors: FieldErrors<AcquisitionFormValues>) => {
        const firstKey = Object.keys(fieldErrors)[0]
        if (!firstKey) return
        const el = document.querySelector(`[name="${firstKey}"]`) as HTMLElement
            || document.querySelector(`[name^="${firstKey}."]`) as HTMLElement
            || document.querySelector(`[name^="${firstKey}["]`) as HTMLElement
        if (el) {
            el.scrollIntoView({ behavior: 'smooth', block: 'center' })
            setTimeout(() => el.focus(), 400)
        } else {
            const section = FIELD_SECTION_MAP[firstKey]
            if (section) {
                document.getElementById(`form-section-${section}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }
        }
        setGlobalError(null)
    }, [FIELD_SECTION_MAP])

    const populateFormFromOM = (data: any) => {
        if (data.project_name) setValue('property_name', data.project_name)
        if (data.address) setValue('address', data.address)
        if (data.city) setValue('city', data.city)
        if (data.state) setValue('state', data.state)
        if (data.zip_code) setValue('zip_code', data.zip_code)
        if (data.residential_units?.length) {
            setValue('residential_units', data.residential_units.map((u: any, i: number) => ({
                unit_id: u.unit_id || `R-${i + 1}`,
                beds: u.beds || 1,
                baths: u.baths || 1,
                sf: u.sf || 0,
                monthly_rent: u.monthly_rent || 0,
                monthly_utility_fee: u.monthly_utility_fee || 0,
                monthly_parking: u.monthly_parking || 0,
                monthly_bike_parking: u.monthly_bike_parking || 0,
            })))
        }
        if (data.commercial_units?.length) {
            setValue('commercial_tenants', data.commercial_units.map((u: any, i: number) => ({
                unit_id: u.unit_id || `C-${i + 1}`,
                tenant_name: u.tenant_name || '',
                sf: u.sf || 0,
                monthly_rent: u.monthly_rent || 0,
                monthly_cam: u.monthly_cam || 0,
                monthly_nnn: u.monthly_nnn || 0,
            })))
        }
        if (data.other_income) {
            const oi = data.other_income
            if (oi.internet != null) setValue('oi_internet', oi.internet)
            if (oi.rubs != null) setValue('oi_rubs', oi.rubs)
            if (oi.storage != null) setValue('oi_storage', oi.storage)
            if (oi.late_fees != null) setValue('oi_late_fees', oi.late_fees)
            if (oi.pet_fees != null) setValue('oi_pet_fees', oi.pet_fees)
            if (oi.other != null) setValue('oi_other', oi.other)
        }
        if (data.operating_expenses) {
            const ox = data.operating_expenses
            if (ox.real_estate_taxes != null) setValue('exp_real_estate_taxes', ox.real_estate_taxes)
            if (ox.insurance != null) setValue('exp_insurance', ox.insurance)
            if (ox.utilities != null) setValue('exp_utilities', ox.utilities)
            if (ox.repairs_maintenance != null) setValue('exp_repairs_maintenance', ox.repairs_maintenance)
            if (ox.management_fee_percent != null) setValue('exp_management_fee_percent', ox.management_fee_percent)
            if (ox.reserves != null) setValue('exp_reserves', ox.reserves)
        }
        if (data.loan_assumptions) {
            const la = data.loan_assumptions
            if (la.interest_rate != null) setValue('loan_interest_rate', la.interest_rate)
            if (la.amortization_years != null) setValue('loan_amortization_years', la.amortization_years)
            if (la.loan_term_years != null) setValue('loan_term_years', la.loan_term_years)
            if (la.cap_rate != null) setValue('loan_cap_rate', la.cap_rate)
            if (la.ltv_percent != null) setValue('loan_ltv', la.ltv_percent)
            if (la.dscr != null) setValue('loan_dscr', la.dscr)
            if (la.debt_yield != null) setValue('loan_debt_yield', la.debt_yield)
        }
        // Disposition fields
        if (data.disposition) {
            const d = data.disposition
            if (d.unreturned_capital != null) setValue('disp_unreturned_capital', d.unreturned_capital)
            if (d.current_loan_balance != null) setValue('disp_current_loan_balance', d.current_loan_balance)
            if (d.broker_fee != null) setValue('disp_broker_fee', d.broker_fee)
            if (d.lender_fee != null) setValue('disp_lender_fee', d.lender_fee)
            if (d.closing_fees != null) setValue('disp_closing_fees', d.closing_fees)
            if (d.title_fees != null) setValue('disp_title_fees', d.title_fees)
            if (d.unreturned_capital != null || d.current_loan_balance != null) {
                setValue('disposition_mode', true)
            }
        }
    }

    const handleOMUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return
        e.target.value = ''

        setIsExtracting(true)
        setExtractionStats(null)

        try {
            const result = await api.extractOM(file, 'acquisition')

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

    const onSubmit = async (data: AcquisitionFormValues) => {
        setGlobalError(null)

        const hasRent = data.residential_units.some(u => u.monthly_rent > 0)
            || data.commercial_tenants.some(t => t.monthly_rent > 0)

        if (data.residential_units.length === 0 && data.commercial_tenants.length === 0) {
            setGlobalError('Cannot calculate — add at least one residential unit or commercial tenant.')
            return
        }

        if (!hasRent) {
            setGlobalError('Cannot calculate — at least one unit or tenant must have rent > $0.')
            return
        }

        try {
            const payload = mapAcquisitionFormToPayload(data, modelSettings)
            const dealResponse = await api.post('/api/v1/deals', {
                name: data.property_name,
                proforma_data: payload,
            })
            const dealId = dealResponse.id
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
                // Not a validation error JSON — fall through
            }
            if (msg.includes('Calculation engine failed')) {
                setGlobalError('Engine error. Please check all fields — especially rent roll and loan assumptions.')
            } else {
                setGlobalError(msg || 'An error occurred. Please check all fields and try again.')
            }
        }
    }

    const saveDraft = async () => {
        const data = watch()
        try {
            const payload = mapAcquisitionFormToPayload(data, modelSettings)
            await api.post('/api/v1/deals', {
                name: data.property_name || 'Untitled Draft',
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
            <ProgressDots activeSection={activeSection} total={sectionCount} />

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
                    Acquisition Deal
                </h1>
                <p
                    className="font-body mt-1 text-sm"
                    style={{ color: '#8A8A8A' }}
                >
                    Stabilized property acquisition — rent roll, expenses, loan sizing, and optional disposition analysis.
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

            {/* Acquisition / Disposition Mode Toggle */}
            <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: 0.2 }}
                className="flex items-center justify-between p-4 rounded-xl border mb-6"
                style={{
                    background: '#FFFFFF',
                    borderColor: dispositionMode ? `${GOLD}0.3)` : '#E5E2DC',
                    boxShadow: dispositionMode ? `0 0 20px ${GOLD}0.08)` : 'none',
                    transition: 'border-color 0.3s, box-shadow 0.3s',
                }}
            >
                <div>
                    <GlassToggle label="Disposition Mode" checked={!!dispositionMode} onChange={(v) => setValue('disposition_mode', v)} />
                    <p
                        className="text-[11px] font-body mt-1 ml-0"
                        style={{ color: '#999999' }}
                    >
                        Enable to model property disposition with sale proceeds analysis
                    </p>
                </div>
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
                            borderColor: 'rgba(198,40,40,0.15)',
                            color: '#C62828',
                        }}
                    >
                        {globalError}
                    </motion.div>
                )}
            </AnimatePresence>

            <form onSubmit={handleSubmit(onSubmit, onInvalid)}>

                <ModelSettingsSection
                    dealType="acquisition"
                    values={modelSettings}
                    onChange={setModelSettings}
                    onVisible={handleSectionVisible}
                />

                {/* ── 2. PROJECT INFO ── */}
                <FormSection number={2} title="Project Info" onVisible={handleSectionVisible} errorCount={sectionErrors[2] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        <GlassInput label="Property Name" {...register('property_name')} error={errors.property_name?.message} />
                        <GlassInput
                            label="Total Units"
                            value={totalUnits}
                            readOnly
                            hint="Auto-calculated from rent roll"
                        />
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                        <div className="md:col-span-2">
                            <GlassInput label="Address" {...register('address')} />
                        </div>
                        <GlassInput label="City" {...register('city')} />
                        <div className="flex gap-4">
                            <div className="w-1/2"><GlassInput label="State" {...register('state')} /></div>
                            <div className="w-1/2"><GlassInput label="ZIP" {...register('zip_code')} /></div>
                        </div>
                    </div>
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
                </FormSection>

                {/* ── 2. RESIDENTIAL RENT ROLL ── */}
                <FormSection number={3} title="Residential Rent Roll" onVisible={handleSectionVisible} errorCount={sectionErrors[3] || 0}>
                    <p className="text-xs font-body mb-4" style={{ color: '#8A8A8A' }}>
                        Enter each residential unit. Utility, parking, and bike storage fees are per-unit monthly amounts.
                    </p>

                    {resFields.map((field, idx) => (
                        <motion.div
                            key={field.id}
                            initial={{ opacity: 0, y: 8 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -8 }}
                            className="grid grid-cols-2 md:grid-cols-9 gap-3 mb-3 items-end"
                        >
                            <GlassInput
                                label="Unit #"
                                value={`R-${idx + 1}`}
                                readOnly
                            />
                            <GlassInput
                                label="Beds"
                                type="number"
                                {...register(`residential_units.${idx}.beds` as const)}
                            />
                            <GlassInput
                                label="Baths"
                                type="number"
                                {...register(`residential_units.${idx}.baths` as const)}
                            />
                            <GlassInput
                                label="SF"
                                type="number"
                                {...register(`residential_units.${idx}.sf` as const)}
                            />
                            <GlassInput
                                label="Rent/Mo"
                                type="number"
                                prefix="$"
                                {...register(`residential_units.${idx}.monthly_rent` as const)}
                            />
                            <GlassInput
                                label="Utility/Mo"
                                type="number"
                                prefix="$"
                                {...register(`residential_units.${idx}.monthly_utility_fee` as const)}
                            />
                            <GlassInput
                                label="Parking/Mo"
                                type="number"
                                prefix="$"
                                {...register(`residential_units.${idx}.monthly_parking` as const)}
                            />
                            <GlassInput
                                label="Bike/Mo"
                                type="number"
                                prefix="$"
                                {...register(`residential_units.${idx}.monthly_bike_parking` as const)}
                            />
                            <div className="flex items-center justify-center">
                                {resFields.length > 1 && (
                                    <button
                                        type="button"
                                        onClick={() => removeRes(idx)}
                                        className="p-1.5 rounded-lg transition-colors hover:bg-red-500/10"
                                        style={{ color: 'rgba(198,40,40,0.5)' }}
                                    >
                                        <Trash2 size={16} />
                                    </button>
                                )}
                            </div>
                        </motion.div>
                    ))}

                    <div className="flex items-center justify-between mt-4">
                        <button
                            type="button"
                            onClick={() =>
                                appendRes({
                                    unit_id: `R-${resFields.length + 1}`,
                                    beds: 1, baths: 1, sf: 0, monthly_rent: 0,
                                    monthly_utility_fee: 0, monthly_parking: 0, monthly_bike_parking: 0,
                                })
                            }
                            className="flex items-center gap-2 text-sm font-medium transition-colors"
                            style={{ color: '#c8a960' }}
                        >
                            <PlusCircle size={16} /> Add Residential Unit
                        </button>
                    </div>

                    <SubLabel>Vacancy</SubLabel>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <GlassInput
                            label="Residential Vacancy Rate"
                            type="number"
                            suffix="%"
                            {...register('residential_vacancy_rate')}
                        />
                    </div>
                </FormSection>

                {/* ── 3. COMMERCIAL RENT ROLL ── */}
                <FormSection number={4} title="Commercial Rent Roll" onVisible={handleSectionVisible} errorCount={sectionErrors[4] || 0}>
                    <p className="text-xs font-body mb-4" style={{ color: '#8A8A8A' }}>
                        Enter commercial tenants. CAM and NNN are per-tenant monthly amounts. Leave empty for residential-only properties.
                    </p>

                    {commFields.map((field, idx) => (
                        <motion.div
                            key={field.id}
                            initial={{ opacity: 0, y: 8 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -8 }}
                            className="grid grid-cols-2 md:grid-cols-8 gap-3 mb-3 items-end"
                        >
                            <GlassInput
                                label="Tenant Name"
                                {...register(`commercial_tenants.${idx}.tenant_name` as const)}
                            />
                            <GlassInput
                                label="SF"
                                type="number"
                                {...register(`commercial_tenants.${idx}.sf` as const)}
                            />
                            <div className="flex flex-col">
                                <label className="text-xs mb-1.5 font-body" style={{ color: '#8A8A8A' }}>$/SF/Yr</label>
                                <input
                                    type="number"
                                    step="any"
                                    className="bg-transparent outline-none py-2.5 font-mono text-[15px] text-right w-full"
                                    style={{ color: '#A88B3D', borderBottom: '1px dashed rgba(200,169,96,0.4)',  }}
                                    value={(() => {
                                        const sf = Number(watch(`commercial_tenants.${idx}.sf` as const)) || 0
                                        const mo = Number(watch(`commercial_tenants.${idx}.monthly_rent` as const)) || 0
                                        return sf > 0 ? (mo * 12 / sf).toFixed(2) : ''
                                    })()}
                                    onChange={(e) => {
                                        const val = parseFloat(e.target.value)
                                        const sf = Number(watch(`commercial_tenants.${idx}.sf` as const)) || 0
                                        if (!isNaN(val) && sf > 0) {
                                            setValue(`commercial_tenants.${idx}.monthly_rent` as const, Math.round(val * sf / 12))
                                        }
                                    }}
                                    placeholder="0.00"
                                />
                            </div>
                            <GlassInput
                                label="Rent/Mo"
                                type="number"
                                prefix="$"
                                {...register(`commercial_tenants.${idx}.monthly_rent` as const)}
                            />
                            <GlassInput
                                label="CAM/Mo"
                                type="number"
                                prefix="$"
                                {...register(`commercial_tenants.${idx}.monthly_cam` as const)}
                            />
                            <GlassInput
                                label="NNN/Mo"
                                type="number"
                                prefix="$"
                                {...register(`commercial_tenants.${idx}.monthly_nnn` as const)}
                            />
                            <div className="flex items-center justify-center">
                                <button
                                    type="button"
                                    onClick={() => removeComm(idx)}
                                    className="p-1.5 rounded-lg transition-colors hover:bg-red-500/10"
                                    style={{ color: 'rgba(198,40,40,0.5)' }}
                                >
                                    <Trash2 size={16} />
                                </button>
                            </div>
                        </motion.div>
                    ))}

                    <div className="flex items-center justify-between mt-4">
                        <button
                            type="button"
                            onClick={() =>
                                appendComm({
                                    unit_id: `C-${commFields.length + 1}`,
                                    tenant_name: '', sf: 0, monthly_rent: 0,
                                    monthly_cam: 0, monthly_nnn: 0,
                                })
                            }
                            className="flex items-center gap-2 text-sm font-medium transition-colors"
                            style={{ color: '#c8a960' }}
                        >
                            <PlusCircle size={16} /> Add Commercial Tenant
                        </button>
                    </div>

                    {commFields.length > 0 && (
                        <>
                            <SubLabel>Vacancy</SubLabel>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                                <GlassInput
                                    label="Commercial Vacancy Rate"
                                    type="number"
                                    suffix="%"
                                    {...register('commercial_vacancy_rate')}
                                />
                            </div>
                        </>
                    )}
                </FormSection>

                {/* ── 4. OTHER INCOME ── */}
                <FormSection number={5} title="Other Income" onVisible={handleSectionVisible} errorCount={sectionErrors[5] || 0}>
                    <p className="text-xs font-body mb-4" style={{ color: '#8A8A8A' }}>
                        Property-level ancillary income (annual amounts).
                    </p>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
                        <GlassInput label="Internet" type="number" prefix="$" suffix="/yr" {...register('oi_internet')} />
                        <GlassInput label="RUBS" type="number" prefix="$" suffix="/yr" {...register('oi_rubs')} />
                        <GlassInput label="Storage" type="number" prefix="$" suffix="/yr" {...register('oi_storage')} />
                        <GlassInput label="Late Fees" type="number" prefix="$" suffix="/yr" {...register('oi_late_fees')} />
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
                        <GlassInput label="Pet Fees" type="number" prefix="$" suffix="/yr" {...register('oi_pet_fees')} />
                        <GlassInput label="Cleaning Deposits" type="number" prefix="$" suffix="/yr" {...register('oi_cleaning_deposits')} />
                        <GlassInput label="Other Income" type="number" prefix="$" suffix="/yr" {...register('oi_other')} />
                    </div>

                    <SubLabel>Vacancy</SubLabel>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <GlassInput
                            label="Other Income Vacancy Rate"
                            type="number"
                            suffix="%"
                            {...register('other_income_vacancy_rate')}
                        />
                    </div>
                </FormSection>

                {/* ── 5. OPERATING EXPENSES ── */}
                <FormSection number={6} title="Operating Expenses" onVisible={handleSectionVisible} errorCount={sectionErrors[6] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                        <GlassInput label="Real Estate Taxes" type="number" prefix="$" suffix="/yr" {...register('exp_real_estate_taxes')} />
                        <GlassInput label="Insurance" type="number" prefix="$" suffix="/yr" {...register('exp_insurance')} />
                        <GlassInput label="Utilities" type="number" prefix="$" suffix="/yr" {...register('exp_utilities')} />
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <GlassInput label="Repairs & Maintenance" type="number" prefix="$" suffix="/yr" {...register('exp_repairs_maintenance')} />
                        <GlassInput label="Reserves" type="number" prefix="$" suffix="/yr" {...register('exp_reserves')} />
                        <GlassInput label="Management Fee" type="number" suffix="%" {...register('exp_management_fee_percent')} />
                    </div>
                </FormSection>

                {/* ── 6. LOAN ASSUMPTIONS ── */}
                <FormSection number={7} title="Loan Assumptions" onVisible={handleSectionVisible} errorCount={sectionErrors[7] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
                        <GlassInput label="Interest Rate" type="number" suffix="%" {...register('loan_interest_rate')} />
                        <GlassInput label="Amortization" type="number" suffix="Yrs" {...register('loan_amortization_years')} />
                        <GlassInput label="Loan Term" type="number" suffix="Yrs" {...register('loan_term_years')} />
                        <GlassInput label="Cap Rate" type="number" suffix="%" {...register('loan_cap_rate')} />
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                        <GlassInput label="Max LTV" type="number" suffix="%" {...register('loan_ltv')} />
                        <GlassInput label="Min DSCR" type="number" suffix="x" {...register('loan_dscr')} />
                        <GlassInput label="Max Debt Yield" type="number" suffix="%" {...register('loan_debt_yield')} />
                    </div>

                    <div
                        className="flex items-center justify-between p-4 rounded-lg border mb-4"
                        style={{
                            background: '#FFFFFF',
                            borderColor: '#E5E2DC',
                        }}
                    >
                        <GlassToggle label="Interest Only Period" checked={!!ioToggle} onChange={(v) => setValue('loan_interest_only', v)} />
                    </div>
                    {ioToggle && (
                        <p className="text-[11px] font-body mt-2 ml-1" style={{ color: '#C8A960' }}>
                            Pay interest only for the specified period. No principal reduction — full balance due at maturity or refinance.
                        </p>
                    )}

                    <AnimatePresence>
                        {ioToggle && (
                            <motion.div
                                initial={{ opacity: 0, height: 0 }}
                                animate={{ opacity: 1, height: 'auto' }}
                                exit={{ opacity: 0, height: 0 }}
                                transition={{ duration: 0.3 }}
                                className="overflow-hidden"
                            >
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2">
                                    <GlassInput
                                        label="I/O Period"
                                        type="number"
                                        suffix="mo"
                                        {...register('loan_io_period_months')}
                                    />
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </FormSection>

                {/* ── 7. DISPOSITION INPUTS (conditional) ── */}
                <AnimatePresence>
                    {dispositionMode && (
                        <motion.div
                            initial={{ opacity: 0, height: 0 }}
                            animate={{ opacity: 1, height: 'auto' }}
                            exit={{ opacity: 0, height: 0 }}
                            transition={{ duration: 0.4 }}
                            className="overflow-hidden"
                        >
                            <FormSection number={8} title="Disposition Inputs" onVisible={handleSectionVisible} errorCount={sectionErrors[8] || 0}>
                                <p className="text-xs font-body mb-4" style={{ color: '#8A8A8A' }}>
                                    Sale proceeds and exit cost assumptions for disposition analysis.
                                </p>
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                                    <GlassInput label="Unreturned Capital" type="number" prefix="$" {...register('disp_unreturned_capital')} />
                                    <GlassInput label="Current Loan Balance" type="number" prefix="$" {...register('disp_current_loan_balance')} />
                                    <GlassInput label="Broker Fee" type="number" suffix="%" {...register('disp_broker_fee')} />
                                </div>
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                                    <GlassInput label="Lender Fee" type="number" suffix="%" {...register('disp_lender_fee')} />
                                    <GlassInput label="Closing / Title Fees" type="number" prefix="$" {...register('disp_closing_fees')} />
                                    <GlassInput label="Title Fees" type="number" prefix="$" {...register('disp_title_fees')} />
                                </div>
                            </FormSection>
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* BOTTOM ACTION BAR */}
                <motion.div
                    initial={{ y: 40, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.6, duration: 0.4 }}
                    className="fixed bottom-0 left-0 right-0 md:left-64 z-40 py-3.5 px-8 flex items-center justify-between"
                    style={{
                        background: 'rgba(255,255,255,0.95)',
                        boxShadow: '0 -4px 20px rgba(0,0,0,0.06)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px"
                        style={{
                            background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.3), transparent 90%)`,
                        }}
                    />
                    <span
                        className="text-[11px] font-mono hidden md:block"
                        style={{ color: '#999999' }}
                    >
                        Section {activeSection} of {sectionCount}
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
