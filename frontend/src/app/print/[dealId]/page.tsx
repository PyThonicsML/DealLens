'use client'

import Image from 'next/image'
import { useParams } from 'next/navigation'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { formatCurrency, formatPercent, formatMultiple } from '@/lib/formatters'
import { useEffect, useState } from 'react'
import { ImageLightbox } from '@/components/ui/ImageLightbox'
import { LegalDisclaimer } from '@/components/ui/LegalDisclaimer'

// ─── Static Helpers (no framer motion, no animation) ─────────────────

function StatRow({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
    return (
        <div className="flex justify-between items-center py-1.5 border-b" style={{ borderColor: '#E8E5DF' }}>
            <span className="text-xs" style={{ color: '#6B6B6B' }}>{label}</span>
            <span className="text-xs font-mono font-medium" style={{ color: highlight ? '#c8a960' : '#1A1A1A' }}>
                {value}
            </span>
        </div>
    )
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
    return (
        <div className="rounded-xl border p-4" style={{ borderColor: '#E5E2DC', background: '#FFFFFF' }}>
            <h3 className="font-display text-sm tracking-wide mb-3" style={{ color: '#1A1A1A' }}>{title}</h3>
            {children}
        </div>
    )
}

// ─── Print Page ─────────────────────────────────────────────────────

export default function PrintPage() {
    const params = useParams()
    const dealId = params.dealId as string
    const [lightboxIndex, setLightboxIndex] = useState<number | null>(null)

    const { data: deal, isLoading: isDealLoading } = useQuery({
        queryKey: ['deal', dealId],
        queryFn: () => api.get(`/api/v1/deals/${dealId}`),
    })

    const { data: calcResponse, isLoading: isCalcLoading } = useQuery({
        queryKey: ['dealCalc', dealId],
        queryFn: () => api.post(`/api/v1/deals/${dealId}/calculate`, {}),
        refetchOnWindowFocus: false,
        staleTime: Infinity,
    })

    const isLoading = isDealLoading || isCalcLoading

    // Auto-trigger print dialog once loaded
    useEffect(() => {
        if (!isLoading && deal && calcResponse?.data) {
            // Small delay to let images load
            const timer = setTimeout(() => window.print(), 800)
            return () => clearTimeout(timer)
        }
    }, [isLoading, deal, calcResponse])

    if (isLoading || !deal || !calcResponse?.data) {
        return (
            <div className="flex items-center justify-center min-h-screen" style={{ background: '#F4F2ED' }}>
                <div className="text-center">
                    <div className="w-8 h-8 border-2 border-t-transparent rounded-full animate-spin mx-auto mb-3" style={{ borderColor: '#c8a960' }} />
                    <p className="text-sm font-body" style={{ color: '#8A8A8A' }}>Preparing PDF...</p>
                </div>
            </div>
        )
    }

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
    const propertyImages: string[] = deal?.proforma_data?.property_images || []
    const dealType = cf.deal_type || deal?.proforma_data?.deal_type || 'fix_and_flip'

    const dealTypeLabels: Record<string, string> = {
        fix_and_flip: 'Fix & Flip',
        ground_up: 'Ground-Up Development',
        value_add: 'Value-Add',
        refinance: 'Stabilized Refinance',
        acquisition: 'Acquisition',
    }
    const dealTypeLabel = dealTypeLabels[dealType] || dealType

    // Equity bar widths
    const totalEquity = (sponsor.contribution || 0) + (lp.contribution || 0)
    const sponsorPct = totalEquity > 0 ? ((sponsor.contribution || 0) / totalEquity) * 100 : 0
    const lpPct = totalEquity > 0 ? ((lp.contribution || 0) / totalEquity) * 100 : 0

    return (
        <>
            {/* Print-specific styles */}
            <style>{`
                @media print {
                    body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
                    @page { margin: 0.5in; size: letter; }
                    .no-print { display: none !important; }
                }
                @media screen {
                    .print-page { max-width: 850px; margin: 0 auto; padding: 24px; }
                }
            `}</style>

            <div className="print-page" style={{ background: '#FFFFFF', fontFamily: "'DM Sans', sans-serif" }}>

                {/* ─── HEADER ──────────────────────────────────────── */}
                <div className="flex items-start justify-between mb-6 pb-4 border-b" style={{ borderColor: '#E5E2DC' }}>
                    <div className="flex-1">
                        <p className="text-[10px] font-mono uppercase tracking-widest mb-1" style={{ color: '#c8a960' }}>
                            {dealTypeLabel}
                        </p>
                        <h1 className="font-display text-2xl tracking-wide" style={{ color: '#1A1A1A' }}>
                            {deal.name || 'Untitled Deal'}
                        </h1>
                        <p className="text-xs mt-0.5" style={{ color: '#8A8A8A' }}>
                            {propInfo.address && `${propInfo.address}, `}{propInfo.city}{propInfo.state && `, ${propInfo.state}`} {propInfo.zip}
                        </p>
                        {timing.hold_months && (
                            <p className="text-[10px] font-mono mt-2" style={{ color: '#8A8A8A' }}>
                                {timing.hold_months} Month Hold Period
                            </p>
                        )}
                    </div>
                    <div className="text-right">
                        <p className="font-display text-lg" style={{ color: '#c8a960', fontStyle: 'italic' }}>DealLens</p>
                        <p className="text-[9px] font-mono mt-1" style={{ color: '#AAAAAA' }}>
                            Generated {new Date().toLocaleDateString()}
                        </p>
                    </div>
                </div>

                {/* ─── PROPERTY IMAGES — Hero + 3 Thumbnails ─────── */}
                {propertyImages.length > 0 && (
                    <div className="flex gap-2 mb-6" style={{ height: '200px' }}>
                        {/* Hero image — takes 60% width */}
                        <button
                            onClick={() => setLightboxIndex(0)}
                            className="relative rounded-lg overflow-hidden border cursor-pointer transition-all duration-200 hover:border-[#c8a960] hover:shadow-md"
                            style={{ borderColor: '#E5E2DC', flex: '0 0 60%', height: '100%' }}
                        >
                            <Image
                                src={propertyImages[0]}
                                alt="Property hero"
                                fill
                                sizes="(max-width: 768px) 100vw, 60vw"
                                className="object-cover"
                            />
                        </button>
                        {/* Thumbnail stack — up to 3, takes remaining 40% */}
                        {propertyImages.length > 1 && (
                            <div className="flex flex-col gap-2" style={{ flex: '1 1 40%', height: '100%' }}>
                                {propertyImages.slice(1, 4).map((url, idx) => (
                                    <button
                                        key={idx}
                                        onClick={() => setLightboxIndex(idx + 1)}
                                        className="flex-1 rounded-lg overflow-hidden border relative cursor-pointer transition-all duration-200 hover:border-[#c8a960] hover:shadow-md"
                                        style={{ borderColor: '#E5E2DC' }}
                                    >
                                        <Image
                                            src={url}
                                            alt={`Property photo ${idx + 2}`}
                                            fill
                                            sizes="200px"
                                            className="object-cover"
                                        />
                                        {/* "+N more" badge on last thumbnail if more images exist */}
                                        {idx === 2 && propertyImages.length > 4 && (
                                            <div
                                                className="absolute inset-0 flex items-center justify-center"
                                                style={{ background: 'rgba(0,0,0,0.45)' }}
                                            >
                                                <span className="text-white font-mono text-sm font-semibold">
                                                    +{propertyImages.length - 4} more
                                                </span>
                                            </div>
                                        )}
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {/* ─── KEY METRICS ─────────────────────────────────── */}
                <div className="grid grid-cols-4 gap-3 mb-6">
                    {[
                        { label: 'Net Profit', value: formatCurrency(Math.round(returns.net_project_profit || 0)) },
                        { label: 'Equity Multiple', value: formatMultiple(returns.equity_multiple || 0) },
                        { label: 'Levered IRR', value: returns.levered_irr != null ? formatPercent(returns.levered_irr * 100) : 'N/A' },
                        { label: 'Profit Margin', value: formatPercent((returns.profit_margin || 0) * 100) },
                    ].map((m, i) => (
                        <div
                            key={i}
                            className="rounded-xl border p-3 text-center"
                            style={{ borderColor: '#E5E2DC', background: i === 0 ? '#FDFBF7' : '#FFFFFF' }}
                        >
                            <p className="text-[9px] font-mono uppercase tracking-wider mb-1" style={{ color: '#8A8A8A' }}>
                                {m.label}
                            </p>
                            <p className="font-mono text-lg font-semibold" style={{ color: '#1A1A1A' }}>
                                {m.value}
                            </p>
                        </div>
                    ))}
                </div>

                {/* ─── SOURCES & USES ──────────────────────────────── */}
                <div className="grid grid-cols-2 gap-4 mb-6">
                    <Panel title="Sources">
                        <StatRow label="Senior Mortgage" value={formatCurrency(sources.senior_mortgage || 0)} />
                        <StatRow label="Sponsor Equity" value={formatCurrency(sources.sponsor_equity || 0)} />
                        <StatRow label="LP Equity" value={formatCurrency(sources.lp_equity || 0)} />
                        <StatRow label="Total Sources" value={formatCurrency(sources.total || 0)} highlight />
                    </Panel>
                    <Panel title="Uses">
                        <StatRow label="Purchase & Closing" value={formatCurrency(uses.purchase_price_and_closing || 0)} />
                        <StatRow label="Loan Fees" value={formatCurrency(uses.loan_fees || 0)} />
                        <StatRow label="Interest Payments" value={formatCurrency(uses.interest_payments || 0)} />
                        <StatRow label="Construction & Soft Costs" value={formatCurrency(uses.construction_and_soft_costs || 0)} />
                        <StatRow label="Total Uses" value={formatCurrency(uses.total || 0)} highlight />
                    </Panel>
                </div>

                {/* ─── FINANCING SUMMARY ───────────────────────────── */}
                <div className="mb-6">
                    <Panel title="Financing Summary">
                        <div className="grid grid-cols-2 gap-x-8">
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
                    </Panel>
                </div>

                {/* ─── PARTNERSHIP RETURNS ─────────────────────────── */}
                <div className="mb-6">
                    <Panel title="Partnership Returns — GP / LP Split">
                        {/* Equity bar */}
                        <div className="mb-4">
                            <div className="flex text-[9px] font-mono uppercase tracking-wider mb-1">
                                <span style={{ color: '#c8a960', width: `${sponsorPct}%` }}>GP {sponsorPct.toFixed(0)}%</span>
                                <span className="text-right" style={{ color: '#8A8A8A', width: `${lpPct}%` }}>LP {lpPct.toFixed(0)}%</span>
                            </div>
                            <div className="flex h-2.5 rounded-full overflow-hidden" style={{ background: '#F5EFE0' }}>
                                <div className="h-full rounded-l-full" style={{ width: `${sponsorPct}%`, background: 'linear-gradient(90deg, #c8a960, #a88a3d)' }} />
                                <div className="h-full rounded-r-full" style={{ width: `${lpPct}%`, background: '#D5D2CC' }} />
                            </div>
                        </div>
                        <div className="grid grid-cols-2 gap-x-8">
                            <div>
                                <p className="text-[9px] font-mono uppercase tracking-wider mb-1" style={{ color: '#c8a960' }}>Sponsor (GP)</p>
                                <StatRow label="Contribution" value={formatCurrency(sponsor.contribution || 0)} />
                                <StatRow label="Distribution" value={formatCurrency(sponsor.distribution || 0)} />
                                <StatRow label="Profit" value={formatCurrency(sponsor.profit || 0)} />
                            </div>
                            <div>
                                <p className="text-[9px] font-mono uppercase tracking-wider mb-1" style={{ color: '#8A8A8A' }}>Limited Partner (LP)</p>
                                <StatRow label="Contribution" value={formatCurrency(lp.contribution || 0)} />
                                <StatRow label="Distribution" value={formatCurrency(lp.distribution || 0)} />
                                <StatRow label="Profit" value={formatCurrency(lp.profit || 0)} />
                            </div>
                        </div>
                    </Panel>
                </div>

                {/* ─── FOOTER ─────────────────────────────────────── */}
                <div className="text-center pt-4 border-t" style={{ borderColor: '#E5E2DC' }}>
                    <p className="text-[9px] font-mono" style={{ color: '#BBBBBB' }}>
                        This proforma was generated by DealLens. All projections are estimates and not guarantees of future performance.
                    </p>
                </div>

                {/* ─── PRINT BUTTON (screen only) ─────────────────── */}
                <div className="no-print fixed bottom-6 right-6 flex gap-3">
                    <button
                        onClick={() => window.print()}
                        className="px-6 py-3 rounded-xl text-sm font-medium text-white shadow-lg"
                        style={{ background: '#c8a960' }}
                    >
                        Save as PDF
                    </button>
                    <button
                        onClick={() => window.close()}
                        className="px-6 py-3 rounded-xl text-sm font-medium border"
                        style={{ color: '#1A1A1A', borderColor: '#E5E2DC', background: '#FFFFFF' }}
                    >
                        Close
                    </button>
                </div>
            </div>

            <LegalDisclaimer />

            {/* Image Lightbox (screen only) */}
            {lightboxIndex !== null && propertyImages.length > 0 && (
                <ImageLightbox
                    images={propertyImages}
                    initialIndex={lightboxIndex}
                    onClose={() => setLightboxIndex(null)}
                />
            )}
        </>
    )
}
