'use client'

import { useState } from 'react'
import Image from 'next/image'
import { useRouter } from 'next/navigation'
import { ArrowLeft, AlertCircle, RefreshCw, Building2, TrendingUp, DollarSign, Landmark, BarChart3, Download, Pencil, FileSpreadsheet } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { staggerContainer, fadeInUp, GOLD } from '@/lib/motion'
import { MetricCard } from '@/components/ui/MetricCard'
import { GoldButton } from '@/components/ui/GoldButton'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { SectionHeader } from '@/components/ui/SectionHeader'
import { ImageLightbox } from '@/components/ui/ImageLightbox'
import { LegalDisclaimer } from '@/components/ui/LegalDisclaimer'
import { WaterfallBreakdown } from '@/components/ui/WaterfallBreakdown'
import { MathVerified } from '@/components/ui/MathVerified'
import { OutputFlags } from '@/components/ui/OutputFlags'
import { api } from '@/lib/api'
import { formatCurrency, formatPercent } from '@/lib/formatters'

// ─── Helper ───────────────────────────────────────────────────────────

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

function StatRow({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
    return (
        <div className="flex justify-between items-center py-2 border-b" style={{ borderColor: '#E8E5DF' }}>
            <span className="text-sm font-body" style={{ color: '#6B6B6B' }}>{label}</span>
            <span
                className="text-sm font-mono font-medium"
                style={{ color: highlight ? '#c8a960' : '#1A1A1A' }}
            >
                {value}
            </span>
        </div>
    )
}

// ─── Main Component ───────────────────────────────────────────────────

export default function RefinanceResults({ dealId }: { dealId: string }) {
    const router = useRouter()
    const [lightboxIndex, setLightboxIndex] = useState<number | null>(null)
    const [isExportingExcel, setIsExportingExcel] = useState(false)

    const handleExportExcel = async () => {
        if (isExportingExcel) return
        try {
            setIsExportingExcel(true)
            await api.downloadBlob(
                `/api/v1/deals/${dealId}/export-excel`,
                `Refinance_DealLens.xlsx`,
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
                    The refinance engine encountered an error.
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

    const cf = calcResponse.data
    const pnl = cf.pnl || {}
    const loan = cf.loan_sizing || {}
    const proj = cf.projection || {}
    const years = proj.years || []
    const disp = cf.disposition || null
    const refiInputs = deal.proforma_data?.refinance || {}
    const propInfo = refiInputs.property_info || {}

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
                    <button
                        onClick={() => router.push('/dashboard')}
                        className="flex items-center gap-1.5 text-xs font-mono mb-4 transition-colors"
                        style={{ color: '#8A8A8A' }}
                    >
                        <ArrowLeft size={14} /> Back to Dashboard
                    </button>
                    <div className="flex items-center gap-2 mb-4">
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
                        {deal.name || 'Refinance Deal'}
                    </h1>
                    <div className="flex items-center gap-3">
                        <p className="text-sm font-body" style={{ color: '#8A8A8A' }}>
                            {propInfo.address && `${propInfo.address}, `}{propInfo.city}{propInfo.state && `, ${propInfo.state}`} {propInfo.zip_code}
                        </p>
                        <MathVerified crossValidation={calcResponse?.cross_validation} />
                    </div>
                    <div className="flex items-center gap-2 mt-3">
                        <span
                            className="text-[10px] font-mono px-2 py-0.5 rounded-full uppercase tracking-wider"
                            style={{ background: 'rgba(200,169,96,0.12)', color: '#c8a960', border: '1px solid rgba(200,169,96,0.2)' }}
                        >
                            Stabilized Refinance
                        </span>
                        <span
                            className="text-[10px] font-mono px-2 py-0.5 rounded-full"
                            style={{ background: '#F8F7F4', color: '#8A8A8A' }}
                        >
                            {loan.constraining_factor} Constrained
                        </span>
                    </div>

                    {/* Output Flags — unusual results */}
                    <OutputFlags flags={calcResponse?.output_flags} />

                    {/* Property Images */}
                    {(deal?.proforma_data?.property_images?.length > 0) && (
                        <div className="flex gap-3 mt-5 overflow-x-auto pb-1">
                            {deal.proforma_data.property_images.map((url: string, idx: number) => (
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

            {/* HERO METRICS */}
            <motion.div variants={fadeInUp('restrained')} className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <MetricCard label="NOI" value={Math.round(pnl.noi || 0)} prefix="$" />
                <MetricCard label="Property Value" value={Math.round(loan.property_value || 0)} prefix="$" />
                <MetricCard label="Loan Amount" value={Math.round(loan.final_loan || 0)} prefix="$" />
                <MetricCard label="DSCR" value={loan.actual_dscr || 0} suffix="x" decimals={2} />
            </motion.div>

            {/* P&L + LOAN SIZING */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <GlassPanel title="P&L Summary" icon={<TrendingUp size={18} />}>
                    <StatRow label="Residential GPR" value={formatCurrency(pnl.residential_gpr || 0)} />
                    <StatRow label="Residential Vacancy" value={formatCurrency(-(pnl.residential_vacancy || 0))} />
                    <StatRow label="Residential EGI" value={formatCurrency(pnl.residential_egi || 0)} />
                    <div className="h-2" />
                    <StatRow label="Commercial GPR" value={formatCurrency(pnl.commercial_gpr || 0)} />
                    <StatRow label="Commercial Vacancy" value={formatCurrency(-(pnl.commercial_vacancy || 0))} />
                    <StatRow label="Commercial EGI" value={formatCurrency(pnl.commercial_egi || 0)} />
                    <div className="h-2" />
                    <StatRow label="Other Income (Net)" value={formatCurrency(pnl.other_income_net || 0)} />
                    <StatRow label="Total EGI" value={formatCurrency(pnl.total_egi || 0)} highlight />
                    <div className="h-2" />
                    <StatRow label="Management Fee" value={formatCurrency(-(pnl.management_fee || 0))} />
                    <StatRow label="Total OpEx" value={formatCurrency(-(pnl.total_opex || 0))} />
                    <StatRow label="Net Operating Income" value={formatCurrency(pnl.noi || 0)} highlight />
                </GlassPanel>

                <GlassPanel title="Loan Sizing" icon={<Landmark size={18} />}>
                    <StatRow label="Cap Rate" value={formatPercent(loan.actual_ltv ? (refiInputs.loan_assumptions?.cap_rate || 0) : 0, true)} />
                    <StatRow label="Underwritten Value" value={formatCurrency(loan.property_value || 0)} />
                    <div className="h-2" />
                    <StatRow label="LTV Loan" value={formatCurrency(loan.ltv_loan || 0)} />
                    <StatRow label="DSCR Loan" value={formatCurrency(loan.dscr_loan || 0)} />
                    <StatRow label="Debt Yield Loan" value={formatCurrency(loan.dy_loan || 0)} />
                    <StatRow label="Constraining Factor" value={loan.constraining_factor || 'N/A'} highlight />
                    <StatRow label="Final Loan Amount" value={formatCurrency(loan.final_loan || 0)} highlight />
                    <div className="h-2" />
                    <StatRow label="Interest Rate" value={formatPercent(refiInputs.loan_assumptions?.interest_rate || 0, true)} />
                    <StatRow label="Amortization" value={`${refiInputs.loan_assumptions?.amortization_years || 30} Yrs`} />
                    <StatRow label="Loan Term" value={`${refiInputs.loan_assumptions?.term_years || 5} Yrs`} />
                    {loan.interest_only && <StatRow label="I/O Period" value={`${loan.io_period_months} Months`} />}
                    <StatRow label="Annual Debt Service" value={formatCurrency(loan.annual_debt_service || 0)} />
                    <StatRow label="Monthly Payment" value={formatCurrency(loan.monthly_payment || 0)} />
                    {(loan.origination_fee || 0) > 0 && (
                        <StatRow
                            label={`Origination Fee (${formatPercent(loan.origination_fee_percent || 0, true)})`}
                            value={formatCurrency(loan.origination_fee || 0)}
                        />
                    )}
                    <StatRow label="Actual LTV" value={formatPercent(loan.actual_ltv || 0, true)} />
                    <StatRow label="Actual DSCR" value={`${(loan.actual_dscr || 0).toFixed(2)}x`} />
                    <StatRow label="Actual Debt Yield" value={formatPercent(loan.actual_dy || 0, true)} />
                </GlassPanel>
            </div>

            {/* PROJECTION TABLE */}
            {years.length > 0 && (
                <motion.div variants={fadeInUp('restrained')}>
                    <SectionHeader title="Cash Flow Projection" subtitle={`${years.length}-Year Projection`} />
                    <div
                        className="rounded-2xl border overflow-hidden mt-4"
                        style={{
                            background: '#FFFFFF',
                            borderColor: '#E5E2DC',
                            boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                        }}
                    >
                        <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                                <thead>
                                    <tr style={{ borderBottom: '1px solid #E8E5DF', background: '#F5EFE0' }}>
                                        {['Year', 'NOI', 'Debt Service', 'CFADS', 'DSCR', 'Ending Bal.'].map((h) => (
                                            <th
                                                key={h}
                                                className="px-4 py-3 text-left text-[11px] uppercase tracking-wider font-mono"
                                                style={{ color: '#8A8A8A' }}
                                            >
                                                {h}
                                            </th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {years.map((yr: any, idx: number) => (
                                        <tr
                                            key={yr.year}
                                            style={{
                                                borderBottom: '1px solid #E8E5DF',
                                                background: idx % 2 === 0 ? 'transparent' : '#FAFAF8',
                                            }}
                                        >
                                            <td className="px-4 py-3 font-mono text-sm" style={{ color: '#c8a960' }}>
                                                Y{yr.year}
                                            </td>
                                            <td className="px-4 py-3 font-mono text-sm" style={{ color: '#1A1A1A' }}>
                                                {formatCurrency(yr.noi)}
                                            </td>
                                            <td className="px-4 py-3 font-mono text-sm" style={{ color: '#6B6B6B' }}>
                                                {formatCurrency(yr.debt_service)}
                                            </td>
                                            <td className="px-4 py-3 font-mono text-sm" style={{ color: yr.cfads >= 0 ? '#2E7D32' : '#C62828' }}>
                                                {formatCurrency(yr.cfads)}
                                            </td>
                                            <td className="px-4 py-3 font-mono text-sm" style={{ color: yr.dscr >= 1.25 ? '#2E7D32' : '#C62828' }}>
                                                {yr.dscr.toFixed(2)}x
                                            </td>
                                            <td className="px-4 py-3 font-mono text-sm" style={{ color: '#1A1A1A' }}>
                                                {formatCurrency(yr.ending_balance)}
                                            </td>
                                        </tr>
                                    ))}
                                    {/* Balloon row */}
                                    {proj.balloon_payment > 0 && (
                                        <tr style={{ borderTop: '2px solid rgba(200,169,96,0.2)' }}>
                                            <td className="px-4 py-3 font-mono text-sm" style={{ color: '#c8a960' }} colSpan={5}>
                                                Balloon Payment at Maturity
                                            </td>
                                            <td className="px-4 py-3 font-mono text-sm font-medium" style={{ color: '#c8a960' }}>
                                                {formatCurrency(proj.balloon_payment)}
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* DISPOSITION (if present) */}
            {disp && (
                <motion.div variants={fadeInUp('restrained')}>
                    <SectionHeader title="Disposition Analysis" subtitle="Sale Proceeds & Net Return" />
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-4">
                        <GlassPanel title="Sale Proceeds" icon={<DollarSign size={18} />}>
                            <StatRow label="Gross Sale Price" value={formatCurrency(disp.gross_sale_price || 0)} />
                            <StatRow label="Selling Costs (7%)" value={formatCurrency(-(disp.selling_costs || 0))} />
                            <StatRow label="Net Sale Price" value={formatCurrency(disp.net_sale_price || 0)} highlight />
                        </GlassPanel>
                        <GlassPanel title="Net Proceeds" icon={<BarChart3 size={18} />}>
                            <StatRow label="Broker Fee" value={formatCurrency(-(disp.broker_fee || 0))} />
                            <StatRow label="Lender Fee" value={formatCurrency(-(disp.lender_fee || 0))} />
                            <StatRow label="Pre-pay Penalty" value={formatCurrency(-(disp.prepay_penalty || 0))} />
                            <StatRow label="Loan Balance Payoff" value={formatCurrency(-(disp.current_loan_balance || 0))} />
                            <StatRow label="Net Proceeds" value={formatCurrency(disp.net_proceeds || 0)} highlight />
                        </GlassPanel>
                    </div>
                </motion.div>
            )}

            {/* Image Lightbox */}
            {lightboxIndex !== null && (deal?.proforma_data?.property_images?.length > 0) && (
                <ImageLightbox
                    images={deal.proforma_data.property_images}
                    initialIndex={lightboxIndex}
                    onClose={() => setLightboxIndex(null)}
                />
            )}

            {cf.waterfall_breakdown && <WaterfallBreakdown breakdown={cf.waterfall_breakdown} />}

            <LegalDisclaimer />
        </motion.div>
    )
}
