'use client'

import { useState, useEffect, useRef, useCallback, useMemo } from 'react'
import { useRouter } from 'next/navigation'
import { useForm, useFieldArray, type FieldErrors } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { PlusCircle, Trash2, ImagePlus, X, FileText } from 'lucide-react'
import { motion, AnimatePresence, useInView } from 'framer-motion'
import { useQueryClient } from '@tanstack/react-query'

import { api } from '@/lib/api'
import { fadeInUp, GOLD } from '@/lib/motion'
import { GlassInput } from '@/components/ui/GlassInput'
import { GoldButton } from '@/components/ui/GoldButton'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { toast } from 'sonner'
import { ModelSettingsSection, MODEL_SETTINGS_DEFAULTS, type ModelSettingsValues } from '@/components/ui/ModelSettingsSection'

// ─── Schema ───────────────────────────────────────────────────────────

const budgetItemSchema = z.object({
    name: z.string().min(1, 'Item name is required'),
    total: z.coerce.number().default(0),
    start_month: z.coerce.number().default(0),
    end_month: z.coerce.number().default(0),
})

const fixFlipFormSchema = z.object({
    // Section 1 — Property Info
    project_name: z.string().min(1, 'Project name is required'),
    address: z.string().default(''),
    city: z.string().default(''),
    state: z.string().default(''),
    zip_code: z.string().default(''),
    year_built: z.coerce.number().default(0),
    home_sf: z.coerce.number().default(0),
    lot_size: z.coerce.number().default(0),
    beds: z.coerce.number().default(0),
    baths: z.coerce.number().default(0),
    garage: z.coerce.number().default(0),

    // Section 2 — Project Timing
    start_date: z.string().default(''),
    hold_months: z.coerce.number().max(36).default(12),
    purchase_month: z.coerce.number().default(0),
    construction_start_month: z.coerce.number().default(1),
    construction_end_month: z.coerce.number().default(6),
    marketing_period_months: z.coerce.number().default(2),
    sale_month: z.coerce.number().default(9),

    // Section 3 — Purchase & Sale
    purchase_price: z.coerce.number().default(0),
    arv_per_sf: z.coerce.number().default(0),
    closing_cost_percent: z.coerce.number().default(2.5),
    acquisition_fee_percent: z.coerce.number().default(2),
    selling_cost_percent: z.coerce.number().default(7),

    // Section 4 — Budget
    budget_items: z.array(budgetItemSchema).default([]),

    // Section 5 — Financing
    ltc_percent: z.coerce.number().default(80),
    ltv_percent: z.coerce.number().default(75),
    interest_rate: z.coerce.number().default(9.5),
    loan_fees_percent: z.coerce.number().default(2),
    interest_only: z.boolean().default(true),

    // Section 6 — Partnership
    sponsor_contribution_percent: z.coerce.number().default(10),
    sponsor_ownership_percent: z.coerce.number().default(40),
    lp_contribution_percent: z.coerce.number().default(90),
    lp_ownership_percent: z.coerce.number().default(60),
})

type FixFlipFormValues = z.infer<typeof fixFlipFormSchema>

const DEFAULT_BUDGET_ITEMS = [
    { name: 'Architect & Engineer', total: 0, start_month: 0, end_month: 1 },
    { name: 'Environmental', total: 0, start_month: 0, end_month: 1 },
    { name: 'Permits & Fees', total: 0, start_month: 0, end_month: 1 },
    { name: 'Legal', total: 0, start_month: 0, end_month: 1 },
    { name: 'Accounting', total: 0, start_month: 0, end_month: 1 },
    { name: 'Insurance', total: 0, start_month: 0, end_month: 12 },
    { name: 'Real Estate Taxes', total: 0, start_month: 0, end_month: 12 },
    { name: 'Developer Fee', total: 0, start_month: 0, end_month: 6 },
    { name: 'Developer Overhead', total: 0, start_month: 0, end_month: 6 },
    { name: 'Utilities', total: 0, start_month: 1, end_month: 6 },
    { name: 'Marketing & Advertising', total: 0, start_month: 6, end_month: 9 },
    { name: 'Soft Cost Contingency', total: 0, start_month: 0, end_month: 6 },
    { name: 'Demolition', total: 0, start_month: 1, end_month: 2 },
    { name: 'Construction', total: 0, start_month: 1, end_month: 6 },
    { name: 'Construction Contingency', total: 0, start_month: 1, end_month: 6 },
]

