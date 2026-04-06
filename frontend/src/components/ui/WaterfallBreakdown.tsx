'use client'

import { motion } from 'framer-motion'
import { SectionHeader } from './SectionHeader'
import { MetricCard } from './MetricCard'

interface WaterfallTier {
    tier_number: number
    label: string
    irr_hurdle: number | null
    gp_promote_pct: number
    gp_distribution_pct: number
    lp_distribution_pct: number
    total_distributed: number
    gp_amount: number
    lp_amount: number
}

interface WaterfallBreakdownData {
    tiers: WaterfallTier[]
    gp_total: number
    lp_total: number
    total_distributed: number
    gp_irr: number | null
    lp_irr: number | null
    gp_equity_multiple: number
    lp_equity_multiple: number
    gp_catchup_amount: number
}

interface WaterfallBreakdownProps {
    breakdown: WaterfallBreakdownData
}

function formatCurrency(value: number): string {
    if (Math.abs(value) >= 1_000_000) {
        return `$${(value / 1_000_000).toFixed(2)}M`
    }
    if (Math.abs(value) >= 1_000) {
        return `$${(value / 1_000).toFixed(0)}K`
    }
    return `$${value.toFixed(0)}`
}

export function WaterfallBreakdown({ breakdown }: WaterfallBreakdownProps) {
    if (!breakdown) return null

    const gpPct = breakdown.total_distributed > 0
        ? (breakdown.gp_total / breakdown.total_distributed) * 100
        : 0
    const lpPct = 100 - gpPct

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5 }}
        >
            <SectionHeader title="Waterfall Distribution" />

            {/* Metric Cards */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4 mb-6">
                <MetricCard
                    label="LP IRR"
                    value={breakdown.lp_irr !== null ? breakdown.lp_irr * 100 : 0}
                    suffix="%"
                    decimals={1}
                    profile="restrained"
                />
                <MetricCard
                    label="GP IRR"
                    value={breakdown.gp_irr !== null ? breakdown.gp_irr * 100 : 0}
                    suffix="%"
                    decimals={1}
                    profile="restrained"
                />
                <MetricCard
                    label="LP Equity Multiple"
                    value={breakdown.lp_equity_multiple}
                    suffix="x"
                    decimals={2}
                    profile="restrained"
                />
                <MetricCard
                    label="GP Equity Multiple"
                    value={breakdown.gp_equity_multiple}
                    suffix="x"
                    decimals={2}
                    profile="restrained"
                />
            </div>

            {/* Breakdown Table */}
            <div
                className="rounded-xl border overflow-hidden mb-6"
                style={{ borderColor: '#E8E5DF', background: '#FFFFFF' }}
            >
                <table className="w-full text-sm font-body">
                    <thead>
                        <tr style={{ background: '#F5EFE0' }}>
                            <th className="text-left px-4 py-3 text-[11px] uppercase tracking-wider font-medium" style={{ color: '#8A8A8A' }}>Tier</th>
                            <th className="text-right px-4 py-3 text-[11px] uppercase tracking-wider font-medium" style={{ color: '#8A8A8A' }}>IRR Hurdle</th>
                            <th className="text-right px-4 py-3 text-[11px] uppercase tracking-wider font-medium" style={{ color: '#8A8A8A' }}>GP Split</th>
                            <th className="text-right px-4 py-3 text-[11px] uppercase tracking-wider font-medium" style={{ color: '#8A8A8A' }}>To GP</th>
                            <th className="text-right px-4 py-3 text-[11px] uppercase tracking-wider font-medium" style={{ color: '#8A8A8A' }}>To LP</th>
                            <th className="text-right px-4 py-3 text-[11px] uppercase tracking-wider font-medium" style={{ color: '#8A8A8A' }}>Tier Total</th>
                        </tr>
                    </thead>
                    <tbody>
                        {breakdown.tiers.map((tier, idx) => {
                            const notReached = tier.total_distributed < 1

                            return (
                                <motion.tr
                                    key={idx}
                                    initial={{ opacity: 0, x: -10 }}
                                    whileInView={{ opacity: 1, x: 0 }}
                                    viewport={{ once: true }}
                                    transition={{ delay: idx * 0.05, duration: 0.3 }}
                                    style={{
                                        background: idx % 2 === 0 ? '#FAFAF8' : 'transparent',
                                        borderBottom: '1px solid #E8E5DF',
                                    }}
                                >
                                    <td className="px-4 py-3 font-medium" style={{ color: '#1A1A1A', fontStyle: tier.tier_number === 0 ? 'italic' : 'normal' }}>
                                        {tier.label}
                                    </td>
                                    <td className="px-4 py-3 text-right font-mono" style={{ color: '#6B6B6B' }}>
                                        {tier.irr_hurdle !== null ? `${(tier.irr_hurdle * 100).toFixed(0)}%` : '—'}
                                    </td>
                                    <td className="px-4 py-3 text-right font-mono" style={{ color: '#6B6B6B' }}>
                                        {(tier.gp_distribution_pct * 100).toFixed(1)}%
                                    </td>
                                    {notReached ? (
                                        <>
                                            <td colSpan={3} className="px-4 py-3 text-right italic" style={{ color: '#AAAAAA' }}>Not reached</td>
                                        </>
                                    ) : (
                                        <>
                                            <td className="px-4 py-3 text-right font-mono" style={{ color: '#1A1A1A' }}>{formatCurrency(tier.gp_amount)}</td>
                                            <td className="px-4 py-3 text-right font-mono" style={{ color: '#1A1A1A' }}>{formatCurrency(tier.lp_amount)}</td>
                                            <td className="px-4 py-3 text-right font-mono" style={{ color: '#1A1A1A' }}>{formatCurrency(tier.total_distributed)}</td>
                                        </>
                                    )}
                                </motion.tr>
                            )
                        })}

                        {/* Totals row */}
                        <tr style={{ background: '#F5EFE0', borderTop: '2px solid #E8E0C8' }}>
                            <td className="px-4 py-3 font-display text-[13px]" style={{ color: '#1A1A1A' }}>Total</td>
                            <td className="px-4 py-3" />
                            <td className="px-4 py-3" />
                            <td className="px-4 py-3 text-right font-mono font-bold" style={{ color: '#C8A960' }}>{formatCurrency(breakdown.gp_total)}</td>
                            <td className="px-4 py-3 text-right font-mono font-bold" style={{ color: '#C8A960' }}>{formatCurrency(breakdown.lp_total)}</td>
                            <td className="px-4 py-3 text-right font-mono font-bold" style={{ color: '#1A1A1A' }}>{formatCurrency(breakdown.total_distributed)}</td>
                        </tr>
                    </tbody>
                </table>
            </div>

            {/* GP/LP Distribution Bar */}
            <div
                className="rounded-xl border p-5 mb-6"
                style={{ borderColor: '#E8E5DF', background: '#FFFFFF' }}
            >
                <div className="flex justify-between mb-2">
                    <span className="text-[12px] font-body font-medium" style={{ color: '#C8A960' }}>
                        GP: {gpPct.toFixed(1)}%
                    </span>
                    <span className="text-[12px] font-body font-medium" style={{ color: '#6B6B6B' }}>
                        LP: {lpPct.toFixed(1)}%
                    </span>
                </div>
                <div className="h-4 rounded-full overflow-hidden flex" style={{ background: '#E5E2DC' }}>
                    <motion.div
                        className="h-full rounded-l-full"
                        style={{
                            background: 'linear-gradient(135deg, #C8A960, #A88A3D)',
                        }}
                        initial={{ width: 0 }}
                        whileInView={{ width: `${gpPct}%` }}
                        viewport={{ once: true }}
                        transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
                    />
                </div>
                <div className="flex justify-between mt-1.5">
                    <span className="text-[11px] font-mono" style={{ color: '#8A8A8A' }}>
                        {formatCurrency(breakdown.gp_total)}
                    </span>
                    <span className="text-[11px] font-mono" style={{ color: '#8A8A8A' }}>
                        {formatCurrency(breakdown.lp_total)}
                    </span>
                </div>
            </div>

            {/* GP Catchup callout */}
            {breakdown.gp_catchup_amount > 0 && (
                <div
                    className="rounded-lg px-4 py-2.5 mb-6 text-[12px] font-body"
                    style={{ background: 'rgba(200,169,96,0.06)', color: '#6B6B6B', border: '1px solid rgba(200,169,96,0.15)' }}
                >
                    GP Catch-Up applied: {formatCurrency(breakdown.gp_catchup_amount)} distributed to GP before resuming tier splits.
                </div>
            )}

            {/* Legal disclaimer */}
            <p className="text-[11px] font-body leading-relaxed" style={{ color: '#AAAAAA' }}>
                Waterfall distributions are estimates based on user-provided assumptions and do not constitute investment advice.
                DealLens is not a registered investment adviser, broker-dealer, or financial institution.
            </p>
        </motion.div>
    )
}
