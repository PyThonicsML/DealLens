'use client'

import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { Loader2 } from 'lucide-react'
import { api } from '@/lib/api'
import { fadeInUp } from '@/lib/motion'
import { GoldButton } from '@/components/ui/GoldButton'
import { toast } from 'sonner'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface RiskAnalysisTabProps {
    dealId: string
    deal: any
}

interface PercentileStats {
    p5: number
    p25: number
    median: number
    p75: number
    p95: number
}

interface HistogramBin {
    bin_start: number
    bin_end: number
    count: number
}

interface MonteCarloResponse {
    simulations_run: number
    irr: PercentileStats
    equity_multiple: PercentileStats
    probability_above_target: number
    target_irr: number
    most_sensitive_variable: string
    sensitivity_delta: number
    histogram: HistogramBin[]
}

// ---------------------------------------------------------------------------
// Assumption range config
// ---------------------------------------------------------------------------

interface RangeConfig {
    key: string
    label: string
    defaultMin: number
    defaultMax: number
    step: number
    toDisplay: (v: number) => string
    fromDisplay: (v: string) => number
}

const RANGE_CONFIGS: RangeConfig[] = [
    {
        key: 'exit_cap_rate',
        label: 'Exit cap rate',
        defaultMin: 0.045,
        defaultMax: 0.065,
        step: 0.005,
        toDisplay: (v) => (v * 100).toFixed(1),
        fromDisplay: (v) => parseFloat(v) / 100,
    },
    {
        key: 'vacancy_rate',
        label: 'Vacancy rate',
        defaultMin: 0.03,
        defaultMax: 0.08,
        step: 0.01,
        toDisplay: (v) => (v * 100).toFixed(0),
        fromDisplay: (v) => parseFloat(v) / 100,
    },
    {
        key: 'interest_rate',
        label: 'Interest rate',
        defaultMin: 0.06,
        defaultMax: 0.085,
        step: 0.005,
        toDisplay: (v) => (v * 100).toFixed(1),
        fromDisplay: (v) => parseFloat(v) / 100,
    },
    {
        key: 'rent_growth',
        label: 'Rent growth',
        defaultMin: 0.01,
        defaultMax: 0.04,
        step: 0.005,
        toDisplay: (v) => (v * 100).toFixed(0),
        fromDisplay: (v) => parseFloat(v) / 100,
    },
    {
        key: 'cost_overrun',
        label: 'Construction cost overrun',
        defaultMin: 0.0,
        defaultMax: 0.15,
        step: 0.01,
        toDisplay: (v) => (v * 100).toFixed(0),
        fromDisplay: (v) => parseFloat(v) / 100,
    },
    {
        key: 'opex_growth',
        label: 'OpEx growth',
        defaultMin: 0.02,
        defaultMax: 0.05,
        step: 0.005,
        toDisplay: (v) => (v * 100).toFixed(0),
        fromDisplay: (v) => parseFloat(v) / 100,
    },
]

// ---------------------------------------------------------------------------
// Ranges allowed per deal type
// ---------------------------------------------------------------------------

const RANGES_BY_DEAL_TYPE: Record<string, Set<string>> = {
    ground_up: new Set(['exit_cap_rate', 'vacancy_rate', 'interest_rate', 'rent_growth', 'cost_overrun', 'opex_growth']),
    value_add: new Set(['exit_cap_rate', 'vacancy_rate', 'interest_rate', 'rent_growth', 'cost_overrun', 'opex_growth']),
    refinance: new Set(['exit_cap_rate', 'vacancy_rate', 'interest_rate', 'rent_growth', 'opex_growth']),
    fix_and_flip: new Set(['interest_rate', 'cost_overrun', 'rent_growth']),
    fix_flip: new Set(['interest_rate', 'cost_overrun', 'rent_growth']),
}

// Per-deal-type label overrides for fix-flip
const LABEL_OVERRIDES: Record<string, Record<string, string>> = {
    fix_and_flip: { rent_growth: 'ARV growth', cost_overrun: 'Renovation cost overrun' },
    fix_flip: { rent_growth: 'ARV growth', cost_overrun: 'Renovation cost overrun' },
}

