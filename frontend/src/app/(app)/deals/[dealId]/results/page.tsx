'use client'

import { use, useState } from 'react'
import Image from 'next/image'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { ArrowLeft, AlertCircle, CheckCircle2, RefreshCw, Pencil, Download, Building2, TrendingUp, TrendingDown, FileSpreadsheet } from 'lucide-react'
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
import FixFlipResults from './fix-flip-results'
import { ImageLightbox } from '@/components/ui/ImageLightbox'
import { LegalDisclaimer } from '@/components/ui/LegalDisclaimer'
import { WaterfallBreakdown } from '@/components/ui/WaterfallBreakdown'
import { MathVerified } from '@/components/ui/MathVerified'
import { OutputFlags } from '@/components/ui/OutputFlags'
import DocumentsTab from './DocumentsTab'
import NotesTab from './NotesTab'
import ScenariosTab from './ScenariosTab'
import RiskAnalysisTab from './RiskAnalysisTab'

type WorkspaceTab = 'results' | 'documents' | 'notes' | 'scenarios' | 'risk_analysis'

export default function DealResultsPage({ params }: { params: Promise<{ dealId: string }> }) {
    const router = useRouter()
    const unwrappedParams = use(params)
    const dealId = unwrappedParams.dealId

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

    const [lightboxIndex, setLightboxIndex] = useState<number | null>(null)
    const [activeTab, setActiveTab] = useState<WorkspaceTab>('results')
    const [docCount, setDocCount] = useState(0)
    const [noteCount, setNoteCount] = useState(0)
    const [isExportingExcel, setIsExportingExcel] = useState(false)

    const handleExportExcel = async () => {
        if (isExportingExcel) return
        try {
            setIsExportingExcel(true)
            const safeTitle = (deal?.title || 'deal').replace(/\s+/g, '_')
            await api.downloadBlob(
                `/api/v1/deals/${dealId}/export-excel`,
                `${safeTitle}_DealLens.xlsx`,
            )
        } catch (err) {
            const msg = err instanceof Error ? err.message : 'Export failed'
            alert(`Excel export failed: ${msg}`)
        } finally {
            setIsExportingExcel(false)
        }
    }

    // Route to refinance results if deal type is refinance
    const dealType = deal?.proforma_data?.deal_type
    if (!isDealLoading && !isDealError && dealType === 'refinance') {
        return (
            <div>
                <WorkspaceTabs activeTab={activeTab} onTabChange={setActiveTab} docCount={docCount} noteCount={noteCount} />
                {activeTab === 'results' && <RefinanceResults dealId={dealId} />}
                {activeTab === 'scenarios' && <ScenariosTab dealId={dealId} deal={deal} calcResponse={calcResponse} />}
                {activeTab === 'risk_analysis' && <RiskAnalysisTab dealId={dealId} deal={deal} />}
                {activeTab === 'documents' && <DocumentsTab dealId={dealId} onCountChange={setDocCount} />}
                {activeTab === 'notes' && <NotesTab dealId={dealId} onCountChange={setNoteCount} />}
            </div>
        )
    }
    if (!isDealLoading && !isDealError && (dealType === 'fix_and_flip' || dealType === 'fix_flip')) {
        return (
            <div>
                <WorkspaceTabs activeTab={activeTab} onTabChange={setActiveTab} docCount={docCount} noteCount={noteCount} />
                {activeTab === 'results' && <FixFlipResults dealId={dealId} />}
                {activeTab === 'scenarios' && <ScenariosTab dealId={dealId} deal={deal} calcResponse={calcResponse} />}
                {activeTab === 'risk_analysis' && <RiskAnalysisTab dealId={dealId} deal={deal} />}
                {activeTab === 'documents' && <DocumentsTab dealId={dealId} onCountChange={setDocCount} />}
                {activeTab === 'notes' && <NotesTab dealId={dealId} onCountChange={setNoteCount} />}
            </div>
        )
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
                    style={{ background: '#F8F7F4', borderColor: '#E5E2DC' }}
                />
                {/* Viability skeleton */}
                <div
                    className="h-14 rounded-xl border animate-pulse"
                    style={{ background: '#F8F7F4', borderColor: '#E5E2DC' }}
                />
                {/* Metrics skeleton */}
                <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
                    {[1, 2, 3, 4, 5, 6, 7].map((i) => (
                        <div
                            key={i}
                            className="h-28 rounded-xl border animate-pulse"
                            style={{
                                background: '#F8F7F4',
                                borderColor: '#E5E2DC',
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
                            style={{ background: '#F8F7F4', borderColor: '#E5E2DC' }}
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
        <div>
        <WorkspaceTabs activeTab={activeTab} onTabChange={setActiveTab} docCount={docCount} noteCount={noteCount} />
        {activeTab === 'documents' && <DocumentsTab dealId={dealId} onCountChange={setDocCount} />}
        {activeTab === 'notes' && <NotesTab dealId={dealId} onCountChange={setNoteCount} />}
        {activeTab === 'scenarios' && <ScenariosTab dealId={dealId} deal={deal} calcResponse={calcResponse} />}
        {activeTab === 'risk_analysis' && <RiskAnalysisTab dealId={dealId} deal={deal} />}
        {activeTab === 'results' && (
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
                style={{
                    borderColor: '#E5E2DC',
                    background: '#FFFFFF',
                    boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                }}
            >
                {/* Top gold gradient line */}
                <div
                    className="absolute top-0 left-0 right-0 h-px z-10"
                    style={{ background: `linear-gradient(90deg, transparent 5%, rgba(200,169,96,0.4), transparent 95%)` }}
                />

                {/* Subtle warm background */}
                <div
                    className="absolute inset-0 z-0"
                    style={{
                        background: `radial-gradient(ellipse at 30% 20%, rgba(200,169,96,0.06), transparent 60%), radial-gradient(ellipse at 70% 80%, rgba(244,242,237,1), transparent 50%)`,
                    }}
                />
                <div className="absolute inset-0 z-0 bg-gradient-to-t from-white via-white/70 to-transparent" />

                <div className="h-[220px] w-full flex items-center justify-center relative">
                    <Building2 size={64} style={{ color: '#E5E2DC' }} />
                </div>

                <div className="absolute top-5 left-6 right-6 flex justify-between items-start z-10">
                    <Link
                        href="/dashboard"
                        className="flex items-center gap-2 text-xs font-mono px-3 py-1.5 rounded-full border transition-all duration-200"
                        style={{
                            color: '#6B6B6B',
                            background: 'rgba(255,255,255,0.9)',
                            borderColor: '#E5E2DC',
                        }}
                        onMouseEnter={(e) => {
                            ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(200,169,96,0.5)'
                            ;(e.currentTarget as HTMLElement).style.color = '#A88B3D'
                        }}
                        onMouseLeave={(e) => {
                            ;(e.currentTarget as HTMLElement).style.borderColor = '#E5E2DC'
                            ;(e.currentTarget as HTMLElement).style.color = '#6B6B6B'
                        }}
                    >
                        <ArrowLeft size={14} /> Dashboard
                    </Link>
                    <div className="flex gap-2">
                        <Link
                            href={`/deals/${dealId}/edit`}
                            className="flex items-center gap-2 text-xs px-3.5 py-2 rounded-lg border transition-all duration-200"
                            style={{
                                color: '#1A1A1A',
                                background: 'rgba(255,255,255,0.9)',
                                borderColor: '#E5E2DC',
                            }}
                            onMouseEnter={(e) => {
                                ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(200,169,96,0.5)'
                                ;(e.currentTarget as HTMLElement).style.color = '#A88B3D'
                            }}
                            onMouseLeave={(e) => {
                                ;(e.currentTarget as HTMLElement).style.borderColor = '#E5E2DC'
                                ;(e.currentTarget as HTMLElement).style.color = '#1A1A1A'
                            }}
                        >
                            <Pencil size={13} /> Edit
                        </Link>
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
                            onMouseEnter={(e) => {
                                ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(200,169,96,0.5)'
                                ;(e.currentTarget as HTMLElement).style.color = '#A88B3D'
                            }}
                            onMouseLeave={(e) => {
                                ;(e.currentTarget as HTMLElement).style.borderColor = '#E5E2DC'
                                ;(e.currentTarget as HTMLElement).style.color = '#1A1A1A'
                            }}
                        >
                            <Download size={13} /> Export PDF
                        </a>
                        {(dealType === 'ground_up' || dealType === 'value_add') && (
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
                                onMouseEnter={(e) => {
                                    if (isExportingExcel) return
                                    ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(200,169,96,0.5)'
                                    ;(e.currentTarget as HTMLElement).style.color = '#A88B3D'
                                }}
                                onMouseLeave={(e) => {
                                    ;(e.currentTarget as HTMLElement).style.borderColor = '#E5E2DC'
                                    ;(e.currentTarget as HTMLElement).style.color = '#1A1A1A'
                                }}
                            >
                                <FileSpreadsheet size={13} />
                                {isExportingExcel ? 'Generating…' : 'Export Excel'}
                            </button>
                        )}
                    </div>
                </div>

                <div className="absolute bottom-5 left-7 right-7 z-10">
                    <p
                        className="text-xs font-mono uppercase tracking-widest mb-1.5"
                        style={{ color: '#A88B3D' }}
                    >
                        Proforma Analysis
                    </p>
                    <h1
                        className="font-display text-4xl tracking-wide"
                        style={{
                            color: '#1A1A1A',
                        }}
                    >
                        {deal.name}
                    </h1>
                    <div className="flex items-center gap-3 mt-1.5">
                        <p className="text-sm font-body flex items-center gap-2" style={{ color: '#8A8A8A' }}>
                            {d.address || 'Address not listed'}
                            <span style={{ color: '#E5E2DC' }}>|</span>
                            {d.city_state_zip || 'Location generic'}
                        </p>
                        <MathVerified crossValidation={calcResponse?.cross_validation} />
                    </div>
                </div>
            </motion.div>

            {/* OUTPUT FLAGS — unusual results that need review */}
            <OutputFlags flags={calcResponse?.output_flags} />

            {/* PROPERTY IMAGES */}
            {(deal?.proforma_data?.property_images?.length > 0) && (
                <motion.div variants={fadeInUp('restrained')} className="flex gap-3 overflow-x-auto pb-1">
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
                </motion.div>
            )}

            {/* VIABILITY BANNER */}
            <motion.div
                variants={slideInLeft}
                className="w-full flex items-center gap-3 px-5 py-3.5 rounded-xl border"
                style={{
                    background: isViable ? 'rgba(46,125,50,0.06)' : 'rgba(198,40,40,0.06)',
                    borderColor: isViable ? 'rgba(46,125,50,0.2)' : 'rgba(198,40,40,0.2)',
                    color: isViable ? '#2E7D32' : '#C62828',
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
                        background: isViable ? 'rgba(46,125,50,0.12)' : 'rgba(198,40,40,0.12)',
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
                <MetricCard label="Project IRR" value={cf.project_irr != null ? cf.project_irr * 100 : 0} suffix={cf.project_irr != null ? "%" : " N/A"} decimals={cf.project_irr != null ? 1 : 0} profile="restrained" />
                <MetricCard label="GP IRR" value={cf.gp_irr != null ? cf.gp_irr * 100 : 0} suffix={cf.gp_irr != null ? "%" : " N/A"} decimals={cf.gp_irr != null ? 1 : 0} profile="restrained" />
                <MetricCard label="LP IRR" value={cf.lp_irr != null ? cf.lp_irr * 100 : 0} suffix={cf.lp_irr != null ? "%" : " N/A"} decimals={cf.lp_irr != null ? 1 : 0} profile="restrained" />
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
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.25), transparent 90%)` }}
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
                        <div className="pt-4 mt-2" style={{ borderTop: '1px solid rgba(200,169,96,0.15)' }}>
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
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Uses" dividerWidth="40px" />
                    <div className="space-y-0 font-body text-sm">
                        <LineItem label="Land & Acquisition" value={formatCurrency(totalLand)} percent={totalUses > 0 ? totalLand / totalUses : 0} />
                        <LineItem label="Hard Costs" value={formatCurrency(totalHardCost)} percent={totalUses > 0 ? totalHardCost / totalUses : 0} />
                        <LineItem label="Soft Costs" value={formatCurrency(totalSoftCost)} percent={totalUses > 0 ? totalSoftCost / totalUses : 0} />
                        <LineItem label="Financing Costs" value={formatCurrency(financingCosts)} percent={totalUses > 0 ? financingCosts / totalUses : 0} />
                        <div className="pt-4 mt-2" style={{ borderTop: '1px solid rgba(200,169,96,0.15)' }}>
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
                    background: '#FFFFFF',
                    borderColor: '#E5E2DC',
                    boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                }}
            >
                <div
                    className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                    style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.25), transparent 90%)` }}
                />
                <div className="p-6 pb-4 border-b" style={{ borderColor: '#E8E5DF' }}>
                    <SectionHeader title="10-Year Proforma" className="!mb-0" />
                </div>
                <div className="overflow-x-auto">
                    <table className="w-full text-sm text-right font-mono">
                        <thead>
                            <tr
                                style={{
                                    background: '#F5EFE0',
                                    borderBottom: '1px solid #E8E5DF',
                                }}
                            >
                                <th className="px-5 py-3.5 font-body font-medium text-left text-[11px] uppercase tracking-wider" style={{ color: '#8A8A8A' }}>
                                    Year
                                </th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: '#8A8A8A' }}>NOI</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: '#8A8A8A' }}>Debt Service</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: '#8A8A8A' }}>CF After Debt</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: '#8A8A8A' }}>LP Dist.</th>
                                <th className="px-5 py-3.5 font-body font-medium text-[11px] uppercase tracking-wider" style={{ color: '#8A8A8A' }}>GP Dist.</th>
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
                                            borderColor: '#E8E5DF',
                                            background: isExit
                                                ? 'linear-gradient(90deg, rgba(200,169,96,0.08), rgba(200,169,96,0.03))'
                                                : isEven
                                                ? '#FAFAF8'
                                                : 'transparent',
                                        }}
                                        onMouseEnter={(e) => {
                                            if (!isExit)
                                                (e.currentTarget as HTMLElement).style.background =
                                                    'linear-gradient(90deg, rgba(200,169,96,0.06), transparent)'
                                        }}
                                        onMouseLeave={(e) => {
                                            if (!isExit)
                                                (e.currentTarget as HTMLElement).style.background =
                                                    isEven ? '#FAFAF8' : 'transparent'
                                        }}
                                    >
                                        <td className="px-5 py-3.5 font-body text-left text-[13px]" style={{ color: isExit ? '#c8a960' : '#1A1A1A' }}>
                                            <span className="font-medium">Year {idx + 1}</span>
                                            {isExit && (
                                                <span
                                                    className="text-[10px] ml-2 font-bold px-1.5 py-0.5 rounded"
                                                    style={{
                                                        color: '#c8a960',
                                                        background: 'rgba(200,169,96,0.1)',
                                                    }}
                                                >
                                                    EXIT
                                                </span>
                                            )}
                                        </td>
                                        <CurrencyCell value={noi} highlight={isExit} />
                                        <td className="px-5 py-3.5 text-[13px]" style={{ color: debtService > 0 ? '#C62828' : '#1A1A1A' }}>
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
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Debt Summary" dividerWidth="40px" />

                    <div className="mb-6 pb-5" style={{ borderBottom: '1px solid #E5E2DC' }}>
                        <div className="flex items-center gap-2 mb-3">
                            <div className="w-1.5 h-1.5 rounded-full" style={{ background: '#c8a960' }} />
                            <h3 className="text-xs font-medium uppercase tracking-wider" style={{ color: '#6B6B6B' }}>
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
                            <div className="w-1.5 h-1.5 rounded-full" style={{ background: '#999999' }} />
                            <h3 className="text-xs font-medium uppercase tracking-wider" style={{ color: '#6B6B6B' }}>
                                Permanent Loan
                            </h3>
                        </div>
                        <div className="grid grid-cols-2 gap-4">
                            <DebtStat label="Term" value={`${d.permanent_debt?.term_months || 0} Mos`} />
                            <DebtStat label="Interest Rate" value={formatPercent(d.permanent_debt?.interest_rate || 0, true)} />
                            <div className="col-span-2">
                                <span className="block text-[10px] font-body uppercase tracking-wider mb-1.5" style={{ color: '#8A8A8A' }}>
                                    Binding Constraint
                                </span>
                                <span
                                    className="text-xs px-2.5 py-1 rounded-full font-body inline-flex items-center gap-1.5"
                                    style={{
                                        color: '#c8a960',
                                        background: 'rgba(200,169,96,0.08)',
                                        border: '1px solid rgba(200,169,96,0.15)',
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
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.25), transparent 90%)` }}
                    />
                    <SectionHeader title="Equity & Returns" dividerWidth="40px" />

                    {/* Equity bar */}
                    <div className="mb-6">
                        <div className="flex justify-between text-[10px] font-body uppercase tracking-wider mb-2" style={{ color: '#6B6B6B' }}>
                            <span>GP — {(d.gp_equity_percent * 100).toFixed(0)}%</span>
                            <span>LP — {(d.lp_equity_percent * 100).toFixed(0)}%</span>
                        </div>
                        <div
                            className="h-3 w-full rounded-full flex overflow-hidden"
                            style={{ background: '#F8F7F4', border: '1px solid #E5E2DC' }}
                        >
                            <motion.div
                                initial={{ width: 0 }}
                                whileInView={{ width: `${d.gp_equity_percent * 100}%` }}
                                viewport={{ once: true }}
                                transition={{ duration: 0.8, delay: 0.3 }}
                                className="h-full rounded-l-full"
                                style={{
                                    background: 'linear-gradient(90deg, #c8a960, rgba(200,169,96,0.7))',
                                }}
                            />
                            <motion.div
                                initial={{ width: 0 }}
                                whileInView={{ width: `${d.lp_equity_percent * 100}%` }}
                                viewport={{ once: true }}
                                transition={{ duration: 0.8, delay: 0.5 }}
                                className="h-full rounded-r-full"
                                style={{
                                    background: '#E5E2DC',
                                }}
                            />
                        </div>
                        <div className="flex justify-between mt-1.5 text-[10px] font-mono" style={{ color: '#8A8A8A' }}>
                            <span>{formatCurrency(gpEquityCash)}</span>
                            <span>{formatCurrency(lpEquityCash)}</span>
                        </div>
                    </div>

                    <div className="space-y-3">
                        <ReturnRow label="LP Return" irr={cf.lp_irr} em={cf.lp_em || 0} />
                        <ReturnRow label="GP Return" irr={cf.gp_irr} em={cf.gp_em || 0} />
                        <div
                            className="flex justify-between items-center px-3 py-2 rounded-lg mt-2"
                            style={{ background: '#F8F7F4' }}
                        >
                            <span className="text-xs font-body" style={{ color: '#8A8A8A' }}>
                                Refi Proceeds Split (GP)
                            </span>
                            <span className="text-xs font-mono" style={{ color: '#6B6B6B' }}>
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
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.25), transparent 90%)` }}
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
                                tick={{ fill: '#8A8A8A', fontSize: 11 }}
                                axisLine={false}
                                tickLine={false}
                            />
                            <YAxis
                                tick={{ fill: '#8A8A8A', fontSize: 11 }}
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
                                    background: '#FFFFFF',
                                    border: '1px solid rgba(200,169,96,0.2)',
                                    borderRadius: 8,
                                    color: '#1A1A1A',
                                    fontSize: 12,
                                    boxShadow: '0 4px 16px rgba(0,0,0,0.08)',
                                }}
                                formatter={(value, name) => [
                                    formatCurrency(Number(value)),
                                    name === 'noi' ? 'NOI' : 'CF After Debt',
                                ]}
                                labelStyle={{ color: '#1A1A1A', fontWeight: 600 }}
                                itemStyle={{ color: '#1A1A1A' }}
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
                                fill="#E5E2DC"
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
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div
                        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                        style={{ background: `linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.25), transparent 90%)` }}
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
                                stroke="#FFFFFF"
                                strokeWidth={2}
                            >
                                {['#c8a960', 'rgba(200,169,96,0.6)', 'rgba(200,169,96,0.35)', '#E5E2DC'].map(
                                    (color, index) => (
                                        <Cell key={`cell-${index}`} fill={color} />
                                    )
                                )}
                            </Pie>
                            <Tooltip
                                contentStyle={{
                                    background: '#FFFFFF',
                                    border: '1px solid rgba(200,169,96,0.2)',
                                    borderRadius: 8,
                                    color: '#1A1A1A',
                                    fontSize: 12,
                                    boxShadow: '0 4px 16px rgba(0,0,0,0.08)',
                                }}
                                formatter={(value) => [formatCurrency(Number(value))]}
                                itemStyle={{ color: '#1A1A1A' }}
                                labelStyle={{ color: '#1A1A1A', fontWeight: 600 }}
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
                                        <span style={{ color: '#6B6B6B', fontSize: 11 }}>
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
                                style={{ fill: '#8A8A8A', fontSize: 10 }}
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
                        background: '#FFFFFF',
                        borderColor: '#E5E2DC',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <div className="px-6 py-4 border-b" style={{ borderColor: '#E8E5DF' }}>
                        <h2 className="font-display text-lg" style={{ color: '#1A1A1A' }}>
                            Sensitivity Analysis
                        </h2>
                        <p className="text-[11px] font-body mt-1" style={{ color: '#8A8A8A' }}>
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
                                                style={{ color: '#999999', width: '18%' }}
                                            >
                                                NOI \ Cap Rate
                                            </th>
                                            {capCols.map((cap, ci) => (
                                                <th
                                                    key={ci}
                                                    className="px-3 py-2.5 text-right font-mono"
                                                    style={{
                                                        color: capOffsets[ci] === 0 ? '#c8a960' : '#8A8A8A',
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
                                                style={{ borderColor: '#E8E5DF' }}
                                            >
                                                <td
                                                    className="px-3 py-2.5 font-mono text-left"
                                                    style={{
                                                        color: noiOffsets[ri] === 0 ? '#c8a960' : '#6B6B6B',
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
                                                                color: isBase ? '#c8a960' : '#1A1A1A',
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
        )}
        </div>
    )
}

// --- Workspace Tab Bar ---

function WorkspaceTabs({
    activeTab,
    onTabChange,
    docCount,
    noteCount,
}: {
    activeTab: WorkspaceTab
    onTabChange: (tab: WorkspaceTab) => void
    docCount: number
    noteCount: number
}) {
    const tabs: { key: WorkspaceTab; label: string; count?: number }[] = [
        { key: 'results', label: 'Results' },
        { key: 'scenarios', label: 'Scenarios' },
        { key: 'risk_analysis', label: 'Risk Analysis' },
        { key: 'documents', label: 'Documents', count: docCount },
        { key: 'notes', label: 'Notes', count: noteCount },
    ]

    return (
        <div
            className="flex items-end gap-0 border-b mb-6"
            style={{ borderColor: '#E8E0C8' }}
        >
            {tabs.map((tab) => {
                const isActive = activeTab === tab.key
                return (
                    <button
                        key={tab.key}
                        onClick={() => onTabChange(tab.key)}
                        className="relative flex items-center gap-2 px-5 py-3 text-sm font-body transition-colors duration-150"
                        style={{
                            color: isActive ? '#1A1A1A' : '#8A8A8A',
                            fontWeight: isActive ? 600 : 400,
                        }}
                    >
                        {tab.label}
                        {tab.count !== undefined && tab.count > 0 && (
                            <span
                                className="text-[11px] font-mono px-1.5 py-0.5 rounded-full"
                                style={{
                                    background: isActive ? 'rgba(200,169,96,0.15)' : 'rgba(0,0,0,0.05)',
                                    color: isActive ? '#C8A960' : '#8A8A8A',
                                }}
                            >
                                {tab.count}
                            </span>
                        )}
                        {isActive && (
                            <motion.div
                                layoutId="workspace-tab-indicator"
                                className="absolute bottom-0 left-0 right-0 h-[2px]"
                                style={{ background: '#C8A960' }}
                                transition={{ type: 'spring', stiffness: 380, damping: 30 }}
                            />
                        )}
                    </button>
                )
            })}
        </div>
    )
}

// --- Helper Components ---

function LineItem({ label, value, percent }: { label: string; value: string; percent?: number }) {
    return (
        <div
            className="flex justify-between items-center py-2.5 border-b transition-colors duration-150 group"
            style={{ borderColor: '#E8E5DF' }}
            onMouseEnter={(e) => {
                ;(e.currentTarget as HTMLElement).style.background = '#F8F7F4'
            }}
            onMouseLeave={(e) => {
                ;(e.currentTarget as HTMLElement).style.background = 'transparent'
            }}
        >
            <span
                className="transition-colors duration-150"
                style={{ color: '#6B6B6B' }}
            >
                {label}
            </span>
            <span className="flex items-center gap-3">
                {percent !== undefined && (
                    <span className="text-[10px] font-body" style={{ color: '#999999' }}>
                        {(percent * 100).toFixed(1)}%
                    </span>
                )}
                <span className="font-mono text-[13px]" style={{ color: '#1A1A1A' }}>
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
            style={{ color: isNeg ? '#C62828' : highlight ? '#c8a960' : '#1A1A1A' }}
        >
            {isNeg ? `(${formatCurrency(Math.abs(value))})` : formatCurrency(value)}
        </td>
    )
}

function DebtStat({ label, value }: { label: string; value: string }) {
    return (
        <div>
            <span className="block text-[10px] font-body uppercase tracking-wider mb-1" style={{ color: '#8A8A8A' }}>
                {label}
            </span>
            <span className="text-sm font-mono" style={{ color: '#1A1A1A' }}>
                {value}
            </span>
        </div>
    )
}

function ReturnRow({ label, irr, em }: { label: string; irr: number | null | undefined; em: number }) {
    return (
        <div
            className="flex justify-between items-center p-3 rounded-lg border transition-colors duration-200"
            style={{
                background: '#F8F7F4',
                borderColor: '#E5E2DC',
            }}
            onMouseEnter={(e) => {
                ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(200,169,96,0.3)'
            }}
            onMouseLeave={(e) => {
                ;(e.currentTarget as HTMLElement).style.borderColor = '#E5E2DC'
            }}
        >
            <span className="font-body text-sm" style={{ color: '#1A1A1A' }}>
                {label}
            </span>
            <div className="flex items-center gap-4">
                <span className="font-mono text-sm" style={{ color: '#c8a960' }}>
                    {irr != null ? `${formatPercent(irr, true)} IRR` : 'N/A'}
                </span>
                <span className="text-xs font-mono" style={{ color: '#8A8A8A' }}>
                    {formatMultiple(em)}
                </span>
            </div>
        </div>
    )
}
