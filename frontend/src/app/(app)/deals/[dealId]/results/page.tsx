'use client'

import { use, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { ArrowLeft, AlertCircle, CheckCircle2, RefreshCw, Pencil, Download, Building2, TrendingUp, TrendingDown } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { staggerContainer, fadeInUp, scaleIn, slideInLeft, GOLD } from '@/lib/motion'
import { MetricCard } from '@/components/ui/MetricCard'
import { GoldButton } from '@/components/ui/GoldButton'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { SectionHeader } from '@/components/ui/SectionHeader'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts'
import { api } from '@/lib/api'
import { formatCurrency, formatPercent, formatMultiple } from '@/lib/formatters'
import RefinanceResults from './refinance-results'

export default function DealResultsPage({ params }: { params: Promise<{ dealId: string }> }) {
    const router = useRouter()
    const unwrappedParams = use(params)
    const dealId = unwrappedParams.dealId
    const [isExporting, setIsExporting] = useState(false)

    const handleExportPdf = async () => {
        setIsExporting(true)
        try {
            const blob = await api.getBlob(`/api/v1/deals/${dealId}/export-pdf`)
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = `${deal?.name ?? 'deal'}_proforma.pdf`
            a.click()
            URL.revokeObjectURL(url)
        } catch (err) {
            console.error('PDF export failed:', err)
        } finally {
            setIsExporting(false)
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

    // Route to refinance results if deal type is refinance
    const dealType = deal?.proforma_data?.deal_type
    if (!isDealLoading && !isDealError && dealType === 'refinance') {
        return <RefinanceResults dealId={dealId} />
    }

    const isLoading = isDealLoading || isCalcLoading
    const isError = isDealError || isCalcError

    if (isError) {
        return (
            <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="flex flex-col items-center justify-center p-12 mt-12 rounded-2xl border"
                style={{
                    background: 'rgba(255,255,255,0.03)',
                    borderColor: 'rgba(248,81,73,0.2)',
                    backdropFilter: 'blur(12px)',
                }}
            >
                <AlertCircle className="w-12 h-12 mb-4 animate-pulse" style={{ color: '#f85149' }} />
                <h2 className="text-xl font-display mb-2" style={{ color: 'rgba(255,255,255,0.92)' }}>
                    Calculation Failed
                </h2>
                <p className="text-sm mb-6 font-body" style={{ color: 'rgba(255,255,255,0.38)' }}>
                    The calculation engine encountered an error generating the proforma.
                </p>
                <GoldButton onClick={() => retryCalc()}>
                    <RefreshCw size={16} />
                    Retry Engine
                </GoldButton>
            </motion.div>
        )
    }

    if (isLoading || !deal || !calcResponse?.data) {
        return (
            <div className="space-y-6 pb-20">
                {/* Header skeleton */}
                <div
                    className="h-56 rounded-2xl border animate-pulse"
                    style={{ background: 'rgba(255,255,255,0.03)', borderColor: 'rgba(255,255,255,0.06)' }}
                />
                {/* Viability skeleton */}
                <div
                    className="h-14 rounded-xl border animate-pulse"
                    style={{ background: 'rgba(255,255,255,0.02)', borderColor: 'rgba(255,255,255,0.06)' }}
                />
                {/* Metrics skeleton */}
                <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
                    {[1, 2, 3, 4, 5, 6, 7].map((i) => (
                        <div
                            key={i}
                            className="h-28 rounded-xl border animate-pulse"
                            style={{
                                background: 'rgba(255,255,255,0.03)',
                                borderColor: 'rgba(255,255,255,0.06)',
                                animationDelay: `${i * 100}ms`,
                            }}
                        />
                    ))}
                </div>
                {/* Panels skeleton */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-8">
                    {[1, 2].map((i) => (
                        <div
                            key={i}
                            className="h-72 rounded-2xl border animate-pulse"
                            style={{ background: 'rgba(255,255,255,0.03)', borderColor: 'rgba(255,255,255,0.06)' }}
                        />
                    ))}
                </div>
            </div>
        )
    }

    // --- DATA MAPPING ---
    const d = deal?.proforma_data?.dashboard || {}
    const cf = calcResponse?.data || {}
    const budget = d.budget || {}

    const totalLand =
        (budget.land_purchase || 0) +
        (budget.carry_costs || 0) +
        (budget.broker_commission || 0) +
        (budget.acquisition_fee || 0) +
        (budget.land_closing_costs || 0) +
        (budget.loan_broker_fee || 0)

    const hardSubtotal =
        (budget.demolition || 0) +
        (budget.environmental || 0) +
        (budget.site_clearing || 0) +
        (budget.off_site_improvements || 0) +
        (budget.construction_base || 0) +
        (budget.tenant_improvements || 0)
    const hardContingency = hardSubtotal * (budget.hard_cost_contingency_percent || 0)
    const totalHardCost = hardSubtotal + hardContingency

    const devFee = totalHardCost * (budget.developer_fee_percent || 0.05)
    const softBase =
        (budget.architecture || 0) +
        (budget.engineering || 0) +
        (budget.permits || 0) +
        (budget.dd_fees || 0) +
        (budget.impact_fees || 0) +
        (budget.legal || 0) +
        (budget.accounting || 0) +
        (budget.construction_insurance || 0) +
        (budget.re_taxes_during_construction || 0) +
        (budget.developer_overhead || 0) +
        (budget.utilities || 0) +
        (budget.marketing || 0) +
        (budget.lease_up_costs || 0)
    const softSubtotal = softBase + devFee
    const softContingency = softSubtotal * (budget.soft_cost_contingency_percent || 0)
    const totalSoftCost = softSubtotal + softContingency

    const financingCosts =
        (budget.loan_origination_fees || 0) +
        (budget.lender_legal || 0) +
        (budget.interest_reserve || 0) +
        (budget.guarantor_fee || 0) +
        (d.mezz_toggle ? budget.mezz_interest_reserve || 0 : 0)

    const totalUses = totalLand + totalHardCost + totalSoftCost + financingCosts

    const constDebtConfig = d.construction_debt || {}
    const maxConstLoan = totalUses * (constDebtConfig.max_ltc || 0)
    const remainingEquity = totalUses - maxConstLoan
    const gpEquityCash = remainingEquity * (d.gp_equity_percent || 0)
    const lpEquityCash = remainingEquity * (d.lp_equity_percent || 0)

    const noiArray: number[] = cf.noi || []
    const stabilizedNOIIndex = noiArray.findIndex((n: number) => n > 0)
    const stabilizedNOI = stabilizedNOIIndex >= 0 ? noiArray[stabilizedNOIIndex] : 0
    const stabilizedYear = stabilizedNOIIndex >= 0 ? stabilizedNOIIndex + 1 : null
    const impliedBuildToCap = totalUses > 0 ? stabilizedNOI / totalUses : 0
    const spreadBps = (impliedBuildToCap - (d.exit_cap_rate || 0)) * 10000
    const isViable = spreadBps >= 100

    return (
        <motion.div
            variants={staggerContainer(0.1, 0.05)}
            initial="hidden"
            animate="visible"
            className="pb-32 space-y-8"
        >
            {/* HEADER */}
            <motion.div
                variants={fadeInUp('restrained')}
                className="relative rounded-2xl overflow-hidden border"
                style={{
                    borderColor: 'rgba(255,255,255,0.06)',
                    background: 'rgba(255,255,255,0.02)',
                }}
            >
                {/* Top gold gradient line */}
                <div
                    className="absolute top-0 left-0 right-0 h-px z-10"
                    style={{ background: `linear-gradient(90deg, transparent 5%, ${GOLD}0.4), transparent 95%)` }}
                />

                {/* Gradient mesh background */}
                <div
                    className="absolute inset-0 z-0"
                    style={{
                        background: `radial-gradient(ellipse at 30% 20%, ${GOLD}0.05), transparent 60%), radial-gradient(ellipse at 70% 80%, rgba(17,17,20,1), transparent 50%)`,
                    }}
                />
                <div className="absolute inset-0 z-0 bg-gradient-to-t from-[#0a0a0c] via-[#0a0a0c]/70 to-transparent" />

                <div className="h-[220px] w-full flex items-center justify-center relative">
                    <Building2 size={64} style={{ color: 'rgba(255,255,255,0.04)' }} />
                </div>

                <div className="absolute top-5 left-6 right-6 flex justify-between items-start z-10">
                    <Link
                        href="/dashboard"
                        className="flex items-center gap-2 text-xs font-mono px-3 py-1.5 rounded-full border transition-all duration-200"
                        style={{
                            color: 'rgba(255,255,255,0.6)',
                            background: 'rgba(10,10,12,0.6)',
                            borderColor: 'rgba(255,255,255,0.08)',
                            backdropFilter: 'blur(16px)',
                        }}
                        onMouseEnter={(e) => {
                            ;(e.currentTarget as HTMLElement).style.borderColor = `${GOLD}0.3)`
                            ;(e.currentTarget as HTMLElement).style.color = '#c8a960'
                        }}
                        onMouseLeave={(e) => {
                            ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(255,255,255,0.08)'
                            ;(e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.6)'
                        }}
                    >
                        <ArrowLeft size={14} /> Dashboard
                    </Link>
                    <div className="flex gap-2">
                        <Link
                            href={`/deals/${dealId}/edit`}
                            className="flex items-center gap-2 text-xs px-3.5 py-2 rounded-lg border transition-all duration-200"
                            style={{
                                color: 'rgba(255,255,255,0.85)',
                                background: 'rgba(26,26,31,0.8)',
                                borderColor: 'rgba(255,255,255,0.08)',
                                backdropFilter: 'blur(16px)',
                            }}
                            onMouseEnter={(e) => {
                                ;(e.currentTarget as HTMLElement).style.borderColor = `${GOLD}0.3)`
                                ;(e.currentTarget as HTMLElement).style.color = '#c8a960'
                            }}
                            onMouseLeave={(e) => {
                                ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(255,255,255,0.08)'
                                ;(e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.85)'
                            }}
                        >
                            <Pencil size={13} /> Edit
                        </Link>
                        <button
                            onClick={handleExportPdf}
                            disabled={isExporting}
                            className="flex items-center gap-2 text-xs px-3.5 py-2 rounded-lg border transition-all duration-200"
                            style={{
                                color: isExporting ? 'rgba(255,255,255,0.4)' : 'rgba(255,255,255,0.85)',
                                background: 'rgba(26,26,31,0.8)',
                                borderColor: isExporting ? 'rgba(255,255,255,0.04)' : 'rgba(255,255,255,0.08)',
                                cursor: isExporting ? 'wait' : 'pointer',
                            }}
                        >
                            <Download size={13} /> {isExporting ? 'Generating...' : 'PDF'}
                        </button>
                    </div>
                </div>

                <div className="absolute bottom-5 left-7 right-7 z-10">
                    <p
                        className="text-xs font-mono uppercase tracking-widest mb-1.5"
                        style={{ color: `${GOLD}0.6)` }}
                    >
                        Proforma Analysis
                    </p>
                    <h1
                        className="font-display text-4xl tracking-wide"
                        style={{
                            color: 'rgba(255,255,255,0.95)',
                            textShadow: `0 0 40px ${GOLD}0.12), 0 2px 20px rgba(0,0,0,0.5)`,
                        }}
                    >
                        {deal.name}
                    </h1>
                    <p className="text-sm font-body mt-1.5 flex items-center gap-2" style={{ color: 'rgba(255,255,255,0.45)' }}>
                        {d.address || 'Address not listed'}
                        <span style={{ color: 'rgba(255,255,255,0.15)' }}>|</span>
                        {d.city_state_zip || 'Location generic'}
                    </p>
                </div>
            </motion.div>

            {/* VIABILITY BANNER */}
            <motion.div
                variants={slideInLeft}
                className="w-full flex items-center gap-3 px-5 py-3.5 rounded-xl border"
                style={{
                    background: isViable ? 'rgba(63,185,80,0.06)' : 'rgba(248,81,73,0.06)',
                    borderColor: isViable ? 'rgba(63,185,80,0.2)' : 'rgba(248,81,73,0.2)',
                    color: isViable ? '#3fb950' : '#f85149',
                }}
            >
                {isViable ? (
                    <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                ) : (
                    <AlertCircle className="w-4 h-4 flex-shrink-0 animate-pulse" />
                )}
                <span className="font-body text-sm font-medium flex-1">
                    {isViable
                        ? 'Viable — Build-to-cap spread exceeds 100bps'
                        : 'High Risk — Build-to-cap spread is below 100bps'}
                </span>
                <span
                    className="text-xs font-mono px-2 py-0.5 rounded-md"
                    style={{
                        background: isViable ? 'rgba(63,185,80,0.12)' : 'rgba(248,81,73,0.12)',
                    }}
                >
                    {spreadBps > 0 ? '+' : ''}{spreadBps.toFixed(0)} bps
                </span>
            </motion.div>

            {/* HERO METRICS — 7-card grid with LP metrics included */}
            <motion.div
                variants={staggerContainer(0.06)}
                className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3"
            >
                <MetricCard label="Project IRR" value={(cf.project_irr || 0) * 100} suffix="%" decimals={1} profile="restrained" />
                <MetricCard label="GP IRR" value={(cf.gp_irr || 0) * 100} suffix="%" decimals={1} profile="restrained" />
                <MetricCard label="LP IRR" value={(cf.lp_irr || 0) * 100} suffix="%" decimals={1} profile="restrained" />
                <MetricCard label="Proj EM" value={cf.project_em || 0} suffix="x" decimals={2} profile="restrained" />
                <MetricCard label="GP EM" value={cf.gp_em || 0} suffix="x" decimals={2} profile="restrained" />
                <MetricCard label="LP EM" value={cf.lp_em || 0} suffix="x" decimals={2} profile="restrained" />
                <MetricCard label={stabilizedYear ? `Stabilized NOI (Yr ${stabilizedYear})` : 'Stabilized NOI'} value={stabilizedNOI} prefix="$" profile="restrained" />
            </motion.div>

            {/* SOURCES & USES */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <motion.div
                    variants={fadeInUp('restrained')}
                    className="relative overflow-hidden rounded-2xl border p-6"
                    style={{
                        background: 'rgba(255,255,255,0.03)',
                        borderColor: 'rgba(255,255,255,0.06)',
                        backdropFilter: 'blur(12px)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Sources" dividerWidth="40px" />
                    <div className="space-y-0 font-body text-sm">
                        <LineItem label="Construction Loan (Max LTC)" value={formatCurrency(maxConstLoan)} />
                        {d.mezz_toggle && <LineItem label="Mezzanine Debt" value="$0" />}
                        <LineItem
                            label={`GP Equity (${(d.gp_equity_percent * 100).toFixed(0)}%)`}
                            value={formatCurrency(gpEquityCash)}
                        />
                        <LineItem
                            label={`LP Equity (${(d.lp_equity_percent * 100).toFixed(0)}%)`}
                            value={formatCurrency(lpEquityCash)}
                        />
                        <div className="pt-4 mt-2" style={{ borderTop: `1px solid ${GOLD}0.15)` }}>
                            <div className="flex justify-between items-center">
                                <span className="font-bold uppercase tracking-wide text-xs" style={{ color: '#c8a960' }}>
                                    Total Sources
                                </span>
                                <span className="font-mono font-bold text-base" style={{ color: '#c8a960' }}>
                                    {formatCurrency(totalUses)}
                                </span>
                            </div>
                        </div>
                    </div>
                </motion.div>

                <motion.div
                    variants={fadeInUp('restrained')}
                    className="relative overflow-hidden rounded-2xl border p-6"
                    style={{
                        background: 'rgba(255,255,255,0.03)',
                        borderColor: 'rgba(255,255,255,0.06)',
                        backdropFilter: 'blur(12px)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Uses" dividerWidth="40px" />
                    <div className="space-y-0 font-body text-sm">
                        <LineItem label="Land & Acquisition" value={formatCurrency(totalLand)} percent={totalUses > 0 ? totalLand / totalUses : 0} />
                        <LineItem label="Hard Costs" value={formatCurrency(totalHardCost)} percent={totalUses > 0 ? totalHardCost / totalUses : 0} />
                        <LineItem label="Soft Costs" value={formatCurrency(totalSoftCost)} percent={totalUses > 0 ? totalSoftCost / totalUses : 0} />
                        <LineItem label="Financing Costs" value={formatCurrency(financingCosts)} percent={totalUses > 0 ? financingCosts / totalUses : 0} />
                        <div className="pt-4 mt-2" style={{ borderTop: `1px solid ${GOLD}0.15)` }}>
                            <div className="flex justify-between items-center">
                                <span className="font-bold uppercase tracking-wide text-xs" style={{ color: '#c8a960' }}>
                                    Total Uses
                                </span>
                                <span className="font-mono font-bold text-base" style={{ color: '#c8a960' }}>
                                    {formatCurrency(totalUses)}
                                </span>
                            </div>
                        </div>
                    </div>
                </motion.div>
            </div>

            {/* 10-YEAR PROFORMA */}
            <motion.div
                variants={fadeInUp('restrained')}
                className="relative overflow-hidden rounded-2xl border"
                style={{
                    background: 'rgba(255,255,255,0.03)',
                    borderColor: 'rgba(255,255,255,0.06)',
                    backdropFilter: 'blur(12px)',
                }}
            >
                <div
                    className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                    style={{ background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)` }}
                />
                <div className="p-6 pb-4 border-b" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
                    <SectionHeader title="10-Year Proforma" className="!mb-0" />
                </div>
                <div className="overflow-x-auto">
                    <table className="w-full text-sm text-right font-mono">
                        <thead>
                            <tr
                                style={{
                                    background: 'rgba(255,255,255,0.02)',
                                    borderBottom: '1px solid rgba(255,255,255,0.08)',
                                }}
                            >
                                <th className="px-5 py-3.5 font-body font-medium text-left text-[11px] uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.35)' }}>
                                    Year
                                </th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.35)' }}>NOI</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.35)' }}>Debt Service</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.35)' }}>CF After Debt</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.35)' }}>LP Dist.</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.35)' }}>GP Dist.</th>
                            </tr>
                        </thead>
                        <tbody>
                            {Array.from({ length: 10 }).map((_, idx) => {
                                const noi = cf.noi?.[idx] || 0
                                const unlevered = cf.unlevered_cf?.[idx] || 0
                                const levered = cf.levered_cf?.[idx] || 0
                                const debtService = Math.abs(unlevered - levered)
                                const cfAfterDebt = levered
                                const lpDst = cf.m_lp_dist?.[idx] || 0
                                const gpDst = cf.m_gp_dist?.[idx] || 0
                                const isExit = idx === 9
                                const isEven = idx % 2 === 0

                                return (
                                    <motion.tr
                                        key={idx}
                                        initial={{ opacity: 0, y: 4 }}
                                        whileInView={{ opacity: 1, y: 0 }}
                                        viewport={{ once: true }}
                                        transition={{ delay: idx * 0.04, duration: 0.3 }}
                                        className="group cursor-default border-b transition-colors duration-150"
                                        style={{
                                            borderColor: 'rgba(255,255,255,0.04)',
                                            background: isExit
                                                ? `linear-gradient(90deg, ${GOLD}0.05), ${GOLD}0.02))`
                                                : isEven
                                                ? 'rgba(255,255,255,0.015)'
                                                : 'transparent',
                                        }}
                                        onMouseEnter={(e) => {
                                            if (!isExit)
                                                (e.currentTarget as HTMLElement).style.background =
                                                    `linear-gradient(90deg, ${GOLD}0.04), transparent)`
                                        }}
                                        onMouseLeave={(e) => {
                                            if (!isExit)
                                                (e.currentTarget as HTMLElement).style.background =
                                                    isEven ? 'rgba(255,255,255,0.015)' : 'transparent'
                                        }}
                                    >
                                        <td className="px-5 py-3.5 font-body text-left text-[13px]" style={{ color: isExit ? '#c8a960' : 'rgba(255,255,255,0.85)' }}>
                                            <span className="font-medium">Year {idx + 1}</span>
                                            {isExit && (
                                                <span
                                                    className="text-[10px] ml-2 font-bold px-1.5 py-0.5 rounded"
                                                    style={{
                                                        color: '#c8a960',
                                                        background: `${GOLD}0.1)`,
                                                    }}
                                                >
                                                    EXIT
                                                </span>
                                            )}
                                        </td>
                                        <CurrencyCell value={noi} highlight={isExit} />
                                        <td className="px-5 py-3.5 text-[13px]" style={{ color: debtService > 0 ? 'rgba(248,81,73,0.7)' : 'rgba(255,255,255,0.85)' }}>
                                            {debtService > 0 ? `(${formatCurrency(debtService)})` : '$0'}
                                        </td>
                                        <CurrencyCell value={cfAfterDebt} highlight={isExit} />
                                        <CurrencyCell value={lpDst} highlight={isExit} />
                                        <CurrencyCell value={gpDst} highlight={isExit} />
                                    </motion.tr>
                                )
                            })}
                        </tbody>
                    </table>
                </div>
            </motion.div>

            {/* DEBT & EQUITY */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <motion.div
                    variants={fadeInUp('restrained')}
                    className="relative overflow-hidden rounded-2xl border p-6"
                    style={{
                        background: 'rgba(255,255,255,0.03)',
                        borderColor: 'rgba(255,255,255,0.06)',
                        backdropFilter: 'blur(12px)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Debt Summary" dividerWidth="40px" />

                    <div className="mb-6 pb-5" style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                        <div className="flex items-center gap-2 mb-3">
                            <div className="w-1.5 h-1.5 rounded-full" style={{ background: '#c8a960' }} />
                            <h3 className="text-xs font-medium uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.55)' }}>
                                Construction Loan
                            </h3>
                        </div>
                        <div className="grid grid-cols-2 gap-4">
                            <DebtStat label="Max LTC Target" value={formatPercent(d.construction_debt.max_ltc, true)} />
                            <DebtStat label="Interest Rate" value={formatPercent(d.construction_debt.interest_rate, true)} />
                        </div>
                    </div>

                    <div>
                        <div className="flex items-center gap-2 mb-3">
                            <div className="w-1.5 h-1.5 rounded-full" style={{ background: 'rgba(255,255,255,0.3)' }} />
                            <h3 className="text-xs font-medium uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.55)' }}>
                                Permanent Loan
                            </h3>
                        </div>
                        <div className="grid grid-cols-2 gap-4">
                            <DebtStat label="Term" value={`${d.permanent_debt?.term_months || 0} Mos`} />
                            <DebtStat label="Interest Rate" value={formatPercent(d.permanent_debt?.interest_rate || 0, true)} />
                            <div className="col-span-2">
                                <span className="block text-[10px] font-body uppercase tracking-wider mb-1.5" style={{ color: 'rgba(255,255,255,0.35)' }}>
                                    Binding Constraint
                                </span>
                                <span
                                    className="text-xs px-2.5 py-1 rounded-full font-body inline-flex items-center gap-1.5"
                                    style={{
                                        color: '#c8a960',
                                        background: `${GOLD}0.08)`,
                                        border: `1px solid ${GOLD}0.15)`,
                                    }}
                                >
                                    DSCR ({d.permanent_debt?.min_dscr || 0}x)
                                </span>
                            </div>
                        </div>
                    </div>
                </motion.div>

                <motion.div
                    variants={fadeInUp('restrained')}
                    className="relative overflow-hidden rounded-2xl border p-6"
                    style={{
                        background: 'rgba(255,255,255,0.03)',
                        borderColor: 'rgba(255,255,255,0.06)',
                        backdropFilter: 'blur(12px)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Equity & Returns" dividerWidth="40px" />

                    {/* Equity bar */}
                    <div className="mb-6">
                        <div className="flex justify-between text-[10px] font-body uppercase tracking-wider mb-2" style={{ color: 'rgba(255,255,255,0.5)' }}>
                            <span>GP — {(d.gp_equity_percent * 100).toFixed(0)}%</span>
                            <span>LP — {(d.lp_equity_percent * 100).toFixed(0)}%</span>
                        </div>
                        <div
                            className="h-3 w-full rounded-full flex overflow-hidden"
                            style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.06)' }}
                        >
                            <motion.div
                                initial={{ width: 0 }}
                                whileInView={{ width: `${d.gp_equity_percent * 100}%` }}
                                viewport={{ once: true }}
                                transition={{ duration: 0.8, delay: 0.3 }}
                                className="h-full rounded-l-full"
                                style={{
                                    background: `linear-gradient(90deg, #c8a960, ${GOLD}0.7))`,
                                    boxShadow: `0 0 8px ${GOLD}0.3)`,
                                }}
                            />
                            <motion.div
                                initial={{ width: 0 }}
                                whileInView={{ width: `${d.lp_equity_percent * 100}%` }}
                                viewport={{ once: true }}
                                transition={{ duration: 0.8, delay: 0.5 }}
                                className="h-full rounded-r-full"
                                style={{
                                    background: 'rgba(255,255,255,0.08)',
                                }}
                            />
                        </div>
                        <div className="flex justify-between mt-1.5 text-[10px] font-mono" style={{ color: 'rgba(255,255,255,0.35)' }}>
                            <span>{formatCurrency(gpEquityCash)}</span>
                            <span>{formatCurrency(lpEquityCash)}</span>
                        </div>
                    </div>

                    <div className="space-y-3">
                        <ReturnRow label="LP Return" irr={cf.lp_irr || 0} em={cf.lp_em || 0} />
                        <ReturnRow label="GP Return" irr={cf.gp_irr || 0} em={cf.gp_em || 0} />
                        <div
                            className="flex justify-between items-center px-3 py-2 rounded-lg mt-2"
                            style={{ background: 'rgba(255,255,255,0.02)' }}
                        >
                            <span className="text-xs font-body" style={{ color: 'rgba(255,255,255,0.35)' }}>
                                Refi Proceeds Split (GP)
                            </span>
                            <span className="text-xs font-mono" style={{ color: 'rgba(255,255,255,0.55)' }}>
                                {formatPercent(d.gp_refi_percent || 0, true)}
                            </span>
                        </div>
                    </div>
                </motion.div>
            </div>

            {/* CHARTS — Cash Flow Bar + Uses Donut */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* 10-Year Cash Flow Bar Chart */}
                <motion.div
                    variants={fadeInUp('restrained')}
                    className="relative overflow-hidden rounded-2xl border p-6"
                    style={{
                        background: 'rgba(255,255,255,0.03)',
                        borderColor: 'rgba(255,255,255,0.06)',
                        backdropFilter: 'blur(12px)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Cash Flow Overview" dividerWidth="40px" />
                    <ResponsiveContainer width="100%" height={280}>
                        <BarChart
                            data={Array.from({ length: 10 }, (_, i) => ({
                                year: `Y${i + 1}`,
                                noi: cf.noi?.[i] || 0,
                                cfAfterDebt: cf.levered_cf?.[i] || 0,
                            }))}
                            margin={{ top: 8, right: 4, left: 4, bottom: 0 }}
                        >
                            <XAxis
                                dataKey="year"
                                tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }}
                                axisLine={false}
                                tickLine={false}
                            />
                            <YAxis
                                tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }}
                                axisLine={false}
                                tickLine={false}
                                tickFormatter={(v: number) =>
                                    Math.abs(v) >= 1_000_000
                                        ? `$${(v / 1_000_000).toFixed(1)}M`
                                        : `$${(v / 1_000).toFixed(0)}K`
                                }
                            />
                            <Tooltip
                                contentStyle={{
                                    background: 'rgba(17,17,20,0.95)',
                                    border: '1px solid rgba(200,169,96,0.2)',
                                    borderRadius: 8,
                                    color: 'rgba(255,255,255,0.9)',
                                    fontSize: 12,
                                }}
                                formatter={(value, name) => [
                                    formatCurrency(Number(value)),
                                    name === 'noi' ? 'NOI' : 'CF After Debt',
                                ]}
                                labelStyle={{ color: 'rgba(255,255,255,0.5)' }}
                            />
                            <Bar
                                dataKey="noi"
                                name="noi"
                                fill="#c8a960"
                                radius={[4, 4, 0, 0]}
                            />
                            <Bar
                                dataKey="cfAfterDebt"
                                name="cfAfterDebt"
                                fill="rgba(255,255,255,0.3)"
                                radius={[4, 4, 0, 0]}
                            />
                        </BarChart>
                    </ResponsiveContainer>
                </motion.div>

                {/* Uses Breakdown Donut Chart */}
                <motion.div
                    variants={fadeInUp('restrained')}
                    className="relative overflow-hidden rounded-2xl border p-6"
                    style={{
                        background: 'rgba(255,255,255,0.03)',
                        borderColor: 'rgba(255,255,255,0.06)',
                        backdropFilter: 'blur(12px)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Uses Breakdown" dividerWidth="40px" />
                    <ResponsiveContainer width="100%" height={280}>
                        <PieChart>
                            <Pie
                                data={[
                                    { name: 'Land & Acquisition', value: totalLand },
                                    { name: 'Hard Costs', value: totalHardCost },
                                    { name: 'Soft Costs', value: totalSoftCost },
                                    { name: 'Financing', value: financingCosts },
                                ]}
                                cx="50%"
                                cy="45%"
                                innerRadius={65}
                                outerRadius={95}
                                paddingAngle={0}
                                dataKey="value"
                                stroke="rgba(10,10,12,1)"
                                strokeWidth={2}
                            >
                                {['#c8a960', 'rgba(200,169,96,0.6)', 'rgba(200,169,96,0.35)', 'rgba(255,255,255,0.15)'].map(
                                    (color, index) => (
                                        <Cell key={`cell-${index}`} fill={color} />
                                    )
                                )}
                            </Pie>
                            <Tooltip
                                contentStyle={{
                                    background: 'rgba(17,17,20,0.95)',
                                    border: '1px solid rgba(200,169,96,0.2)',
                                    borderRadius: 8,
                                    color: 'rgba(255,255,255,0.9)',
                                    fontSize: 12,
                                }}
                                formatter={(value) => [formatCurrency(Number(value))]}
                            />
                            <Legend
                                verticalAlign="bottom"
                                iconType="circle"
                                iconSize={8}
                                formatter={(value: string) => {
                                    const items: Record<string, number> = {
                                        'Land & Acquisition': totalLand,
                                        'Hard Costs': totalHardCost,
                                        'Soft Costs': totalSoftCost,
                                        Financing: financingCosts,
                                    }
                                    const pct = totalUses > 0 ? ((items[value] || 0) / totalUses * 100).toFixed(1) : '0.0'
                                    return (
                                        <span style={{ color: 'rgba(255,255,255,0.6)', fontSize: 11 }}>
                                            {value} ({pct}%)
                                        </span>
                                    )
                                }}
                            />
                            {/* Center text */}
                            <text
                                x="50%"
                                y="43%"
                                textAnchor="middle"
                                dominantBaseline="central"
                                style={{ fill: '#c8a960', fontSize: 14, fontFamily: 'var(--font-mono, monospace)', fontWeight: 600 }}
                            >
                                {formatCurrency(totalUses)}
                            </text>
                            <text
                                x="50%"
                                y="51%"
                                textAnchor="middle"
                                dominantBaseline="central"
                                style={{ fill: 'rgba(255,255,255,0.35)', fontSize: 10 }}
                            >
                                Total Uses
                            </text>
                        </PieChart>
                    </ResponsiveContainer>
                </motion.div>
            </div>

            {/* SENSITIVITY TABLE */}
            {stabilizedNOI > 0 && (d.exit_cap_rate || 0) > 0 && (
                <motion.div
                    variants={fadeInUp('restrained')}
                    className="relative overflow-hidden rounded-2xl border"
                    style={{
                        background: 'rgba(255,255,255,0.02)',
                        borderColor: 'rgba(255,255,255,0.06)',
                        backdropFilter: 'blur(12px)',
                        WebkitBackdropFilter: 'blur(12px)',
                    }}
                >
                    <div className="px-6 py-4 border-b" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
                        <h2 className="font-display text-lg" style={{ color: 'rgba(255,255,255,0.92)' }}>
                            Sensitivity Analysis
                        </h2>
                        <p className="text-[11px] font-body mt-1" style={{ color: 'rgba(255,255,255,0.35)' }}>
                            Implied property value across NOI and Cap Rate scenarios
                        </p>
                    </div>
                    <div className="overflow-x-auto p-4">
                        {(() => {
                            const baseNOI = stabilizedNOI
                            const baseCap = d.exit_cap_rate || 0.055
                            const noiOffsets = [-0.10, -0.05, 0, 0.05, 0.10]
                            const capOffsets = [-0.005, -0.0025, 0, 0.0025, 0.005]
                            const noiRows = noiOffsets.map(o => baseNOI * (1 + o))
                            const capCols = capOffsets.map(o => baseCap + o)

                            return (
                                <table className="w-full table-fixed text-[12px]">
                                    <thead>
                                        <tr>
                                            <th
                                                className="px-3 py-2.5 text-left font-body font-semibold uppercase tracking-wider"
                                                style={{ color: 'rgba(255,255,255,0.3)', width: '18%' }}
                                            >
                                                NOI \ Cap Rate
                                            </th>
                                            {capCols.map((cap, ci) => (
                                                <th
                                                    key={ci}
                                                    className="px-3 py-2.5 text-right font-mono"
                                                    style={{
                                                        color: capOffsets[ci] === 0 ? '#c8a960' : 'rgba(255,255,255,0.35)',
                                                        fontWeight: capOffsets[ci] === 0 ? 600 : 400,
                                                    }}
                                                >
                                                    {(cap * 100).toFixed(2)}%
                                                </th>
                                            ))}
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {noiRows.map((noi, ri) => (
                                            <tr
                                                key={ri}
                                                className="border-t"
                                                style={{ borderColor: 'rgba(255,255,255,0.04)' }}
                                            >
                                                <td
                                                    className="px-3 py-2.5 font-mono text-left"
                                                    style={{
                                                        color: noiOffsets[ri] === 0 ? '#c8a960' : 'rgba(255,255,255,0.5)',
                                                        fontWeight: noiOffsets[ri] === 0 ? 600 : 400,
                                                    }}
                                                >
                                                    {formatCurrency(noi)}
                                                </td>
                                                {capCols.map((cap, ci) => {
                                                    const isBase = noiOffsets[ri] === 0 && capOffsets[ci] === 0
                                                    const value = cap > 0 ? noi / cap : 0
                                                    return (
                                                        <td
                                                            key={ci}
                                                            className="px-3 py-2.5 font-mono text-right"
                                                            style={{
                                                                color: isBase ? '#c8a960' : 'rgba(255,255,255,0.7)',
                                                                fontWeight: isBase ? 600 : 400,
                                                                background: isBase ? 'rgba(200,169,96,0.1)' : 'transparent',
                                                                borderRadius: isBase ? '6px' : undefined,
                                                                boxShadow: isBase ? 'inset 0 0 0 1px rgba(200,169,96,0.25)' : undefined,
                                                            }}
                                                        >
                                                            {formatCurrency(value)}
                                                        </td>
                                                    )
                                                })}
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            )
                        })()}
                    </div>
                </motion.div>
            )}
        </motion.div>
    )
}

// --- Helper Components ---

function LineItem({ label, value, percent }: { label: string; value: string; percent?: number }) {
    return (
        <div
            className="flex justify-between items-center py-2.5 border-b transition-colors duration-150 group"
            style={{ borderColor: 'rgba(255,255,255,0.04)' }}
            onMouseEnter={(e) => {
                ;(e.currentTarget as HTMLElement).style.background = 'rgba(255,255,255,0.02)'
            }}
            onMouseLeave={(e) => {
                ;(e.currentTarget as HTMLElement).style.background = 'transparent'
            }}
        >
            <span
                className="transition-colors duration-150"
                style={{ color: 'rgba(255,255,255,0.55)' }}
            >
                {label}
            </span>
            <span className="flex items-center gap-3">
                {percent !== undefined && (
                    <span className="text-[10px] font-body" style={{ color: 'rgba(255,255,255,0.25)' }}>
                        {(percent * 100).toFixed(1)}%
                    </span>
                )}
                <span className="font-mono text-[13px]" style={{ color: 'rgba(255,255,255,0.9)' }}>
                    {value}
                </span>
            </span>
        </div>
    )
}

function CurrencyCell({ value, highlight }: { value: number; highlight?: boolean }) {
    const isNeg = value < 0
    return (
        <td
            className="px-5 py-3.5 text-[13px]"
            style={{ color: isNeg ? '#f85149' : highlight ? '#c8a960' : 'rgba(255,255,255,0.85)' }}
        >
            {isNeg ? `(${formatCurrency(Math.abs(value))})` : formatCurrency(value)}
        </td>
    )
}

function DebtStat({ label, value }: { label: string; value: string }) {
    return (
        <div>
            <span className="block text-[10px] font-body uppercase tracking-wider mb-1" style={{ color: 'rgba(255,255,255,0.35)' }}>
                {label}
            </span>
            <span className="text-sm font-mono" style={{ color: 'rgba(255,255,255,0.9)' }}>
                {value}
            </span>
        </div>
    )
}

function ReturnRow({ label, irr, em }: { label: string; irr: number; em: number }) {
    return (
        <div
            className="flex justify-between items-center p-3 rounded-lg border transition-colors duration-200"
            style={{
                background: 'rgba(10,10,12,0.3)',
                borderColor: 'rgba(255,255,255,0.06)',
            }}
            onMouseEnter={(e) => {
                ;(e.currentTarget as HTMLElement).style.borderColor = `${GOLD}0.15)`
            }}
            onMouseLeave={(e) => {
                ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(255,255,255,0.06)'
            }}
        >
            <span className="font-body text-sm" style={{ color: 'rgba(255,255,255,0.85)' }}>
                {label}
            </span>
            <div className="flex items-center gap-4">
                <span className="font-mono text-sm" style={{ color: '#c8a960' }}>
                    {formatPercent(irr, true)} IRR
                </span>
                <span className="text-xs font-mono" style={{ color: 'rgba(255,255,255,0.4)' }}>
                    {formatMultiple(em)}
                </span>
            </div>
        </div>
    )
}
