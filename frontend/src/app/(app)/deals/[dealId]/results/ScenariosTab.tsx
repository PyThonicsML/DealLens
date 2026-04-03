'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion, AnimatePresence } from 'framer-motion'
import { Plus, X, RefreshCw, Loader2, Beaker, Settings2, AlertTriangle, ArrowRight } from 'lucide-react'
import { useRouter } from 'next/navigation'
import { api } from '@/lib/api'
import { formatCurrency, formatPercent, formatMultiple } from '@/lib/formatters'
import { fadeInUp, GOLD } from '@/lib/motion'
import { GoldButton } from '@/components/ui/GoldButton'
import { toast } from 'sonner'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface Scenario {
    id: string
    deal_id: string
    name: string
    preset: string | null
    model_settings: Record<string, any>
    result_cache: Record<string, any> | null
    proforma_hash: string | null
    created_at: string
}

interface ScenariosTabProps {
    dealId: string
    deal: any
    calcResponse: any
}

// ---------------------------------------------------------------------------
// Preset definitions (mirrors backend scenario_presets.py)
// ---------------------------------------------------------------------------

const PRESETS = [
    {
        key: 'conservative_lender',
        label: 'Conservative Lender',
        subtitle: 'DSCR + Even Draws',
        settings: {
            debt_sizing_method: 'dscr',
            waterfall_structure: 'two_tier',
            exit_valuation: 'cap_rate',
            construction_draws: 'straight_line',
            rent_growth_model: 'blended',
            hold_period_months: 120,
        },
    },
    {
        key: 'aggressive_sponsor',
        label: 'Aggressive Sponsor',
        subtitle: 'Max LTV + S-Curve',
        settings: {
            debt_sizing_method: 'ltv',
            waterfall_structure: 'two_tier',
            exit_valuation: 'cap_rate',
            construction_draws: 's_curve',
            rent_growth_model: 'blended',
            hold_period_months: 120,
        },
    },
    {
        key: 'institutional_lp',
        label: 'Institutional LP',
        subtitle: 'DSCR + S-Curve',
        settings: {
            debt_sizing_method: 'dscr',
            waterfall_structure: 'two_tier',
            exit_valuation: 'cap_rate',
            construction_draws: 's_curve',
            rent_growth_model: 'blended',
            hold_period_months: 120,
        },
    },
]

// ---------------------------------------------------------------------------
// Toggle display labels
// ---------------------------------------------------------------------------

const TOGGLE_LABELS: Record<string, Record<string, string>> = {
    debt_sizing_method: { dscr: 'DSCR-constrained', ltv: 'Max LTV', min_both: 'Min(DSCR, LTV)' },
    construction_draws: { s_curve: 'S-curve draws', straight_line: 'Even monthly draws', custom: 'Custom draws' },
    waterfall_structure: { two_tier: '2-tier waterfall', one_tier: '1-tier', three_tier: '3-tier', custom: 'Custom' },
    exit_valuation: { cap_rate: 'Cap rate exit', price_per_unit: 'Price/unit exit', price_per_sf: 'Price/SF exit' },
    rent_growth_model: { blended: 'Blended growth', per_unit: 'Per-unit growth' },
}

// Engine defaults — matches backend ModelSettings defaults
const DEFAULT_SETTINGS: Record<string, string> = {
    debt_sizing_method: 'dscr',
    construction_draws: 's_curve',
    waterfall_structure: 'two_tier',
    exit_valuation: 'cap_rate',
    rent_growth_model: 'blended',
}