function getRangesForDealType(dealType: string): RangeConfig[] {
    const allowed = RANGES_BY_DEAL_TYPE[dealType] || RANGES_BY_DEAL_TYPE.ground_up
    const overrides = LABEL_OVERRIDES[dealType] || {}
    return RANGE_CONFIGS
        .filter((cfg) => allowed.has(cfg.key))
        .map((cfg) => overrides[cfg.key] ? { ...cfg, label: overrides[cfg.key] } : cfg)
}

// ---------------------------------------------------------------------------
// Sensitivity variable display names
// ---------------------------------------------------------------------------

const VARIABLE_LABELS: Record<string, string> = {
    exit_cap_rate: 'Exit cap rate',
    vacancy_rate: 'Vacancy rate',
    interest_rate: 'Interest rate',
    rent_growth: 'Rent growth',
    cost_overrun: 'Cost overrun',
    opex_growth: 'OpEx growth',
}

// ---------------------------------------------------------------------------
// Extract base values from deal proforma per deal type
// ---------------------------------------------------------------------------

const SPREAD: Record<string, number> = {
    exit_cap_rate: 0.01,
    vacancy_rate: 0.025,
    interest_rate: 0.0125,
    rent_growth: 0.015,
    cost_overrun: 0,       // always 0% to 15%
    opex_growth: 0.015,
}

function extractBaseValues(deal: any): Record<string, number | null> {
    const proforma = deal?.proforma_data
    if (!proforma) return {}

    const dealType = proforma.deal_type || 'ground_up'
    const db = proforma.dashboard || {}
    const refi = proforma.refinance || {}
    const ff = proforma.fix_and_flip || {}

    if (dealType === 'ground_up' || dealType === 'value_add') {
        return {
            exit_cap_rate: db.exit_cap_rate ?? null,
            vacancy_rate: db.vacancy_rate ?? null,
            interest_rate: db.construction_debt?.interest_rate ?? db.permanent_debt?.interest_rate ?? null,
            rent_growth: db.rent_growth_rate ?? null,
            cost_overrun: null, // no base value
            opex_growth: db.opex_growth_rate ?? null,
        }
    }

    if (dealType === 'refinance') {
        return {
            exit_cap_rate: refi.loan_assumptions?.cap_rate ?? null,
            vacancy_rate: refi.residential_vacancy_rate ?? null,
            interest_rate: refi.loan_assumptions?.interest_rate ?? null,
            rent_growth: refi.growth_rates?.residential_rent_growth?.[0] ?? null,
            opex_growth: refi.growth_rates?.expense_inflation?.[0] ?? null,
        }
    }

    if (dealType === 'fix_and_flip' || dealType === 'fix_flip') {
        return {
            interest_rate: ff.financing?.interest_rate ?? null,
            rent_growth: 0.03, // ARV growth — no direct base value, use 3% default
            cost_overrun: null, // no base value
        }
    }

    return {}
}

