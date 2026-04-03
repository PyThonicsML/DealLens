'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion, AnimatePresence } from 'framer-motion'
import { Plus, X, RefreshCw, Loader2, Beaker } from 'lucide-react'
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
    const [creating, setCreating] = useState<string | null>(null)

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
                {!canAdd && (
                    <span className="text-xs font-body ml-1" style={{ color: '#ACACAC' }}>
                        All presets added
                    </span>
                )}
            </div>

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
                        {columns.map((col) => (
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
                                {!col.isBase && (
                                    <button
                                        onClick={() => deleteMutation.mutate(col.id)}
                                        className="flex items-center gap-1 mt-2 px-2 py-0.5 rounded text-[10px] font-body transition-all duration-150 hover:bg-red-50 cursor-pointer mx-auto"
                                        style={{ color: '#C62828', border: '1px solid rgba(198,40,40,0.15)' }}
                                    >
                                        <X size={10} /> Remove
                                    </button>
                                )}
                            </div>
                        ))}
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