const defaultFixFlipValues: Partial<FixFlipFormValues> = {
    project_name: '',
    address: '',
    city: '',
    state: '',
    zip_code: '',
    year_built: 0,
    home_sf: 0,
    lot_size: 0,
    beds: 0,
    baths: 0,
    garage: 0,
    start_date: '',
    hold_months: 12,
    purchase_month: 0,
    construction_start_month: 1,
    construction_end_month: 6,
    marketing_period_months: 2,
    sale_month: 9,
    purchase_price: 0,
    arv_per_sf: 0,
    closing_cost_percent: 2.5,
    acquisition_fee_percent: 2,
    selling_cost_percent: 7,
    budget_items: DEFAULT_BUDGET_ITEMS,
    ltc_percent: 80,
    ltv_percent: 75,
    interest_rate: 9.5,
    loan_fees_percent: 2,
    interest_only: true,
    sponsor_contribution_percent: 10,
    sponsor_ownership_percent: 40,
    lp_contribution_percent: 90,
    lp_ownership_percent: 60,
}

// ─── Mapper ───────────────────────────────────────────────────────────

function mapFixFlipFormToPayload(data: FixFlipFormValues, modelSettings?: ModelSettingsValues) {
    return {
        deal_type: 'fix_and_flip',
        ...(modelSettings ? { model_settings: modelSettings } : {}),
        fix_and_flip: {
            property_info: {
                name: data.project_name,
                address: data.address,
                city: data.city,
                state: data.state,
                zip_code: data.zip_code,
                year_built: data.year_built,
                sf: data.home_sf,
                lot_size: data.lot_size,
                beds: data.beds,
                baths: data.baths,
                garage: data.garage,
            },
            timing: {
                start_date: data.start_date,
                hold_months: data.hold_months,
                purchase_month: data.purchase_month,
                construction_start_month: data.construction_start_month,
                construction_end_month: data.construction_end_month,
                marketing_period_months: data.marketing_period_months,
                sale_month: data.sale_month,
            },
            purchase_price: data.purchase_price,
            arv_per_sf: data.arv_per_sf,
            closing_cost_percent: data.closing_cost_percent / 100,
            acquisition_fee_percent: data.acquisition_fee_percent / 100,
            selling_cost_percent: data.selling_cost_percent / 100,
            budget_items: data.budget_items.map(item => ({
                name: item.name,
                total: item.total,
                start_month: item.start_month,
                end_month: item.end_month,
            })),
            financing: {
                ltc_percent: data.ltc_percent / 100,
                ltv_percent: data.ltv_percent / 100,
                interest_rate: data.interest_rate / 100,
                loan_fees_percent: data.loan_fees_percent / 100,
                interest_only: data.interest_only,
            },
            partnership: {
                sponsor_contribution_percent: data.sponsor_contribution_percent / 100,
                sponsor_ownership_percent: data.sponsor_ownership_percent / 100,
                lp_contribution_percent: data.lp_contribution_percent / 100,
                lp_ownership_percent: data.lp_ownership_percent / 100,
            },
        },
    }
}

// ─── Shared Inline Components ─────────────────────────────────────────

const SECTION_COUNT = 7
const sectionVariants = fadeInUp('precise')

const SECTION_NAMES = [
    'Calc Method',
    'Property Info',
    'Timing',
    'Purchase & Sale',
    'Budget',
    'Financing',
    'Partnership',
]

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
                borderRadius: 12,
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
                        background: hasErrors ? 'rgba(198,40,40,0.1)' : '#C8A960',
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