function buildSmartDefaults(
    visibleRanges: RangeConfig[],
    baseValues: Record<string, number | null>,
): Record<string, { min: number; max: number }> {
    const result: Record<string, { min: number; max: number }> = {}
    for (const cfg of visibleRanges) {
        const base = baseValues[cfg.key]
        if (base != null && cfg.key !== 'cost_overrun') {
            const spread = SPREAD[cfg.key] || 0.01
            result[cfg.key] = {
                min: Math.max(0, Math.round((base - spread) * 10000) / 10000),
                max: Math.round((base + spread) * 10000) / 10000,
            }
        } else {
            // Fallback to hardcoded defaults (cost_overrun or missing data)
            result[cfg.key] = { min: cfg.defaultMin, max: cfg.defaultMax }
        }
    }
    return result
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function RiskAnalysisTab({ dealId, deal }: RiskAnalysisTabProps) {
    const dealType = deal?.proforma_data?.deal_type || 'ground_up'
    return <MonteCarloPanel dealId={dealId} dealType={dealType} deal={deal} />
}

function MonteCarloPanel({ dealId, dealType, deal }: { dealId: string; dealType: string; deal: any }) {
    const visibleRanges = getRangesForDealType(dealType)
    const baseValues = extractBaseValues(deal)

    const [ranges, setRanges] = useState<Record<string, { min: number; max: number }>>(() =>
        buildSmartDefaults(visibleRanges, baseValues)
    )
    const [targetIrr, setTargetIrr] = useState(0.08)
    const [results, setResults] = useState<MonteCarloResponse | null>(null)

    const mutation = useMutation({
        mutationFn: () =>
            api.post(`/api/v1/deals/${dealId}/monte-carlo`, {
                simulations: 1000,
                ranges,
                target_irr: targetIrr,
            }),
        onSuccess: (data: MonteCarloResponse) => {
            setResults(data)
            toast.success(`${data.simulations_run} simulations complete`)
        },
        onError: (err: any) => {
            toast.error(err?.message || 'Simulation failed')
        },
    })

    const updateRange = (key: string, field: 'min' | 'max', displayValue: string) => {
        const cfg = RANGE_CONFIGS.find((c) => c.key === key)
        if (!cfg) return
        const val = cfg.fromDisplay(displayValue)
        if (isNaN(val)) return
        setRanges((prev) => ({
            ...prev,
            [key]: { ...prev[key], [field]: val },
        }))
    }

    return (
        <motion.div
            variants={fadeInUp('restrained')}
            initial="hidden"
            animate="visible"
            className="pb-16 space-y-8"
        >
            {/* HEADER */}
            <div>
                <h2 className="font-display text-2xl" style={{ color: '#1A1A1A' }}>
                    Monte Carlo Simulation
                </h2>
                <p className="text-sm font-body mt-1" style={{ color: '#6B6B6B' }}>
                    1,000 simulations across your assumption ranges. See the probability of hitting your target returns.
                </p>
            </div>

            {/* ASSUMPTION RANGES */}
            <div
                className="rounded-xl border p-6"
                style={{ borderColor: '#E5E2DC', background: '#FFFFFF' }}
            >
                <h3
                    className="text-xs font-body font-medium uppercase tracking-wider mb-5"
                    style={{ color: '#8A8A8A' }}
                >
                    Assumption Ranges
                </h3>

                <div className="grid grid-cols-3 gap-x-8 gap-y-5">
                    {visibleRanges.map((cfg) => (
                        <div key={cfg.key}>
                            <label
                                className="block text-sm font-body font-medium mb-2"
                                style={{ color: '#1A1A1A' }}
                            >
                                {cfg.label}
                            </label>
                            <div className="flex items-center gap-2">
                                <input
                                    type="number"
                                    step={cfg.step * 100}
                                    value={cfg.toDisplay(ranges[cfg.key].min)}
                                    onChange={(e) => updateRange(cfg.key, 'min', e.target.value)}
                                    className="w-20 px-2.5 py-1.5 rounded-lg border text-sm font-mono text-center focus:outline-none focus:ring-2 focus:ring-[#c8a960]/30"
                                    style={{ borderColor: '#E5E2DC', color: '#1A1A1A', background: '#FAFAF8' }}
                                />
                                <span className="text-xs font-body" style={{ color: '#8A8A8A' }}>
                                    to
                                </span>
                                <input
                                    type="number"
                                    step={cfg.step * 100}
                                    value={cfg.toDisplay(ranges[cfg.key].max)}
                                    onChange={(e) => updateRange(cfg.key, 'max', e.target.value)}
                                    className="w-20 px-2.5 py-1.5 rounded-lg border text-sm font-mono text-center focus:outline-none focus:ring-2 focus:ring-[#c8a960]/30"
                                    style={{ borderColor: '#E5E2DC', color: '#1A1A1A', background: '#FAFAF8' }}
                                />
                                <span className="text-xs font-body" style={{ color: '#ACACAC' }}>%</span>
                            </div>
                        </div>
                    ))}
                </div>

                {/* Target IRR */}
                <div className="mt-5 pt-4 border-t" style={{ borderColor: '#F0EDE6' }}>
                    <div className="flex items-center gap-3">
                        <label className="text-sm font-body font-medium" style={{ color: '#1A1A1A' }}>
                            Target IRR
                        </label>
                        <input
                            type="number"
                            step={0.5}
                            value={(targetIrr * 100).toFixed(0)}
                            onChange={(e) => {
                                const v = parseFloat(e.target.value) / 100
                                if (!isNaN(v)) setTargetIrr(v)
                            }}
                            className="w-20 px-2.5 py-1.5 rounded-lg border text-sm font-mono text-center focus:outline-none focus:ring-2 focus:ring-[#c8a960]/30"
                            style={{ borderColor: '#E5E2DC', color: '#1A1A1A', background: '#FAFAF8' }}
                        />
                        <span className="text-xs font-body" style={{ color: '#ACACAC' }}>%</span>
                    </div>
                </div>

                {/* Run button */}
                <div className="mt-6 flex items-center gap-4">
                    <GoldButton
                        onClick={() => mutation.mutate()}
                        loading={mutation.isPending}
                        disabled={mutation.isPending}
                    >
                        {mutation.isPending ? 'Running simulations...' : 'Run 1,000 simulations'}
                    </GoldButton>
                    <span className="text-xs font-body" style={{ color: '#ACACAC' }}>
                        Takes ~3 seconds
                    </span>
                </div>
            </div>

            {/* LOADING STATE */}
            {mutation.isPending && (
                <div className="text-center py-10">
                    <Loader2 size={28} className="mx-auto mb-3 animate-spin" style={{ color: '#c8a960' }} />
                    <p className="font-body text-sm" style={{ color: '#8A8A8A' }}>
                        Running simulations...
                    </p>
                </div>
            )}

            {/* RESULTS */}
            {results && !mutation.isPending && (
                <motion.div
                    variants={fadeInUp('restrained')}
                    initial="hidden"
                    animate="visible"
                    className="space-y-8"
                >
                    {/* 4 METRIC CARDS */}
                    <div className="grid grid-cols-4 gap-4">
                        <StatCard
                            label={`Probability IRR > ${(results.target_irr * 100).toFixed(0)}%`}
                            value={`${(results.probability_above_target * 100).toFixed(0)}%`}
                            color={results.probability_above_target >= 0.5 ? '#16A34A' : '#DC2626'}
                        />
                        <StatCard
                            label="Median IRR"
                            value={`${(results.irr.median * 100).toFixed(1)}%`}
                            color={results.irr.median >= results.target_irr ? '#16A34A' : '#DC2626'}
                        />
                        <StatCard
                            label="Worst case (5th %ile)"
                            value={`${(results.irr.p5 * 100).toFixed(1)}%`}
                            color={results.irr.p5 >= 0 ? '#16A34A' : '#DC2626'}
                        />
                        <StatCard
                            label="Best case (95th %ile)"
                            value={`${(results.irr.p95 * 100).toFixed(1)}%`}
                            color="#16A34A"
                        />
                    </div>

                    {/* HISTOGRAM */}
                    <div
                        className="rounded-xl border p-6"
                        style={{ borderColor: '#E5E2DC', background: '#FFFFFF' }}
                    >
                        <h3
                            className="text-xs font-body font-medium uppercase tracking-wider mb-4"
                            style={{ color: '#8A8A8A' }}
                        >
                            IRR Distribution ({results.simulations_run.toLocaleString()} runs)
                        </h3>
                        <div style={{ width: '100%', height: 300 }}>
                            <ResponsiveContainer>
                                <BarChart
                                    data={results.histogram.map((bin) => ({
                                        label: `${(bin.bin_start * 100).toFixed(0)}%`,
                                        count: bin.count,
                                        aboveTarget: bin.bin_start >= results.target_irr,
                                    }))}
                                    margin={{ top: 8, right: 4, left: 4, bottom: 0 }}
                                >
                                    <XAxis
                                        dataKey="label"
                                        tick={{ fontSize: 11, fill: '#8A8A8A', fontFamily: 'var(--font-body)' }}
                                        axisLine={{ stroke: '#E5E2DC' }}
                                        tickLine={false}
                                        label={{
                                            value: 'Project IRR',
                                            position: 'insideBottom',
                                            offset: -2,
                                            style: { fontSize: 11, fill: '#8A8A8A' },
                                        }}
                                    />
                                    <YAxis
                                        tick={{ fontSize: 11, fill: '#8A8A8A' }}
                                        axisLine={{ stroke: '#E5E2DC' }}
                                        tickLine={false}
                                        label={{
                                            value: 'Frequency',
                                            angle: -90,
                                            position: 'insideLeft',
                                            style: { fontSize: 11, fill: '#8A8A8A' },
                                        }}
                                    />
                                    <Tooltip
                                        contentStyle={{
                                            background: '#FFFFFF',
                                            border: '1px solid #E5E2DC',
                                            borderRadius: 8,
                                            fontSize: 12,
                                        }}
                                        formatter={(value) => [`${value} runs`, 'Count']}
                                    />
                                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                                        {results.histogram.map((bin, idx) => (
                                            <Cell
                                                key={idx}
                                                fill={bin.bin_start >= results.target_irr ? '#4CAF50' : '#E57373'}
                                            />
                                        ))}
                                    </Bar>
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* KEY INSIGHTS */}
                    <div
                        className="rounded-xl border p-6"
                        style={{ borderColor: '#E5E2DC', background: '#FFFFFF' }}
                    >
                        <h3
                            className="text-xs font-body font-medium uppercase tracking-wider mb-4"
                            style={{ color: '#8A8A8A' }}
                        >
                            Key Insights
                        </h3>
                        <div className="space-y-3">
                            {/* Probability statement */}
                            <InsightRow
                                color={results.probability_above_target >= 0.5 ? '#4CAF50' : '#E57373'}
                                text={
                                    results.probability_above_target >= 0.5
                                        ? `In ${(results.probability_above_target * 100).toFixed(0)}% of scenarios, project IRR exceeds ${(results.target_irr * 100).toFixed(0)}% target. This deal has strong downside protection.`
                                        : `Only ${(results.probability_above_target * 100).toFixed(0)}% of scenarios exceed the ${(results.target_irr * 100).toFixed(0)}% target. Consider adjusting assumptions or deal structure.`
                                }
                            />
                            {/* Sensitivity statement */}
                            <InsightRow
                                color="#F59E0B"
                                text={`${VARIABLE_LABELS[results.most_sensitive_variable] || results.most_sensitive_variable} is the most sensitive input. A full-range swing changes IRR by ~${(results.sensitivity_delta * 100).toFixed(1)} points.`}
                            />
                            {/* Downside statement */}
                            <InsightRow
                                color={results.equity_multiple.p5 >= 1.0 ? '#4CAF50' : '#E57373'}
                                text={
                                    results.equity_multiple.p5 >= 1.0
                                        ? `Even in the worst 5% of outcomes, equity multiple stays above ${results.equity_multiple.p5.toFixed(2)}x. Capital loss is unlikely.`
                                        : `In the worst 5% of outcomes, equity multiple drops to ${results.equity_multiple.p5.toFixed(2)}x — below 1.0x means potential capital loss.`
                                }
                            />
                        </div>
                    </div>

                    {/* LEGAL DISCLAIMER */}
                    <p
                        className="text-[11px] font-body leading-relaxed"
                        style={{ color: '#ACACAC' }}
                    >
                        Simulations are based on user-defined assumption ranges and do not constitute
                        investment advice or guarantees of future performance.
                    </p>
                </motion.div>
            )}
        </motion.div>
    )
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function StatCard({ label, value, color }: { label: string; value: string; color: string }) {
    return (
        <div
            className="rounded-xl border p-5"
            style={{ borderColor: '#E5E2DC', background: '#FFFFFF' }}
        >
            <div
                className="text-xs font-body uppercase tracking-wider mb-2"
                style={{ color: '#6B6B6B' }}
            >
                {label}
            </div>
            <div className="font-mono text-2xl font-semibold" style={{ color }}>
                {value}
            </div>
        </div>
    )
}

function InsightRow({ color, text }: { color: string; text: string }) {
    return (
        <div className="flex items-start gap-3">
            <div
                className="w-2.5 h-2.5 rounded-full mt-1 flex-shrink-0"
                style={{ background: color }}
            />
            <p className="text-sm font-body leading-relaxed" style={{ color: '#1A1A1A' }}>
                {text}
            </p>
        </div>
    )
}