// Dropdown options for the Custom Scenario modal
const TOGGLE_OPTIONS: { key: string; label: string; options: { value: string; label: string }[] }[] = [
    {
        key: 'debt_sizing_method',
        label: 'Debt Sizing',
        options: [
            { value: 'dscr', label: 'DSCR-constrained' },
            { value: 'ltv', label: 'Max LTV' },
            { value: 'min_both', label: 'Min(DSCR, LTV)' },
        ],
    },
    {
        key: 'construction_draws',
        label: 'Construction Draws',
        options: [
            { value: 's_curve', label: 'S-curve draws' },
            { value: 'straight_line', label: 'Even monthly draws' },
        ],
    },
    {
        key: 'waterfall_structure',
        label: 'Waterfall Structure',
        options: [
            { value: 'two_tier', label: '2-tier waterfall' },
            { value: 'one_tier', label: '1-tier' },
            { value: 'three_tier', label: '3-tier' },
        ],
    },
    {
        key: 'exit_valuation',
        label: 'Exit Valuation',
        options: [
            { value: 'cap_rate', label: 'Cap rate exit' },
            { value: 'price_per_unit', label: 'Price/unit exit' },
            { value: 'price_per_sf', label: 'Price/SF exit' },
        ],
    },
    {
        key: 'rent_growth_model',
        label: 'Rent Growth Model',
        options: [
            { value: 'blended', label: 'Blended growth' },
            { value: 'per_unit', label: 'Per-unit growth' },
        ],
    },
    {
        key: 'hold_period_months',
        label: 'Hold Period',
        options: [
            { value: '60', label: '5 years (60 mo)' },
            { value: '84', label: '7 years (84 mo)' },
            { value: '120', label: '10 years (120 mo)' },
        ],
    },
]

function toggleLabel(key: string, value: string): string {
    return TOGGLE_LABELS[key]?.[value] || value
}

function getSettingValue(settings: Record<string, any> | null | undefined, key: string): string {
    return settings?.[key] || DEFAULT_SETTINGS[key] || 'default'
}

// ---------------------------------------------------------------------------
// Metric extraction (adapts to deal type)
// ---------------------------------------------------------------------------

interface MetricRow {
    label: string
    key: string
    format: 'percent' | 'currency' | 'multiple' | 'badge'
}

const GROUND_UP_METRICS: MetricRow[] = [
    { label: 'Project IRR', key: 'project_irr', format: 'percent' },
    { label: 'GP IRR', key: 'gp_irr', format: 'percent' },
    { label: 'LP IRR', key: 'lp_irr', format: 'percent' },
    { label: 'Project EM', key: 'project_em', format: 'multiple' },
    { label: 'GP EM', key: 'gp_em', format: 'multiple' },
    { label: 'LP EM', key: 'lp_em', format: 'multiple' },
    { label: 'Construction Loan', key: 'const_loan_total', format: 'currency' },
    { label: 'Total Budget', key: 'total_development_budget', format: 'currency' },
]

const REFINANCE_METRICS: MetricRow[] = [
    { label: 'NOI', key: 'pnl.noi', format: 'currency' },
    { label: 'Property Value', key: 'loan_sizing.property_value', format: 'currency' },
    { label: 'Loan Amount', key: 'loan_sizing.final_loan', format: 'currency' },
    { label: 'DSCR', key: 'loan_sizing.actual_dscr', format: 'multiple' },
]

const FIX_FLIP_METRICS: MetricRow[] = [
    { label: 'Net Profit', key: 'returns.net_project_profit', format: 'currency' },
    { label: 'Levered IRR', key: 'returns.levered_irr', format: 'percent' },
    { label: 'Equity Multiple', key: 'returns.equity_multiple', format: 'multiple' },
    { label: 'Loan Amount', key: 'financing.loan_amount', format: 'currency' },
]

function getMetricsForDealType(dealType: string): MetricRow[] {
    if (dealType === 'refinance') return REFINANCE_METRICS
    if (dealType === 'fix_and_flip' || dealType === 'fix_flip') return FIX_FLIP_METRICS
    return GROUND_UP_METRICS
}

function extractMetric(data: any, key: string): number | null {
    const parts = key.split('.')
    let val = data
    for (const p of parts) {
        if (val == null) return null
        val = val[p]
    }
    return typeof val === 'number' ? val : null
}