export default function FixFlipForm() {
    const router = useRouter()
    const queryClient = useQueryClient()
    const [globalError, setGlobalError] = useState<string | null>(null)
    const [activeSection, setActiveSection] = useState(1)
    const [modelSettings, setModelSettings] = useState<ModelSettingsValues>({ ...MODEL_SETTINGS_DEFAULTS })
    const [propertyImages, setPropertyImages] = useState<{ file?: File; preview: string; url?: string }[]>([])
    const imageInputRef = useRef<HTMLInputElement>(null)
    const [isExtracting, setIsExtracting] = useState(false)
    const [omFile, setOmFile] = useState<File | null>(null)
    const [extractionStats, setExtractionStats] = useState<{ total: number; filled: number } | null>(null)
    const omInputRef = useRef<HTMLInputElement>(null)

    const { register, control, handleSubmit, watch, setValue, formState: { errors, isSubmitting } } = useForm<FixFlipFormValues>({
        resolver: zodResolver(fixFlipFormSchema) as any,
        defaultValues: defaultFixFlipValues,
    })

    const { fields: budgetFields, append: appendBudget, remove: removeBudget } = useFieldArray({
        control,
        name: 'budget_items',
    })

    const ioToggle = watch('interest_only')
    const homeSf = watch('home_sf')
    const arvPerSf = watch('arv_per_sf')
    const arvTotal = (homeSf || 0) * (arvPerSf || 0)

    const budgetItems = watch('budget_items')
    const totalBudget = useMemo(() => {
        return (budgetItems || []).reduce((sum, item) => sum + (item.total || 0), 0)
    }, [budgetItems])

    const handleSectionVisible = useCallback((n: number) => {
        setActiveSection(n)
    }, [])

    const FIELD_SECTION_MAP: Record<string, number> = useMemo(() => ({
        project_name: 2, address: 2, city: 2, state: 2, zip_code: 2,
        year_built: 2, home_sf: 2, lot_size: 2, beds: 2, baths: 2, garage: 2,
        start_date: 3, hold_months: 3, purchase_month: 3,
        construction_start_month: 3, construction_end_month: 3,
        marketing_period_months: 3, sale_month: 3,
        purchase_price: 4, arv_per_sf: 4, closing_cost_percent: 4,
        acquisition_fee_percent: 4, selling_cost_percent: 4,
        budget_items: 5,
        ltc_percent: 6, ltv_percent: 6, interest_rate: 6,
        loan_fees_percent: 6, interest_only: 6,
        sponsor_contribution_percent: 7, sponsor_ownership_percent: 7,
        lp_contribution_percent: 7, lp_ownership_percent: 7,
    }), [])

    const sectionErrors = useMemo(() => {
        const counts: Record<number, number> = {}
        const flatErrors = (errs: FieldErrors<FixFlipFormValues>) => {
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

    const onInvalid = useCallback((fieldErrors: FieldErrors<FixFlipFormValues>) => {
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
        if (data.project_name) setValue('project_name', data.project_name)
        if (data.address) setValue('address', data.address)
        if (data.city) setValue('city', data.city)
        if (data.state) setValue('state', data.state)
        if (data.zip_code) setValue('zip_code', data.zip_code)
        if (data.year_built) setValue('year_built', data.year_built)
        if (data.home_sf) setValue('home_sf', data.home_sf)
        if (data.lot_size) setValue('lot_size', data.lot_size)
        if (data.beds) setValue('beds', data.beds)
        if (data.baths) setValue('baths', data.baths)
        if (data.purchase_price) setValue('purchase_price', data.purchase_price)
        if (data.arv_per_sf) setValue('arv_per_sf', data.arv_per_sf)
        if (data.hold_months) setValue('hold_months', data.hold_months)
        if (data.interest_rate) setValue('interest_rate', data.interest_rate)
        if (data.ltc_percent) setValue('ltc_percent', data.ltc_percent)
        if (data.ltv_percent) setValue('ltv_percent', data.ltv_percent)
        if (data.budget_items?.length) {
            const items = data.budget_items.map((item: any) => ({
                name: item.name || '',
                total: item.total || 0,
                start_month: 0,
                end_month: 0,
            }))
            setValue('budget_items', items)
        }
    }

    const handleOMUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return
        e.target.value = ''

        setIsExtracting(true)
        setExtractionStats(null)

        try {
            const result = await api.extractOM(file, 'fix_and_flip')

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

    const onSubmit = async (data: FixFlipFormValues) => {
        setGlobalError(null)

        if (data.purchase_price <= 0) {
            setGlobalError('Purchase price must be greater than $0.')
            return
        }

        if (data.home_sf <= 0) {
            setGlobalError('Home SF must be greater than 0.')
            return
        }

        try {
            const payload = mapFixFlipFormToPayload(data, modelSettings)
            const dealResponse = await api.post('/api/v1/deals', {
                name: data.project_name,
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
                setGlobalError('Engine error. Please check all fields — especially budget items and financing assumptions.')
            } else {
                setGlobalError(msg || 'An error occurred. Please check all fields and try again.')
            }
        }
    }

    const saveDraft = async () => {
        const data = watch()
        try {
            const payload = mapFixFlipFormToPayload(data, modelSettings)
            await api.post('/api/v1/deals', {
                name: data.project_name || 'Untitled Draft',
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
                    style={{ color: '#c8a960' }}
                >
                    Fix &amp; Flip
                </h1>
                <p
                    className="font-body mt-1 text-sm"
                    style={{ color: '#8A8A8A' }}
                >
                    Residential rehab underwriting — purchase, renovate, and sell.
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
                    dealType="fix_flip"
                    values={modelSettings}
                    onChange={setModelSettings}
                    onVisible={handleSectionVisible}
                />

                {/* ── 2. PROPERTY INFO ── */}
                <FormSection number={2} title="Property Info" onVisible={handleSectionVisible} errorCount={sectionErrors[2] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        <GlassInput label="Project Name" {...register('project_name')} error={errors.project_name?.message} />
                        <GlassInput label="Address" {...register('address')} />
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
                        <div className="md:col-span-2">
                            <GlassInput label="City" {...register('city')} />
                        </div>
                        <GlassInput label="State" {...register('state')} />
                        <GlassInput label="ZIP" {...register('zip_code')} />
                    </div>
                    <SubLabel>Property Details</SubLabel>
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-6 mb-6">
                        <GlassInput label="Year Built" type="number" {...register('year_built')} />
                        <GlassInput label="Home SF" type="number" suffix="SF" {...register('home_sf')} />
                        <GlassInput label="Lot Size" type="number" suffix="SF" {...register('lot_size')} />
                    </div>
                    <div className="grid grid-cols-3 gap-6 mb-6">
                        <GlassInput label="Beds" type="number" {...register('beds')} />
                        <GlassInput label="Baths" type="number" {...register('baths')} />
                        <GlassInput label="Garage" type="number" {...register('garage')} />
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

                {/* ── 3. PROJECT TIMING ── */}
                <FormSection number={3} title="Project Timing" onVisible={handleSectionVisible} errorCount={sectionErrors[3] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        <GlassInput label="Start Date" type="date" {...register('start_date')} />
                        <GlassInput label="Hold Period" type="number" suffix="mo" hint="Max 36 months" {...register('hold_months')} />
                    </div>
                    <SubLabel>Milestones</SubLabel>
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-6 mb-6">
                        <GlassInput label="Purchase Month" type="number" hint="Month 0 = closing" {...register('purchase_month')} />
                        <GlassInput label="Construction Start" type="number" suffix="mo" {...register('construction_start_month')} />
                        <GlassInput label="Construction End" type="number" suffix="mo" {...register('construction_end_month')} />
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-2 gap-6">
                        <GlassInput label="Marketing Period" type="number" suffix="mo" {...register('marketing_period_months')} />
                        <GlassInput label="Sale Month" type="number" suffix="mo" {...register('sale_month')} />
                    </div>
                </FormSection>

                {/* ── 4. PURCHASE & SALE ── */}
                <FormSection number={4} title="Purchase & Sale" onVisible={handleSectionVisible} errorCount={sectionErrors[4] || 0}>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        <GlassInput label="Purchase Price" type="number" prefix="$" {...register('purchase_price')} />
                        <GlassInput label="ARV per SF" type="number" prefix="$" suffix="/SF" {...register('arv_per_sf')} />
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                        <div className="flex flex-col">
                            <label
                                className="text-xs mb-1.5 font-body"
                                style={{ color: '#8A8A8A' }}
                            >
                                ARV Total
                            </label>
                            <div
                                className="py-2.5 font-mono text-[15px] text-right"
                                style={{
                                    color: '#C8A960',
                                    borderBottom: '1px dashed #E5E2DC',
                                }}
                            >
                                ${arvTotal.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}
                            </div>
                            <span
                                className="text-xs mt-1 font-body"
                                style={{ color: '#999999' }}
                            >
                                Home SF x ARV/SF
                            </span>
                        </div>
                        <GlassInput label="Closing Cost" type="number" suffix="%" {...register('closing_cost_percent')} />
                        <GlassInput label="Acquisition Fee" type="number" suffix="%" {...register('acquisition_fee_percent')} />
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <GlassInput label="Selling Cost" type="number" suffix="%" hint="Broker + closing costs" {...register('selling_cost_percent')} />
                    </div>
                </FormSection>

                {/* ── 5. BUDGET ── */}
                <FormSection number={5} title="Budget" onVisible={handleSectionVisible} errorCount={sectionErrors[5] || 0}>
                    <p className="text-xs font-body mb-4" style={{ color: '#8A8A8A' }}>
                        Enter each budget line item with cost and timing. Start/End months are relative to project start.
                    </p>

                    {/* Header row */}
                    <div className="hidden md:grid md:grid-cols-[1fr_120px_80px_80px_40px] gap-3 mb-2 px-1">
                        <span className="text-[10px] font-mono uppercase tracking-wider" style={{ color: '#999999' }}>Item Name</span>
                        <span className="text-[10px] font-mono uppercase tracking-wider text-right" style={{ color: '#999999' }}>Total $</span>
                        <span className="text-[10px] font-mono uppercase tracking-wider text-right" style={{ color: '#999999' }}>Start Mo</span>
                        <span className="text-[10px] font-mono uppercase tracking-wider text-right" style={{ color: '#999999' }}>End Mo</span>
                        <span />
                    </div>

                    <AnimatePresence>
                        {budgetFields.map((field, idx) => (
                            <motion.div
                                key={field.id}
                                initial={{ opacity: 0, y: 8 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: -8 }}
                                className="grid grid-cols-2 md:grid-cols-[1fr_120px_80px_80px_40px] gap-3 mb-3 items-end"
                            >
                                <GlassInput
                                    label="Item"
                                    className="md:!mb-0 col-span-2 md:col-span-1"
                                    {...register(`budget_items.${idx}.name` as const)}
                                    error={errors.budget_items?.[idx]?.name?.message}
                                />
                                <GlassInput
                                    label="Total"
                                    type="number"
                                    prefix="$"
                                    {...register(`budget_items.${idx}.total` as const)}
                                />
                                <GlassInput
                                    label="Start"
                                    type="number"
                                    {...register(`budget_items.${idx}.start_month` as const)}
                                />
                                <GlassInput
                                    label="End"
                                    type="number"
                                    {...register(`budget_items.${idx}.end_month` as const)}
                                />
                                <div className="flex items-center justify-center">
                                    <button
                                        type="button"
                                        onClick={() => removeBudget(idx)}
                                        className="p-1.5 rounded-lg transition-colors hover:bg-red-500/10"
                                        style={{ color: 'rgba(198,40,40,0.5)' }}
                                        aria-label={`Remove ${field.name || 'item'}`}
                                    >
                                        <Trash2 size={16} />
                                    </button>
                                </div>
                            </motion.div>
                        ))}
                    </AnimatePresence>

                    <div className="flex items-center justify-between mt-4 mb-6">
                        <button
                            type="button"
                            onClick={() =>
                                appendBudget({
                                    name: '',
                                    total: 0,
                                    start_month: 0,
                                    end_month: 0,
                                })
                            }
                            className="flex items-center gap-2 text-sm font-medium transition-colors"
                            style={{ color: '#c8a960' }}
                        >
                            <PlusCircle size={16} /> Add Line Item
                        </button>
                    </div>

                    {/* Total Budget */}
                    <div
                        className="flex items-center justify-between py-3 px-4 rounded-lg"
                        style={{
                            background: '#F8F7F4',
                            border: '1px solid #E5E2DC',
                        }}
                    >
                        <span
                            className="text-sm font-medium"
                            style={{ color: '#1A1A1A' }}
                        >
                            Total Budget
                        </span>
                        <span
                            className="font-mono text-lg font-semibold"
                            style={{ color: '#C8A960' }}
                        >
                            ${totalBudget.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}
                        </span>
                    </div>
                </FormSection>

                {/* ── 6. FINANCING ── */}
                <FormSection number={6} title="Financing" onVisible={handleSectionVisible} errorCount={sectionErrors[6] || 0}>
                    <div className="grid grid-cols-2 md:grid-cols-2 gap-6 mb-6">
                        <GlassInput label="LTC" type="number" suffix="%" {...register('ltc_percent')} />
                        <GlassInput label="LTV" type="number" suffix="%" {...register('ltv_percent')} />
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-2 gap-6 mb-6">
                        <GlassInput label="Interest Rate" type="number" suffix="%" {...register('interest_rate')} />
                        <GlassInput label="Loan Fees" type="number" suffix="%" {...register('loan_fees_percent')} />
                    </div>
                    <GlassToggle
                        label="Interest Only"
                        checked={ioToggle}
                        onChange={(v) => setValue('interest_only', v)}
                    />
                    {ioToggle && (
                        <p className="text-[11px] font-body mt-2 ml-1" style={{ color: '#C8A960' }}>
                            No principal payments during the hold period. Monthly payments cover interest only, with the full loan balance due at sale.
                        </p>
                    )}
                </FormSection>

                {/* ── 7. PARTNERSHIP ── */}
                <FormSection number={7} title="Partnership" onVisible={handleSectionVisible} errorCount={sectionErrors[7] || 0}>
                    <SubLabel>Sponsor (GP)</SubLabel>
                    <div className="grid grid-cols-2 gap-6 mb-6">
                        <GlassInput label="Contribution" type="number" suffix="%" {...register('sponsor_contribution_percent')} />
                        <GlassInput label="Ownership" type="number" suffix="%" {...register('sponsor_ownership_percent')} />
                    </div>
                    <SubLabel>Limited Partner (LP)</SubLabel>
                    <div className="grid grid-cols-2 gap-6">
                        <GlassInput label="Contribution" type="number" suffix="%" {...register('lp_contribution_percent')} />
                        <GlassInput label="Ownership" type="number" suffix="%" {...register('lp_ownership_percent')} />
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
