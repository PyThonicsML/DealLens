'use client'

import { useRouter } from 'next/navigation'
import Image from 'next/image'
import { useState } from 'react'
import { ArrowLeft, AlertCircle, RefreshCw, DollarSign, Landmark, TrendingUp, Users, BarChart3, Download, FileSpreadsheet, Pencil } from 'lucide-react'
import { ImageLightbox } from '@/components/ui/ImageLightbox'
import { LegalDisclaimer } from '@/components/ui/LegalDisclaimer'
import { WaterfallBreakdown } from '@/components/ui/WaterfallBreakdown'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { staggerContainer, fadeInUp, GOLD } from '@/lib/motion'
import { MetricCard } from '@/components/ui/MetricCard'
import { GoldButton } from '@/components/ui/GoldButton'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { MathVerified } from '@/components/ui/MathVerified'
import { OutputFlags } from '@/components/ui/OutputFlags'
import { SectionHeader } from '@/components/ui/SectionHeader'
import { api } from '@/lib/api'
import { formatCurrency, formatPercent, formatMultiple } from '@/lib/formatters'
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    Cell,
} from 'recharts'

// ─── Helpers ───────────────────────────────────────────────────────────

function GlassPanel({ title, icon, children }: { title: string; icon?: React.ReactNode; children: React.ReactNode }) {
    return (
        <motion.div
            variants={fadeInUp('restrained')}
            className="rounded-2xl border overflow-hidden"
            style={{
                background: '#FFFFFF',
                borderColor: '#E5E2DC',
                boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
            }}
        >
            <div
                className="absolute top-0 left-0 right-0 h-px"
                style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.2), transparent 90%)` }}
            />
            <div className="p-6">
                <div className="flex items-center gap-2 mb-4">
                    {icon && <span style={{ color: '#c8a960' }}>{icon}</span>}
                    <h3 className="font-display text-lg tracking-wide" style={{ color: '#1A1A1A' }}>
                        {title}
                    </h3>
                </div>
                {children}
            </div>
        </motion.div>
    )
}

function StatRow({ label, value, highlight, positive, negative }: {
    label: string
    value: string
    highlight?: boolean
    positive?: boolean
    negative?: boolean
}) {
    let color = '#1A1A1A'
    if (highlight) color = '#c8a960'
    else if (positive) color = '#2E7D32'
    else if (negative) color = '#C62828'

    return (
        <div className="flex justify-between items-center py-2 border-b" style={{ borderColor: '#E8E5DF' }}>
            <span className="text-sm font-body" style={{ color: '#6B6B6B' }}>{label}</span>
            <span
                className="text-sm font-mono font-medium"
                style={{ color }}
            >
                {value}
            </span>
        </div>
    )
}

// ─── Custom Tooltip ────────────────────────────────────────────────────

function ChartTooltip({ active, payload, label }: any) {
    if (!active || !payload?.length) return null
    return (
        <div
            className="rounded-lg px-3 py-2 text-xs font-mono border"
            style={{
                background: '#FFFFFF',
                borderColor: '#E5E2DC',
                color: '#1A1A1A',
                boxShadow: '0 4px 16px rgba(0,0,0,0.08)',
            }}
        >
            <p className="font-medium mb-1" style={{ color: '#1A1A1A' }}>Month {label}</p>
            {payload.map((entry: any) => (
                <p key={entry.dataKey} style={{ color: entry.color }}>
                    {entry.name}: {formatCurrency(entry.value)}
                </p>
            ))}
        </div>
    )
}

// ─── Main Component ───────────────────────────────────────────────────

export default function FixFlipResults({ dealId }: { dealId: string }) {
    const router = useRouter()
    const [lightboxIndex, setLightboxIndex] = useState<number | null>(null)
    const [isExportingExcel, setIsExportingExcel] = useState(false)

    const handleExportExcel = async () => {
        if (isExportingExcel) return
        try {
            setIsExportingExcel(true)
            await api.downloadBlob(
                `/api/v1/deals/${dealId}/export-excel`,
                `FixFlip_DealLens.xlsx`,
            )
        } catch (err) {
            const msg = err instanceof Error ? err.message : 'Export failed'
            alert(`Excel export failed: ${msg}`)
        } finally {
            setIsExportingExcel(false)
        }
    }

    const { data: deal, isLoading: isDealLoading, isError: isDealError } = useQuery({
        queryKey: ['deal', dealId],
        queryFn: () => api.get(`/api/v1/deals/${dealId}`),
    })

    const {
        data: calcResponse,
        isLoading: isCalcLoading,
        isError: isCalcError,
        refetch: retryCalc,
    } = useQuery({
        queryKey: ['dealCalc', dealId],
        queryFn: () => api.post(`/api/v1/deals/${dealId}/calculate`, {}),
        refetchOnWindowFocus: false,
        staleTime: Infinity,
    })

    const isLoading = isDealLoading || isCalcLoading
    const isError = isDealError || isCalcError

    // ─── Error State ──────────────────────────────────────────────

    if (isError) {
        return (
            <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="flex flex-col items-center justify-center p-12 mt-12 rounded-2xl border"
                style={{
                    background: '#FFFFFF',
                    borderColor: 'rgba(198,40,40,0.2)',
                    boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                }}
            >
                <AlertCircle className="w-12 h-12 mb-4 animate-pulse" style={{ color: '#C62828' }} />
                <h2 className="text-xl font-display mb-2" style={{ color: '#1A1A1A' }}>
                    Calculation Failed
                </h2>
                <p className="text-sm mb-6 font-body" style={{ color: '#999999' }}>
                    The fix &amp; flip engine encountered an error.
                </p>
                <GoldButton onClick={() => retryCalc()}>
                    <RefreshCw size={16} />
                    Retry Engine
                </GoldButton>
            </motion.div>
        )
    }

    // ─── Loading State ────────────────────────────────────────────

    if (isLoading || !deal || !calcResponse?.data) {
        return (
            <div className="space-y-6 pb-20">
                <div
                    className="h-48 rounded-2xl border animate-pulse"
                    style={{ background: '#F8F7F4', borderColor: '#E5E2DC' }}
                />
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {[1, 2, 3, 4].map((i) => (
                        <div
                            key={i}
                            className="h-28 rounded-xl border animate-pulse"
                            style={{ background: '#F8F7F4', borderColor: '#E5E2DC', animationDelay: `${i * 100}ms` }}
                        />
                    ))}
                </div>
            </div>
        )
    }

    // ─── Data ─────────────────────────────────────────────────────

    const cf = calcResponse.data
    const propInfo = cf.property_info || {}
    const timing = cf.timing || {}
    const sources = cf.sources || {}
    const uses = cf.uses || {}
    const financing = cf.financing || {}
    const returns = cf.returns || {}
    const partnership = cf.partnership || {}
    const sponsor = partnership.sponsor || {}
    const lp = partnership.lp || {}
    const monthlyCosts = cf.monthly_costs || []
    const equityCashFlow = cf.equity_cash_flow || []
    const propertyImages: string[] = deal?.proforma_data?.property_images || []

    // Build chart data
    const holdMonths = timing.hold_months || monthlyCosts.length || 12
    const chartData = Array.from({ length: holdMonths + 1 }, (_, i) => ({
        month: i,
        costs: i < monthlyCosts.length ? -(Math.abs(monthlyCosts[i] || 0)) : 0,
        equity: i < equityCashFlow.length ? (equityCashFlow[i] || 0) : 0,
    }))

    // Equity split for bar
    const totalEquity = (sponsor.contribution || 0) + (lp.contribution || 0)
    const sponsorPct = totalEquity > 0 ? ((sponsor.contribution || 0) / totalEquity) * 100 : 0
    const lpPct = totalEquity > 0 ? ((lp.contribution || 0) / totalEquity) * 100 : 0

    return (
        <motion.div
            variants={staggerContainer(0.1, 0.05)}
            initial="hidden"
            animate="visible"
            className="pb-32 space-y-8"
        >
            {/* ─── HEADER ──────────────────────────────────────────── */}
            <motion.div
                variants={fadeInUp('restrained')}
                className="relative rounded-2xl overflow-visible border"
                style={{ borderColor: '#E5E2DC', background: '#FFFFFF', boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)' }}
            >
                <div
                    className="absolute top-0 left-0 right-0 h-px z-10"
                    style={{ background: `linear-gradient(90deg, transparent 5%, rgba(200,169,96,0.4), transparent 95%)` }}
                />
                <div
                    className="absolute inset-0 z-0"
                    style={{
                        background: `radial-gradient(ellipse at 30% 20%, rgba(200,169,96,0.06), transparent 60%), radial-gradient(ellipse at 70% 80%, rgba(244,242,237,1), transparent 50%)`,
                    }}
                />
                <div className="relative z-10 p-8">
                    <div className="flex flex-wrap items-center gap-3 mb-4">
                        <button
                            onClick={() => router.push('/dashboard')}
                            className="flex items-center gap-1.5 text-xs font-mono transition-colors"
                            style={{ color: '#8A8A8A' }}
                        >
                            <ArrowLeft size={14} /> Dashboard
                        </button>
                        <button
                            onClick={() => router.push(`/deals/${dealId}/edit`)}
                            className="flex items-center gap-2 text-xs px-3.5 py-2 rounded-lg border transition-all duration-200"
                            style={{
                                color: '#1A1A1A',
                                background: 'rgba(255,255,255,0.9)',
                                borderColor: '#E5E2DC',
                            }}
                        >
                            <Pencil size={13} /> Edit
                        </button>
                        <a
                            href={`/print/${dealId}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="flex items-center gap-2 text-xs px-3.5 py-2 rounded-lg border transition-all duration-200"
                            style={{
                                color: '#1A1A1A',
                                background: 'rgba(255,255,255,0.9)',
                                borderColor: '#E5E2DC',
                            }}
                        >
                            <Download size={13} /> Export PDF
                        </a>
                        <button
                            type="button"
                            onClick={handleExportExcel}
                            disabled={isExportingExcel}
                            className="flex items-center gap-2 text-xs px-3.5 py-2 rounded-lg border transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed"
                            style={{
                                color: '#1A1A1A',
                                background: 'rgba(255,255,255,0.9)',
                                borderColor: '#E5E2DC',
                            }}
                        >
                            <FileSpreadsheet size={13} />
                            {isExportingExcel ? 'Generating…' : 'Export Excel'}
                        </button>
                    </div>
                    <h1 className="font-display text-3xl tracking-wide mb-1" style={{ color: '#c8a960' }}>
                        {deal.name || 'Fix & Flip Deal'}
                    </h1>
                    <div className="flex items-center gap-3">
                        <p className="text-sm font-body" style={{ color: '#8A8A8A' }}>
                            {propInfo.address && `${propInfo.address}, `}{propInfo.city}{propInfo.state && `, ${propInfo.state}`} {propInfo.zip}
                        </p>
                        <MathVerified crossValidation={calcResponse?.cross_validation} />
                    </div>
                    <div className="flex items-center gap-2 mt-3">
                        <span
                            className="text-[10px] font-mono px-2 py-0.5 rounded-full uppercase tracking-wider"
                            style={{ background: 'rgba(200,169,96,0.12)', color: '#c8a960', border: '1px solid rgba(200,169,96,0.2)' }}
                        >
                            Fix &amp; Flip
                        </span>
                        <span
                            className="text-[10px] font-mono px-2 py-0.5 rounded-full"
                            style={{ background: '#F8F7F4', color: '#8A8A8A' }}
                        >
                            {timing.hold_months || 0} Month Hold
                        </span>
                    </div>

                    {/* Output Flags — unusual results */}
                    <OutputFlags flags={calcResponse?.output_flags} />

                    {/* Property Images Gallery */}
                    {propertyImages.length > 0 && (
                        <div className="flex gap-3 mt-5 overflow-x-auto pb-1">
                            {propertyImages.map((url, idx) => (
                                <button
                                    key={idx}
                                    onClick={() => setLightboxIndex(idx)}
                                    className="relative flex-shrink-0 w-32 h-24 rounded-xl overflow-hidden border cursor-pointer transition-all duration-200 hover:border-[#c8a960] hover:shadow-md"
                                    style={{ borderColor: '#E5E2DC' }}
                                >
                                    <Image
                                        src={url}
                                        alt={`Property photo ${idx + 1}`}
                                        fill
                                        sizes="128px"
                                        className="object-cover"
                                    />
                                </button>
                            ))}
                        </div>
                    )}
                </div>
            </motion.div>

            {/* ─── HERO METRICS ────────────────────────────────────── */}
            <motion.div variants={fadeInUp('restrained')} className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <MetricCard label="Net Profit" value={Math.round(returns.net_project_profit || 0)} prefix="$" />
                <MetricCard label="Equity Multiple" value={returns.equity_multiple || 0} suffix="x" decimals={2} />
                <MetricCard label="Levered IRR" value={returns.levered_irr != null ? returns.levered_irr * 100 : 0} suffix={returns.levered_irr != null ? "%" : " N/A"} decimals={returns.levered_irr != null ? 1 : 0} />
                <MetricCard label="Profit Margin" value={(returns.profit_margin || 0) * 100} suffix="%" decimals={1} />
            </motion.div>

            {/* ─── SOURCES & USES ──────────────────────────────────── */}
            <motion.div variants={fadeInUp('restrained')}>
                <SectionHeader title="Sources & Uses" subtitle="Capital Stack Breakdown" />
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-4">
                    <GlassPanel title="Sources" icon={<Landmark size={18} />}>
                        <StatRow label="Senior Mortgage" value={formatCurrency(sources.senior_mortgage || 0)} />
                        <StatRow label="Sponsor Equity" value={formatCurrency(sources.sponsor_equity || 0)} />
                        <StatRow label="LP Equity" value={formatCurrency(sources.lp_equity || 0)} />
                        <div className="h-1" />
                        <StatRow label="Total Sources" value={formatCurrency(sources.total || 0)} highlight />
                    </GlassPanel>

                    <GlassPanel title="Uses" icon={<DollarSign size={18} />}>
                        <StatRow label="Purchase & Closing" value={formatCurrency(uses.purchase_price_and_closing || 0)} />
                        <StatRow label="Loan Fees" value={formatCurrency(uses.loan_fees || 0)} />
                        <StatRow label="Interest Payments" value={formatCurrency(uses.interest_payments || 0)} />
                        <StatRow label="Construction & Soft Costs" value={formatCurrency(uses.construction_and_soft_costs || 0)} />
                        <div className="h-1" />
                        <StatRow label="Total Uses" value={formatCurrency(uses.total || 0)} highlight />
                    </GlassPanel>
                </div>
            </motion.div>

            {/* ─── FINANCING SUMMARY ───────────────────────────────── */}
            <motion.div variants={fadeInUp('restrained')}>
                <SectionHeader title="Financing Summary" subtitle="Loan Terms & Leverage" />
                <div className="mt-4">
                    <GlassPanel title="Senior Debt" icon={<Landmark size={18} />}>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-8">
                            <div>
                                <StatRow label="Loan Amount" value={formatCurrency(financing.loan_amount || 0)} highlight />
                                <StatRow label="Interest Rate" value={formatPercent(financing.interest_rate || 0, true)} />
                                <StatRow label="Loan Fees" value={formatCurrency(financing.loan_fees || 0)} />
                                <StatRow label="Interest Reserve" value={formatCurrency(financing.interest_reserve || 0)} />
                            </div>
                            <div>
                                <StatRow label="LTC Actual" value={formatPercent(financing.ltc_actual || 0, true)} />
                                <StatRow label="LTV Actual" value={formatPercent(financing.ltv_actual || 0, true)} />
                                <StatRow label="ARV LTV" value={formatPercent(financing.arv_ltv_actual || 0, true)} />
                            </div>
                        </div>
                    </GlassPanel>
                </div>
            </motion.div>

            {/* ─── PARTNERSHIP RETURNS ──────────────────────────────── */}
            <motion.div variants={fadeInUp('restrained')}>
                <SectionHeader title="Partnership Returns" subtitle="GP / LP Split" />
                <div className="mt-4">
                    <GlassPanel title="Equity Waterfall" icon={<Users size={18} />}>
                        {/* Equity Bar */}
                        <div className="mb-6">
                            <div className="flex text-[10px] font-mono uppercase tracking-wider mb-1.5">
                                <span style={{ color: '#c8a960', width: `${sponsorPct}%` }}>
                                    GP {sponsorPct.toFixed(0)}%
                                </span>
                                <span className="text-right" style={{ color: '#8A8A8A', width: `${lpPct}%` }}>
                                    LP {lpPct.toFixed(0)}%
                                </span>
                            </div>
                            <div className="flex h-3 rounded-full overflow-hidden" style={{ background: '#F5EFE0' }}>
                                <div
                                    className="h-full rounded-l-full"
                                    style={{
                                        width: `${sponsorPct}%`,
                                        background: 'linear-gradient(90deg, #c8a960, #a88a3d)',
                                    }}
                                />
                                <div
                                    className="h-full rounded-r-full"
                                    style={{
                                        width: `${lpPct}%`,
                                        background: '#D5D2CC',
                                    }}
                                />
                            </div>
                        </div>

                        {/* GP / LP Details */}
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-8">
                            <div>
                                <p className="text-xs font-mono uppercase tracking-wider mb-2" style={{ color: '#c8a960' }}>
                                    Sponsor (GP)
                                </p>
                                <StatRow label="Contribution" value={formatCurrency(sponsor.contribution || 0)} />
                                <StatRow label="Distribution" value={formatCurrency(sponsor.distribution || 0)} />
                                <StatRow
                                    label="Profit"
                                    value={formatCurrency(sponsor.profit || 0)}
                                    positive={(sponsor.profit || 0) > 0}
                                    negative={(sponsor.profit || 0) < 0}
                                />
                            </div>
                            <div>
                                <p className="text-xs font-mono uppercase tracking-wider mb-2" style={{ color: '#8A8A8A' }}>
                                    Limited Partner (LP)
                                </p>
                                <StatRow label="Contribution" value={formatCurrency(lp.contribution || 0)} />
                                <StatRow label="Distribution" value={formatCurrency(lp.distribution || 0)} />
                                <StatRow
                                    label="Profit"
                                    value={formatCurrency(lp.profit || 0)}
                                    positive={(lp.profit || 0) > 0}
                                    negative={(lp.profit || 0) < 0}
                                />
                            </div>
                        </div>
                    </GlassPanel>
                </div>
            </motion.div>

            {/* ─── MONTHLY CASH FLOW CHART ─────────────────────────── */}
            <motion.div variants={fadeInUp('restrained')}>
                <SectionHeader title="Monthly Cash Flow" subtitle={`${holdMonths}-Month Hold Period`} />
                <div
                    className="rounded-2xl border overflow-hidden mt-4 p-6"
                    style={{
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div className="h-80">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart
                                data={chartData}
                                margin={{ top: 10, right: 10, left: 10, bottom: 0 }}
                                stackOffset="sign"
                            >
                                <XAxis
                                    dataKey="month"
                                    tick={{ fill: '#8A8A8A', fontSize: 11, fontFamily: 'JetBrains Mono, monospace' }}
                                    axisLine={{ stroke: '#E8E5DF' }}
                                    tickLine={false}
                                />
                                <YAxis
                                    tick={{ fill: '#8A8A8A', fontSize: 11, fontFamily: 'JetBrains Mono, monospace' }}
                                    axisLine={false}
                                    tickLine={false}
                                    tickFormatter={(v: number) => {
                                        if (Math.abs(v) >= 1000000) return `$${(v / 1000000).toFixed(1)}M`
                                        if (Math.abs(v) >= 1000) return `$${(v / 1000).toFixed(0)}K`
                                        return `$${v}`
                                    }}
                                />
                                <Tooltip content={<ChartTooltip />} />
                                <ReferenceLine y={0} stroke="#E8E5DF" />
                                <Bar dataKey="costs" name="Monthly Costs" stackId="stack" radius={[0, 0, 2, 2]}>
                                    {chartData.map((_, idx) => (
                                        <Cell key={`cost-${idx}`} fill="#D5D2CC" />
                                    ))}
                                </Bar>
                                <Bar dataKey="equity" name="Equity Cash Flow" stackId="stack" radius={[2, 2, 0, 0]}>
                                    {chartData.map((entry, idx) => (
                                        <Cell
                                            key={`eq-${idx}`}
                                            fill={entry.equity > 0 ? '#c8a960' : '#D5D2CC'}
                                        />
                                    ))}
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                    <div className="flex items-center gap-6 mt-4 text-xs font-mono" style={{ color: '#8A8A8A' }}>
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 rounded-sm" style={{ background: '#D5D2CC' }} />
                            Monthly Costs
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 rounded-sm" style={{ background: '#c8a960' }} />
                            Equity Cash Flow
                        </div>
                    </div>
                </div>
            </motion.div>

            {/* Image Lightbox */}
            {lightboxIndex !== null && propertyImages.length > 0 && (
                <ImageLightbox
                    images={propertyImages}
                    initialIndex={lightboxIndex}
                    onClose={() => setLightboxIndex(null)}
                />
            )}

            {cf.waterfall_breakdown && <WaterfallBreakdown breakdown={cf.waterfall_breakdown} />}

            <LegalDisclaimer />
        </motion.div>
    )
}