function formatMetric(val: number | null, format: string): string {
    if (val == null) return 'N/A'
    switch (format) {
        case 'percent':
            return formatPercent(val, true)
        case 'currency':
            return formatCurrency(Math.round(val))
        case 'multiple':
            return formatMultiple(val)
        default:
            return String(val)
    }
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function ScenariosTab({ dealId, deal, calcResponse }: ScenariosTabProps) {
    const queryClient = useQueryClient()
    const router = useRouter()
    const [creating, setCreating] = useState<string | null>(null)
    const [confirmApplyId, setConfirmApplyId] = useState<string | null>(null)
    const [customModalOpen, setCustomModalOpen] = useState(false)
    const [customSettings, setCustomSettings] = useState<Record<string, string>>(() => ({ ...DEFAULT_SETTINGS, hold_period_months: '120' }))
    const [customName, setCustomName] = useState('')

    const dealType = deal?.proforma_data?.deal_type || 'ground_up'
    const metrics = getMetricsForDealType(dealType)
    const baseData = calcResponse?.data

    // Fetch scenarios
    const { data: scenarios = [], isLoading } = useQuery<Scenario[]>({
        queryKey: ['dealScenarios', dealId],
        queryFn: () => api.get(`/api/v1/deals/${dealId}/scenarios`),
    })

    // Create scenario
    const createMutation = useMutation({
        mutationFn: (body: { name: string; preset: string; model_settings: Record<string, any> }) =>
            api.post(`/api/v1/deals/${dealId}/scenarios`, body),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['dealScenarios', dealId] })
            setCreating(null)
            toast.success('Scenario created')
        },
        onError: (err: any) => {
            setCreating(null)
            toast.error(err?.detail || 'Failed to create scenario')
        },
    })

    // Current proforma hash from base calculation
    const baseProformaHash: string | null = calcResponse?.proforma_hash ?? null

    // Recalculate scenario
    const recalcMutation = useMutation({
        mutationFn: (scenarioId: string) =>
            api.post(`/api/v1/deals/${dealId}/scenarios/${scenarioId}/recalculate`, {}),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['dealScenarios', dealId] })
            toast.success('Scenario recalculated')
        },
        onError: () => toast.error('Failed to recalculate scenario'),
    })

    // Apply scenario settings to deal
    const applyMutation = useMutation({
        mutationFn: (settings: Record<string, any>) =>
            api.patch(`/api/v1/deals/${dealId}/model-settings`, settings),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['deal', dealId] })
            queryClient.invalidateQueries({ queryKey: ['dealCalc', dealId] })
            setConfirmApplyId(null)
            toast.success('Model settings applied — recalculating...')
            // Redirect to results tab by reloading the page (triggers /calculate)
            router.push(`/deals/${dealId}/results`)
        },
        onError: () => {
            setConfirmApplyId(null)
            toast.error('Failed to apply settings')
        },
    })

    // Delete scenario
    const deleteMutation = useMutation({
        mutationFn: (scenarioId: string) =>
            api.delete(`/api/v1/deals/${dealId}/scenarios/${scenarioId}`),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['dealScenarios', dealId] })
            toast.success('Scenario removed')
        },
        onError: () => toast.error('Failed to delete scenario'),
    })

    const handleAddPreset = (preset: typeof PRESETS[0]) => {
        if (scenarios.length >= 3) {
            toast.error('Maximum 3 comparison scenarios per deal')
            return
        }
        setCreating(preset.key)
        createMutation.mutate({
            name: preset.label,
            preset: preset.key,
            model_settings: preset.settings,
        })
    }

    const handleCustomSubmit = () => {
        if (scenarios.length >= 3) {
            toast.error('Maximum 3 comparison scenarios per deal')
            return
        }
        const name = customName.trim() || 'Custom Scenario'
        const settings: Record<string, any> = {
            ...customSettings,
            hold_period_months: parseInt(customSettings.hold_period_months, 10),
        }
        setCreating('custom')
        setCustomModalOpen(false)
        createMutation.mutate({
            name,
            preset: 'custom',
            model_settings: settings,
        })
        setCustomName('')
        setCustomSettings({ ...DEFAULT_SETTINGS, hold_period_months: '120' })
    }

    const canAdd = scenarios.length < 3

    // Columns: base case + scenarios
    const columns = [
        { name: 'Base Case', subtitle: 'Your original run', data: baseData, settings: deal?.proforma_data?.model_settings || {}, isBase: true, id: 'base' },
        ...scenarios.map((s) => ({
            name: s.name,
            subtitle: s.preset ? PRESETS.find(p => p.key === s.preset)?.subtitle || '' : 'Custom',
            data: s.result_cache,
            settings: s.model_settings,
            isBase: false,
            id: s.id,
        })),
    ]

    // Find which toggles differ
    const diffKeys = Object.keys(TOGGLE_LABELS).filter((key) => {
        const vals = columns.map((c) => getSettingValue(c.settings, key))
        return new Set(vals).size > 1
    })

    return (
        <motion.div
            variants={fadeInUp('restrained')}
            initial="hidden"
            animate="visible"
            className="pb-16 space-y-6"
        >
            {/* HEADER */}
            <div>
                <h2 className="font-display text-2xl" style={{ color: '#1A1A1A' }}>
                    Scenario Comparison
                </h2>
                <p className="text-sm font-body mt-1" style={{ color: '#6B6B6B' }}>
                    Compare your deal under different methodology assumptions. Select up to 3 presets below to see how results change with different debt sizing, draw schedules, and other toggles.
                </p>
            </div>

            {/* PRESET PILLS — always visible */}
            <div className="flex items-center gap-3 flex-wrap">
                <span className="text-xs font-body font-medium uppercase tracking-wider" style={{ color: '#6B6B6B' }}>
                    Add scenario:
                </span>
                {PRESETS.map((preset) => {
                    const alreadyAdded = scenarios.some((s) => s.preset === preset.key)
                    const isCreating = creating === preset.key
                    const isMaxed = !canAdd && !alreadyAdded
                    return (
                        <button
                            key={preset.key}
                            onClick={() => handleAddPreset(preset)}
                            disabled={alreadyAdded || isCreating || isMaxed || createMutation.isPending}
                            className="px-4 py-2 rounded-full text-sm font-body font-medium transition-all duration-200 cursor-pointer disabled:cursor-not-allowed"
                            style={
                                alreadyAdded
                                    ? {
                                        background: 'rgba(200,169,96,0.15)',
                                        border: '1.5px solid #c8a960',
                                        color: '#1A1A1A',
                                    }
                                    : isMaxed
                                    ? {
                                        background: '#F4F2ED',
                                        border: '1.5px solid #E5E2DC',
                                        color: '#ACACAC',
                                    }
                                    : {
                                        background: '#FFFFFF',
                                        border: '1.5px solid #D5D2CC',
                                        color: '#1A1A1A',
                                    }
                            }
                        >
                            {isCreating ? (
                                <span className="flex items-center gap-2">
                                    <Loader2 size={14} className="animate-spin" />
                                    Running engine...
                                </span>
                            ) : alreadyAdded ? (
                                <span className="flex items-center gap-1.5">
                                    <span style={{ color: '#c8a960' }}>&#10003;</span> {preset.label}
                                </span>
                            ) : (
                                <span className="flex items-center gap-1.5">
                                    <Plus size={14} /> {preset.label}
                                </span>
                            )}
                        </button>
                    )
                })}
                {/* Custom pill */}
                <button
                    onClick={() => setCustomModalOpen(true)}
                    disabled={!canAdd || createMutation.isPending}
                    className="px-4 py-2 rounded-full text-sm font-body font-medium transition-all duration-200 cursor-pointer disabled:cursor-not-allowed"
                    style={
                        !canAdd
                            ? { background: '#F4F2ED', border: '1.5px solid #E5E2DC', color: '#ACACAC' }
                            : { background: '#FFFFFF', border: '1.5px dashed #c8a960', color: '#c8a960' }
                    }
                >
                    <span className="flex items-center gap-1.5">
                        <Settings2 size={14} /> Custom
                    </span>
                </button>

                {creating === 'custom' && (
                    <span className="flex items-center gap-2 text-sm font-body" style={{ color: '#8A8A8A' }}>
                        <Loader2 size={14} className="animate-spin" />
                        Running custom scenario...
                    </span>
                )}

                {!canAdd && (
                    <span className="text-xs font-body ml-1" style={{ color: '#ACACAC' }}>
                        Max 3 scenarios
                    </span>
                )}
            </div>

            {/* CUSTOM SCENARIO MODAL */}
            <AnimatePresence>
                {customModalOpen && (
                    <motion.div
                        className="fixed inset-0 z-50 flex items-center justify-center"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                    >
                        {/* Backdrop */}
                        <div
                            className="absolute inset-0 bg-black/30 backdrop-blur-sm"
                            onClick={() => setCustomModalOpen(false)}
                        />

                        {/* Modal */}
                        <motion.div
                            className="relative w-full max-w-lg rounded-2xl border shadow-xl p-6"
                            style={{ background: '#FFFFFF', borderColor: '#E5E2DC' }}
                            initial={{ opacity: 0, scale: 0.95, y: 20 }}
                            animate={{ opacity: 1, scale: 1, y: 0 }}
                            exit={{ opacity: 0, scale: 0.95, y: 20 }}
                            transition={{ duration: 0.2 }}
                        >
                            <div className="flex items-center justify-between mb-5">
                                <h3 className="font-display text-lg" style={{ color: '#1A1A1A' }}>
                                    Custom Scenario
                                </h3>
                                <button
                                    onClick={() => setCustomModalOpen(false)}
                                    className="p-1 rounded-lg hover:bg-gray-100 transition cursor-pointer"
                                >
                                    <X size={18} style={{ color: '#8A8A8A' }} />
                                </button>
                            </div>

                            {/* Scenario name */}
                            <div className="mb-4">
                                <label className="block text-xs font-body font-medium uppercase tracking-wider mb-1.5" style={{ color: '#6B6B6B' }}>
                                    Scenario Name
                                </label>
                                <input
                                    type="text"
                                    value={customName}
                                    onChange={(e) => setCustomName(e.target.value)}
                                    placeholder="Custom Scenario"
                                    maxLength={100}
                                    className="w-full px-3 py-2 rounded-lg border text-sm font-body focus:outline-none focus:ring-2 focus:ring-[#c8a960]/30"
                                    style={{ borderColor: '#E5E2DC', color: '#1A1A1A' }}
                                />
                            </div>

                            {/* 6 toggle dropdowns */}
                            <div className="space-y-3 mb-6">
                                {TOGGLE_OPTIONS.map((toggle) => (
                                    <div key={toggle.key}>
                                        <label className="block text-xs font-body font-medium uppercase tracking-wider mb-1" style={{ color: '#6B6B6B' }}>
                                            {toggle.label}
                                        </label>
                                        <select
                                            value={customSettings[toggle.key]}
                                            onChange={(e) => setCustomSettings((prev) => ({ ...prev, [toggle.key]: e.target.value }))}
                                            className="w-full px-3 py-2 rounded-lg border text-sm font-body bg-white focus:outline-none focus:ring-2 focus:ring-[#c8a960]/30 cursor-pointer"
                                            style={{ borderColor: '#E5E2DC', color: '#1A1A1A' }}
                                        >
                                            {toggle.options.map((opt) => (
                                                <option key={opt.value} value={opt.value}>
                                                    {opt.label}
                                                </option>
                                            ))}
                                        </select>
                                    </div>
                                ))}
                            </div>

                            {/* Actions */}
                            <div className="flex justify-end gap-3">
                                <button
                                    onClick={() => setCustomModalOpen(false)}
                                    className="px-4 py-2 rounded-lg text-sm font-body font-medium transition cursor-pointer hover:bg-gray-50"
                                    style={{ color: '#6B6B6B', border: '1px solid #E5E2DC' }}
                                >
                                    Cancel
                                </button>
                                <button
                                    onClick={handleCustomSubmit}
                                    className="px-5 py-2 rounded-lg text-sm font-body font-semibold text-white transition cursor-pointer"
                                    style={{ background: '#c8a960' }}
                                >
                                    Run Scenario
                                </button>
                            </div>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* APPLY CONFIRMATION DIALOG */}
            <AnimatePresence>
                {confirmApplyId && (() => {
                    const scenario = scenarios.find((s) => s.id === confirmApplyId)
                    if (!scenario) return null
                    return (
                        <motion.div
                            className="fixed inset-0 z-50 flex items-center justify-center"
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                        >
                            <div
                                className="absolute inset-0 bg-black/30 backdrop-blur-sm"
                                onClick={() => setConfirmApplyId(null)}
                            />
                            <motion.div
                                className="relative w-full max-w-sm rounded-2xl border shadow-xl p-6"
                                style={{ background: '#FFFFFF', borderColor: '#E5E2DC' }}
                                initial={{ opacity: 0, scale: 0.95, y: 20 }}
                                animate={{ opacity: 1, scale: 1, y: 0 }}
                                exit={{ opacity: 0, scale: 0.95, y: 20 }}
                                transition={{ duration: 0.2 }}
                            >
                                <h3 className="font-display text-lg mb-2" style={{ color: '#1A1A1A' }}>
                                    Apply "{scenario.name}" to Deal?
                                </h3>
                                <p className="text-sm font-body mb-5" style={{ color: '#6B6B6B' }}>
                                    This will overwrite your deal&apos;s model settings with this scenario&apos;s methodology toggles and recalculate your results.
                                </p>
                                <div className="flex justify-end gap-3">
                                    <button
                                        onClick={() => setConfirmApplyId(null)}
                                        className="px-4 py-2 rounded-lg text-sm font-body font-medium transition cursor-pointer hover:bg-gray-50"
                                        style={{ color: '#6B6B6B', border: '1px solid #E5E2DC' }}
                                    >
                                        Cancel
                                    </button>
                                    <button
                                        onClick={() => applyMutation.mutate(scenario.model_settings)}
                                        disabled={applyMutation.isPending}
                                        className="px-5 py-2 rounded-lg text-sm font-body font-semibold text-white transition cursor-pointer disabled:opacity-50"
                                        style={{ background: '#c8a960' }}
                                    >
                                        {applyMutation.isPending ? (
                                            <span className="flex items-center gap-2">
                                                <Loader2 size={14} className="animate-spin" /> Applying...
                                            </span>
                                        ) : (
                                            'Apply & Recalculate'
                                        )}
                                    </button>
                                </div>
                            </motion.div>
                        </motion.div>
                    )
                })()}
            </AnimatePresence>

            {/* COMPARISON TABLE */}
            {!baseData && !isLoading && (
                <div className="text-center py-12" style={{ color: '#8A8A8A' }}>
                    <Beaker size={32} className="mx-auto mb-3 opacity-40" />
                    <p className="font-body text-sm">Run a calculation first to see scenario comparisons.</p>
                </div>
            )}

            {baseData && (
                <div
                    className="rounded-xl border overflow-hidden"
                    style={{ borderColor: '#E5E2DC', background: '#FFFFFF' }}
                >
                    {/* Column headers */}
                    <div
                        className="grid items-end border-b"
                        style={{
                            gridTemplateColumns: `180px repeat(${columns.length}, 1fr)`,
                            borderColor: '#E5E2DC',
                        }}
                    >
                        <div className="p-4">
                            <span className="text-xs font-body uppercase tracking-wider" style={{ color: '#8A8A8A' }}>
                                Metric
                            </span>
                        </div>
                        {columns.map((col) => {
                            const scenario = !col.isBase ? scenarios.find((s) => s.id === col.id) : null
                            const isStale = scenario && baseProformaHash && scenario.proforma_hash !== baseProformaHash
                            return (
                                <div
                                    key={col.id}
                                    className="p-4 text-center"
                                    style={{
                                        background: col.isBase ? '#FAFAF8' : '#FFFFFF',
                                        borderLeft: '1px solid #E5E2DC',
                                    }}
                                >
                                    <div className="font-body text-sm font-semibold" style={{ color: '#1A1A1A' }}>
                                        {col.name}
                                    </div>
                                    <div className="text-[11px] font-body mt-0.5" style={{ color: '#8A8A8A' }}>
                                        {col.subtitle}
                                    </div>
                                    {isStale && (
                                        <div className="mt-1.5 flex flex-col items-center gap-1">
                                            <span
                                                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-body font-semibold"
                                                style={{ background: 'rgba(217,119,6,0.1)', color: '#B45309' }}
                                            >
                                                <AlertTriangle size={10} /> Outdated
                                            </span>
                                            <button
                                                onClick={() => recalcMutation.mutate(col.id)}
                                                disabled={recalcMutation.isPending}
                                                className="flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-body font-medium transition-all duration-150 hover:bg-amber-50 cursor-pointer disabled:opacity-50"
                                                style={{ color: '#B45309', border: '1px solid rgba(180,83,9,0.2)' }}
                                            >
                                                {recalcMutation.isPending ? (
                                                    <Loader2 size={10} className="animate-spin" />
                                                ) : (
                                                    <RefreshCw size={10} />
                                                )}
                                                Recalculate
                                            </button>
                                        </div>
                                    )}
                                    {!col.isBase && (
                                        <div className="flex items-center justify-center gap-2 mt-2">
                                            <button
                                                onClick={() => setConfirmApplyId(col.id)}
                                                className="flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-body font-medium transition-all duration-150 hover:bg-amber-50 cursor-pointer"
                                                style={{ color: '#92702A', border: '1px solid rgba(200,169,96,0.3)' }}
                                            >
                                                <ArrowRight size={10} /> Apply to Deal
                                            </button>
                                            <button
                                                onClick={() => deleteMutation.mutate(col.id)}
                                                className="flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-body transition-all duration-150 hover:bg-red-50 cursor-pointer"
                                                style={{ color: '#C62828', border: '1px solid rgba(198,40,40,0.15)' }}
                                            >
                                                <X size={10} /> Remove
                                            </button>
                                        </div>
                                    )}
                                </div>
                            )
                        })}
                    </div>

                    {/* Metric rows */}
                    {metrics.map((metric, idx) => (
                        <div
                            key={metric.key}
                            className="grid items-center border-b last:border-b-0"
                            style={{
                                gridTemplateColumns: `180px repeat(${columns.length}, 1fr)`,
                                borderColor: '#F0EDE6',
                                background: idx % 2 === 0 ? '#FFFFFF' : '#FAFAF8',
                            }}
                        >
                            <div className="p-4">
                                <span className="text-sm font-body" style={{ color: '#6B6B6B' }}>
                                    {metric.label}
                                </span>
                            </div>
                            {columns.map((col) => {
                                const val = col.data ? extractMetric(col.data, metric.key) : null
                                return (
                                    <div
                                        key={col.id}
                                        className="p-4 text-center"
                                        style={{ borderLeft: '1px solid #F0EDE6' }}
                                    >
                                        <span
                                            className="text-sm font-mono font-medium"
                                            style={{ color: val != null ? '#1A1A1A' : '#C62828' }}
                                        >
                                            {formatMetric(val, metric.format)}
                                        </span>
                                    </div>
                                )
                            })}
                        </div>
                    ))}
                </div>
            )}

            {/* METHODOLOGY DIFFERENCES */}
            {columns.length > 1 && diffKeys.length > 0 && (
                <div
                    className="rounded-xl border p-5"
                    style={{ borderColor: '#E5E2DC', background: '#FAFAF8' }}
                >
                    <h3 className="text-xs font-body uppercase tracking-wider mb-4" style={{ color: '#8A8A8A' }}>
                        Methodology Differences
                    </h3>
                    <div
                        className="grid gap-4"
                        style={{ gridTemplateColumns: `repeat(${columns.length}, 1fr)` }}
                    >
                        {columns.map((col) => (
                            <div key={col.id}>
                                <div className="text-sm font-body font-semibold mb-2" style={{ color: col.isBase ? '#1A1A1A' : '#c8a960' }}>
                                    {col.name}
                                </div>
                                <ul className="space-y-1">
                                    {diffKeys.map((key) => (
                                        <li key={key} className="text-xs font-body" style={{ color: '#6B6B6B' }}>
                                            {toggleLabel(key, getSettingValue(col.settings, key))}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* EMPTY STATE */}
            {baseData && scenarios.length === 0 && (
                <div
                    className="text-center py-10 rounded-xl border-2 border-dashed"
                    style={{ borderColor: '#E5E2DC' }}
                >
                    <Beaker size={28} className="mx-auto mb-3" style={{ color: '#c8a960', opacity: 0.6 }} />
                    <p className="font-body text-sm font-medium" style={{ color: '#1A1A1A' }}>
                        No scenarios yet
                    </p>
                    <p className="font-body text-xs mt-1" style={{ color: '#8A8A8A' }}>
                        Click a preset button above to run your deal with different methodology settings and compare results side by side.
                    </p>
                </div>
            )}
        </motion.div>
    )
}
