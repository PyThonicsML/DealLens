'use client'

import { use, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'

const GOLD = '#c8a960'

function fmt(n: number): string {
    if (Math.abs(n) >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`
    if (Math.abs(n) >= 1_000) return `$${(n / 1_000).toFixed(0)}K`
    return `$${n.toFixed(0)}`
}

function fmtFull(n: number): string {
    return '$' + Math.round(n).toLocaleString()
}

function fmtPct(n: number, alreadyDecimal = false): string {
    const val = alreadyDecimal ? n * 100 : n
    return val.toFixed(2) + '%'
}

export default function PrintPage({ params }: { params: Promise<{ dealId: string }> }) {
    const { dealId } = use(params)

    const { data: deal } = useQuery({
        queryKey: ['deal-print', dealId],
        queryFn: () => api.get(`/api/v1/deals/${dealId}`),
    })

    const { data: calcResponse } = useQuery({
        queryKey: ['dealCalc-print', dealId],
        queryFn: () => api.post(`/api/v1/deals/${dealId}/calculate`, {}),
        refetchOnWindowFocus: false,
        staleTime: Infinity,
    })

    const { data: companyProfile, isFetched: profileFetched } = useQuery({
        queryKey: ['company-profile-print'],
        queryFn: () => api.get('/api/v1/profile'),
    })

    useEffect(() => {
        if (deal && calcResponse?.data && profileFetched) {
            const timer = setTimeout(() => window.print(), 800)
            return () => clearTimeout(timer)
        }
    }, [deal, calcResponse, profileFetched])

    if (!deal || !calcResponse?.data) {
        return (
            <div style={{ padding: 40, fontFamily: 'system-ui, sans-serif', color: '#333' }}>
                <p>Loading proforma data...</p>
            </div>
        )
    }

    const profile = companyProfile || null
    const dealType = deal.proforma_data?.deal_type
    const isRefinance = dealType === 'refinance'

    if (isRefinance) {
        return <RefinancePrint deal={deal} calcResponse={calcResponse} profile={profile} />
    }

    return <GroundUpPrint deal={deal} calcResponse={calcResponse} profile={profile} />
}

// ─── GROUND-UP PRINT ─────────────────────────────────────────────────

function GroundUpPrint({ deal, calcResponse, profile }: { deal: any; calcResponse: any; profile: any }) {
    const d = deal.proforma_data?.dashboard || {}
    const cf = calcResponse.data || {}
    const budget = d.budget || {}
    const rentRoll = deal.proforma_data?.rent_roll?.units || []

    const totalLand =
        (budget.land_purchase || 0) + (budget.carry_costs || 0) + (budget.broker_commission || 0) +
        (budget.acquisition_fee || 0) + (budget.land_closing_costs || 0) + (budget.loan_broker_fee || 0)

    const hardSubtotal =
        (budget.demolition || 0) + (budget.environmental || 0) + (budget.site_clearing || 0) +
        (budget.off_site_improvements || 0) + (budget.construction_base || 0) + (budget.tenant_improvements || 0)
    const hardContingency = hardSubtotal * (budget.hard_cost_contingency_percent || 0)
    const totalHardCost = hardSubtotal + hardContingency

    const devFee = totalHardCost * (budget.developer_fee_percent || 0.05)
    const softBase =
        (budget.architecture || 0) + (budget.engineering || 0) + (budget.permits || 0) +
        (budget.dd_fees || 0) + (budget.impact_fees || 0) + (budget.legal || 0) +
        (budget.accounting || 0) + (budget.construction_insurance || 0) +
        (budget.re_taxes_during_construction || 0) + (budget.developer_overhead || 0) +
        (budget.utilities || 0) + (budget.marketing || 0) + (budget.lease_up_costs || 0)
    const softSubtotal = softBase + devFee
    const softContingency = softSubtotal * (budget.soft_cost_contingency_percent || 0)
    const totalSoftCost = softSubtotal + softContingency

    const financingCosts =
        (budget.loan_origination_fees || 0) + (budget.lender_legal || 0) +
        (budget.interest_reserve || 0) + (budget.guarantor_fee || 0) +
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

    const usesData = [
        { name: 'Land & Acquisition', value: totalLand },
        { name: 'Hard Costs', value: totalHardCost },
        { name: 'Soft Costs', value: totalSoftCost },
        { name: 'Financing', value: financingCosts },
    ]

    const baseCap = d.exit_cap_rate || 0.055
    const noiOffsets = [-0.10, -0.05, 0, 0.05, 0.10]
    const capOffsets = [-0.005, -0.0025, 0, 0.0025, 0.005]
    const noiRows = noiOffsets.map(o => stabilizedNOI * (1 + o))
    const capCols = capOffsets.map(o => baseCap + o)

    return (
        <div className="print-page">
            <style>{printStyles}</style>

            {/* HEADER */}
            <div className="header">
                <div className="header-row">
                    <div>
                        <h1>{deal.name}</h1>
                        <p className="subtitle">
                            {d.address || ''}{d.city_state_zip ? ` | ${d.city_state_zip}` : ''}
                        </p>
                        <p className="label">Proforma Analysis</p>
                    </div>
                    {profile && (profile.logo_url || profile.company_name || profile.phone || profile.email) && (
                        <div className="header-brand">
                            {profile.logo_url && (
                                <img src={profile.logo_url} alt="" className="header-logo" />
                            )}
                            {profile.company_name && (
                                <p className="company-name">{profile.company_name}</p>
                            )}
                            {(profile.phone || profile.email || profile.website) && (
                                <div className="header-contact">
                                    {profile.phone && <span>{profile.phone}</span>}
                                    {profile.email && <span>{profile.email}</span>}
                                    {profile.website && <span>{profile.website}</span>}
                                </div>
                            )}
                            {profile.address && (
                                <div className="header-contact">
                                    <span>{profile.address}</span>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>

            {/* RETURN METRICS */}
            <h2>Return Metrics</h2>
            <table>
                <thead>
                    <tr>
                        <th>Metric</th>
                        <th>Project</th>
                        <th>GP</th>
                        <th>LP</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>IRR</td>
                        <td>{fmtPct(cf.project_irr || 0, true)}</td>
                        <td>{fmtPct(cf.gp_irr || 0, true)}</td>
                        <td>{fmtPct(cf.lp_irr || 0, true)}</td>
                    </tr>
                    <tr>
                        <td>Equity Multiple</td>
                        <td>{(cf.project_em || 0).toFixed(2)}x</td>
                        <td>{(cf.gp_em || 0).toFixed(2)}x</td>
                        <td>{(cf.lp_em || 0).toFixed(2)}x</td>
                    </tr>
                    <tr>
                        <td>Stabilized NOI {stabilizedYear ? `(Yr ${stabilizedYear})` : ''}</td>
                        <td colSpan={3}>{fmtFull(stabilizedNOI)}</td>
                    </tr>
                    <tr>
                        <td>Build-to-Cap Spread</td>
                        <td colSpan={3}>{spreadBps > 0 ? '+' : ''}{spreadBps.toFixed(0)} bps</td>
                    </tr>
                    <tr>
                        <td>Implied Build-to-Cap</td>
                        <td colSpan={3}>{fmtPct(impliedBuildToCap, true)}</td>
                    </tr>
                </tbody>
            </table>

            {/* SOURCES & USES */}
            <div className="two-col">
                <div>
                    <h2>Sources</h2>
                    <table>
                        <tbody>
                            <tr><td>Construction Loan (Max LTC)</td><td className="num">{fmtFull(maxConstLoan)}</td></tr>
                            {d.mezz_toggle && <tr><td>Mezzanine Debt</td><td className="num">$0</td></tr>}
                            <tr><td>GP Equity ({((d.gp_equity_percent || 0) * 100).toFixed(0)}%)</td><td className="num">{fmtFull(gpEquityCash)}</td></tr>
                            <tr><td>LP Equity ({((d.lp_equity_percent || 0) * 100).toFixed(0)}%)</td><td className="num">{fmtFull(lpEquityCash)}</td></tr>
                            <tr className="total-row"><td>Total Sources</td><td className="num">{fmtFull(totalUses)}</td></tr>
                        </tbody>
                    </table>
                </div>
                <div>
                    <h2>Uses</h2>
                    <table>
                        <tbody>
                            <tr><td>Land & Acquisition</td><td className="num">{fmtFull(totalLand)}</td><td className="pct">{totalUses > 0 ? ((totalLand / totalUses) * 100).toFixed(1) : '0'}%</td></tr>
                            <tr><td>Hard Costs</td><td className="num">{fmtFull(totalHardCost)}</td><td className="pct">{totalUses > 0 ? ((totalHardCost / totalUses) * 100).toFixed(1) : '0'}%</td></tr>
                            <tr><td>Soft Costs</td><td className="num">{fmtFull(totalSoftCost)}</td><td className="pct">{totalUses > 0 ? ((totalSoftCost / totalUses) * 100).toFixed(1) : '0'}%</td></tr>
                            <tr><td>Financing Costs</td><td className="num">{fmtFull(financingCosts)}</td><td className="pct">{totalUses > 0 ? ((financingCosts / totalUses) * 100).toFixed(1) : '0'}%</td></tr>
                            <tr className="total-row"><td>Total Uses</td><td className="num">{fmtFull(totalUses)}</td><td></td></tr>
                        </tbody>
                    </table>
                </div>
            </div>

            {/* 10-YEAR PROFORMA */}
            <h2>10-Year Proforma</h2>
            <table>
                <thead>
                    <tr>
                        <th>Year</th>
                        <th>NOI</th>
                        <th>Debt Service</th>
                        <th>CF After Debt</th>
                        <th>LP Distribution</th>
                        <th>GP Distribution</th>
                    </tr>
                </thead>
                <tbody>
                    {Array.from({ length: 10 }).map((_, idx) => {
                        const noi = cf.noi?.[idx] || 0
                        const unlevered = cf.unlevered_cf?.[idx] || 0
                        const levered = cf.levered_cf?.[idx] || 0
                        const debtService = Math.abs(unlevered - levered)
                        const lpDst = cf.m_lp_dist?.[idx] || 0
                        const gpDst = cf.m_gp_dist?.[idx] || 0
                        return (
                            <tr key={idx} className={idx === 9 ? 'exit-row' : ''}>
                                <td>Year {idx + 1}{idx === 9 ? ' (EXIT)' : ''}</td>
                                <td className="num">{fmtFull(noi)}</td>
                                <td className="num">{debtService > 0 ? `(${fmtFull(debtService)})` : '$0'}</td>
                                <td className="num">{fmtFull(levered)}</td>
                                <td className="num">{fmtFull(lpDst)}</td>
                                <td className="num">{fmtFull(gpDst)}</td>
                            </tr>
                        )
                    })}
                </tbody>
            </table>

            {/* DEBT SUMMARY */}
            <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
            <h2>Debt Summary</h2>
            <table>
                <thead>
                    <tr><th>Parameter</th><th>Construction</th><th>Permanent</th></tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Interest Rate</td>
                        <td className="num">{fmtPct(constDebtConfig.interest_rate || 0, true)}</td>
                        <td className="num">{fmtPct(d.permanent_debt?.interest_rate || 0, true)}</td>
                    </tr>
                    <tr>
                        <td>Max LTC / LTV</td>
                        <td className="num">{fmtPct(constDebtConfig.max_ltc || 0, true)}</td>
                        <td className="num">{fmtPct(d.permanent_debt?.max_ltv || 0, true)}</td>
                    </tr>
                    <tr>
                        <td>Term</td>
                        <td className="num">Construction Period</td>
                        <td className="num">{d.permanent_debt?.term_months || 0} Months</td>
                    </tr>
                    <tr>
                        <td>Min DSCR</td>
                        <td className="num">N/A</td>
                        <td className="num">{(d.permanent_debt?.min_dscr || 0).toFixed(2)}x</td>
                    </tr>
                </tbody>
            </table>
            </div>

            {/* EQUITY & RETURNS */}
            <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
            <h2>Equity & Returns</h2>
            <table>
                <thead>
                    <tr><th>Metric</th><th>GP</th><th>LP</th></tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Equity Share</td>
                        <td className="num">{((d.gp_equity_percent || 0) * 100).toFixed(0)}%</td>
                        <td className="num">{((d.lp_equity_percent || 0) * 100).toFixed(0)}%</td>
                    </tr>
                    <tr>
                        <td>Cash Contribution</td>
                        <td className="num">{fmtFull(gpEquityCash)}</td>
                        <td className="num">{fmtFull(lpEquityCash)}</td>
                    </tr>
                    <tr>
                        <td>IRR</td>
                        <td className="num">{fmtPct(cf.gp_irr || 0, true)}</td>
                        <td className="num">{fmtPct(cf.lp_irr || 0, true)}</td>
                    </tr>
                    <tr>
                        <td>Equity Multiple</td>
                        <td className="num">{(cf.gp_em || 0).toFixed(2)}x</td>
                        <td className="num">{(cf.lp_em || 0).toFixed(2)}x</td>
                    </tr>
                </tbody>
            </table>
            </div>

            {/* CASH FLOW OVERVIEW TABLE */}
            <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
            <h2>Cash Flow Overview</h2>
            <table>
                <thead>
                    <tr><th>Year</th><th>NOI</th><th>CF After Debt</th></tr>
                </thead>
                <tbody>
                    {Array.from({ length: 10 }, (_, i) => (
                        <tr key={i} className={i === 9 ? 'exit-row' : ''}>
                            <td>Y{i + 1}{i === 9 ? ' (EXIT)' : ''}</td>
                            <td className="num">{fmtFull(cf.noi?.[i] || 0)}</td>
                            <td className="num">{fmtFull(cf.levered_cf?.[i] || 0)}</td>
                        </tr>
                    ))}
                </tbody>
            </table>
            </div>

            {/* USES BREAKDOWN TABLE */}
            <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
            <h2>Uses Breakdown</h2>
            <table>
                <thead>
                    <tr><th>Category</th><th>Amount</th><th>Percentage</th></tr>
                </thead>
                <tbody>
                    {usesData.map((item, i) => (
                        <tr key={i}>
                            <td>{item.name}</td>
                            <td className="num">{fmtFull(item.value)}</td>
                            <td className="num">{totalUses > 0 ? ((item.value / totalUses) * 100).toFixed(1) : '0'}%</td>
                        </tr>
                    ))}
                    <tr className="total-row">
                        <td>Total</td>
                        <td className="num">{fmtFull(totalUses)}</td>
                        <td className="num">100.0%</td>
                    </tr>
                </tbody>
            </table>
            </div>

            {/* SENSITIVITY TABLE */}
            {stabilizedNOI > 0 && baseCap > 0 && (
                <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                    <h2>Sensitivity Analysis</h2>
                    <p className="table-subtitle">Implied property value across NOI and Cap Rate scenarios</p>
                    <table className="sensitivity">
                        <thead>
                            <tr>
                                <th>NOI \ Cap Rate</th>
                                {capCols.map((cap, ci) => (
                                    <th key={ci} className={capOffsets[ci] === 0 ? 'base' : ''}>
                                        {(cap * 100).toFixed(2)}%
                                    </th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {noiRows.map((noi, ri) => (
                                <tr key={ri}>
                                    <td className={noiOffsets[ri] === 0 ? 'base' : ''}>{fmtFull(noi)}</td>
                                    {capCols.map((cap, ci) => {
                                        const isBase = noiOffsets[ri] === 0 && capOffsets[ci] === 0
                                        return (
                                            <td key={ci} className={isBase ? 'base-cell' : 'num'}>
                                                {cap > 0 ? fmtFull(noi / cap) : '$0'}
                                            </td>
                                        )
                                    })}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            {/* UNIT MIX */}
            {rentRoll.length > 0 && (
                <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                    <h2>Unit Mix</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Unit Type</th>
                                <th>Units</th>
                                <th>SF / Unit</th>
                                <th>Rent / Month</th>
                                <th>Growth Rate</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rentRoll.map((u: any, i: number) => (
                                <tr key={i}>
                                    <td>{u.type_name}</td>
                                    <td className="num">{u.units}</td>
                                    <td className="num">{(u.sf_per_unit || 0).toLocaleString()}</td>
                                    <td className="num">
                                        {u.rent_per_month ? fmtFull(u.rent_per_month) : `${fmtFull(u.rent_per_sf_per_year || 0)}/SF/Yr`}
                                    </td>
                                    <td className="num">{fmtPct(u.rent_growth_rate || 0, true)}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            <PrintFooter />
        </div>
    )
}

// ─── REFINANCE PRINT ─────────────────────────────────────────────────

function RefinancePrint({ deal, calcResponse, profile }: { deal: any; calcResponse: any; profile: any }) {
    const cf = calcResponse.data || {}
    const pnl = cf.pnl || {}
    const loan = cf.loan_sizing || {}
    const proj = cf.projection || {}
    const years = proj.years || []
    const disp = cf.disposition || null
    const refiInputs = deal.proforma_data?.refinance || {}
    const propInfo = refiInputs.property_info || {}
    const rentRoll = refiInputs.residential_rent_roll || []
    const commercialRoll = refiInputs.commercial_rent_roll || []
    const dealLabel = 'Stabilized Refinance Analysis'

    return (
        <div className="print-page">
            <style>{printStyles}</style>

            <div className="header">
                <div className="header-row">
                    <div>
                        <h1>{deal.name || 'Deal'}</h1>
                        <p className="subtitle">
                            {propInfo.address && `${propInfo.address}, `}{propInfo.city}{propInfo.state && `, ${propInfo.state}`} {propInfo.zip_code}
                        </p>
                        <p className="label">{dealLabel} | {loan.constraining_factor} Constrained</p>
                    </div>
                    {profile && (profile.logo_url || profile.company_name || profile.phone || profile.email) && (
                        <div className="header-brand">
                            {profile.logo_url && (
                                <img src={profile.logo_url} alt="" className="header-logo" />
                            )}
                            {profile.company_name && (
                                <p className="company-name">{profile.company_name}</p>
                            )}
                            {(profile.phone || profile.email || profile.website) && (
                                <div className="header-contact">
                                    {profile.phone && <span>{profile.phone}</span>}
                                    {profile.email && <span>{profile.email}</span>}
                                    {profile.website && <span>{profile.website}</span>}
                                </div>
                            )}
                            {profile.address && (
                                <div className="header-contact">
                                    <span>{profile.address}</span>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>

            {/* KEY METRICS */}
            <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                <h2>Key Metrics</h2>
                <table>
                    <thead>
                        <tr>
                            <th style={{ textAlign: 'center' }}>NOI</th>
                            <th style={{ textAlign: 'center' }}>Property Value</th>
                            <th style={{ textAlign: 'center' }}>Loan Amount</th>
                            <th style={{ textAlign: 'center' }}>DSCR</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td style={{ textAlign: 'center', fontFamily: "'SF Mono','Menlo','Monaco',monospace", fontVariantNumeric: 'tabular-nums' }}>{fmtFull(pnl.noi || 0)}</td>
                            <td style={{ textAlign: 'center', fontFamily: "'SF Mono','Menlo','Monaco',monospace", fontVariantNumeric: 'tabular-nums' }}>{fmtFull(loan.property_value || 0)}</td>
                            <td style={{ textAlign: 'center', fontFamily: "'SF Mono','Menlo','Monaco',monospace", fontVariantNumeric: 'tabular-nums' }}>{fmtFull(loan.final_loan || 0)}</td>
                            <td style={{ textAlign: 'center', fontFamily: "'SF Mono','Menlo','Monaco',monospace", fontVariantNumeric: 'tabular-nums' }}>{(loan.actual_dscr || 0).toFixed(2)}x</td>
                        </tr>
                    </tbody>
                </table>
            </div>

            {/* P&L + LOAN SIZING */}
            <div className="two-col" style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                <div>
                    <h2>P&L Summary</h2>
                    <table>
                        <tbody>
                            <tr><td>Residential GPR</td><td className="num">{fmtFull(pnl.residential_gpr || 0)}</td></tr>
                            <tr><td>Residential Vacancy</td><td className="num">({fmtFull(pnl.residential_vacancy || 0)})</td></tr>
                            <tr><td>Residential EGI</td><td className="num">{fmtFull(pnl.residential_egi || 0)}</td></tr>
                            <tr><td>Commercial GPR</td><td className="num">{fmtFull(pnl.commercial_gpr || 0)}</td></tr>
                            <tr><td>Commercial Vacancy</td><td className="num">({fmtFull(pnl.commercial_vacancy || 0)})</td></tr>
                            <tr><td>Commercial EGI</td><td className="num">{fmtFull(pnl.commercial_egi || 0)}</td></tr>
                            <tr><td>Other Income</td><td className="num">{fmtFull(pnl.other_income_net || 0)}</td></tr>
                            <tr className="highlight-row"><td>Total EGI</td><td className="num">{fmtFull(pnl.total_egi || 0)}</td></tr>
                            <tr><td>Management Fee</td><td className="num">({fmtFull(pnl.management_fee || 0)})</td></tr>
                            <tr><td>Total OpEx</td><td className="num">({fmtFull(pnl.total_opex || 0)})</td></tr>
                            <tr className="total-row"><td>Net Operating Income</td><td className="num">{fmtFull(pnl.noi || 0)}</td></tr>
                        </tbody>
                    </table>
                </div>
                <div>
                    <h2>Loan Sizing</h2>
                    <table>
                        <tbody>
                            <tr><td>Cap Rate</td><td className="num">{fmtPct(refiInputs.loan_assumptions?.cap_rate || 0, true)}</td></tr>
                            <tr><td>Property Value</td><td className="num">{fmtFull(loan.property_value || 0)}</td></tr>
                            <tr><td>LTV Loan</td><td className="num">{fmtFull(loan.ltv_loan || 0)}</td></tr>
                            <tr><td>DSCR Loan</td><td className="num">{fmtFull(loan.dscr_loan || 0)}</td></tr>
                            <tr><td>Debt Yield Loan</td><td className="num">{fmtFull(loan.dy_loan || 0)}</td></tr>
                            <tr className="highlight-row"><td>Constraining Factor</td><td className="num">{loan.constraining_factor || 'N/A'}</td></tr>
                            <tr className="total-row"><td>Final Loan Amount</td><td className="num">{fmtFull(loan.final_loan || 0)}</td></tr>
                            <tr><td>Annual Debt Service</td><td className="num">{fmtFull(loan.annual_debt_service || 0)}</td></tr>
                            <tr><td>Actual LTV</td><td className="num">{fmtPct(loan.actual_ltv || 0, true)}</td></tr>
                            <tr><td>Actual DSCR</td><td className="num">{(loan.actual_dscr || 0).toFixed(2)}x</td></tr>
                            <tr><td>Actual Debt Yield</td><td className="num">{fmtPct(loan.actual_dy || 0, true)}</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>

            {/* PROJECTION TABLE */}
            {years.length > 0 && (
                <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                    <h2>Cash Flow Projection ({years.length}-Year)</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Year</th>
                                <th>NOI</th>
                                <th>Debt Service</th>
                                <th>CFADS</th>
                                <th>DSCR</th>
                                <th>Ending Balance</th>
                            </tr>
                        </thead>
                        <tbody>
                            {years.map((yr: any) => (
                                <tr key={yr.year}>
                                    <td>Y{yr.year}</td>
                                    <td className="num">{fmtFull(yr.noi)}</td>
                                    <td className="num">{fmtFull(yr.debt_service)}</td>
                                    <td className="num" style={{ color: yr.cfads >= 0 ? '#2d7a3e' : '#c0392b' }}>{fmtFull(yr.cfads)}</td>
                                    <td className="num" style={{ color: yr.dscr >= 1.25 ? '#2d7a3e' : '#c0392b' }}>{yr.dscr.toFixed(2)}x</td>
                                    <td className="num">{fmtFull(yr.ending_balance)}</td>
                                </tr>
                            ))}
                            {proj.balloon_payment > 0 && (
                                <tr className="total-row">
                                    <td colSpan={5}>Balloon Payment at Maturity</td>
                                    <td className="num">{fmtFull(proj.balloon_payment)}</td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            )}

            {/* DISPOSITION */}
            {disp && (
                <div className="two-col" style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                    <div>
                        <h2>Sale Proceeds</h2>
                        <table>
                            <tbody>
                                <tr><td>Gross Sale Price</td><td className="num">{fmtFull(disp.gross_sale_price || 0)}</td></tr>
                                <tr><td>Selling Costs</td><td className="num">({fmtFull(disp.selling_costs || 0)})</td></tr>
                                <tr className="total-row"><td>Net Sale Price</td><td className="num">{fmtFull(disp.net_sale_price || 0)}</td></tr>
                            </tbody>
                        </table>
                    </div>
                    <div>
                        <h2>Net Proceeds</h2>
                        <table>
                            <tbody>
                                <tr><td>Broker Fee</td><td className="num">({fmtFull(disp.broker_fee || 0)})</td></tr>
                                <tr><td>Lender Fee</td><td className="num">({fmtFull(disp.lender_fee || 0)})</td></tr>
                                <tr><td>Pre-pay Penalty</td><td className="num">({fmtFull(disp.prepay_penalty || 0)})</td></tr>
                                <tr><td>Loan Balance Payoff</td><td className="num">({fmtFull(disp.current_loan_balance || 0)})</td></tr>
                                <tr className="total-row"><td>Net Proceeds</td><td className="num">{fmtFull(disp.net_proceeds || 0)}</td></tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            )}

            {/* RESIDENTIAL UNIT MIX */}
            {rentRoll.length > 0 && (
                <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                    <h2>Residential Unit Mix</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Unit Type</th>
                                <th>Beds</th>
                                <th>Baths</th>
                                <th>SF</th>
                                <th>Rent / Month</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rentRoll.map((u: any, i: number) => (
                                <tr key={i}>
                                    <td>Unit {i + 1}</td>
                                    <td className="num">{u.bedrooms || u.beds || '—'}</td>
                                    <td className="num">{u.bathrooms || u.baths || '—'}</td>
                                    <td className="num">{(u.square_feet || u.sf || 0).toLocaleString()}</td>
                                    <td className="num">{fmtFull(u.rent_per_month || u.monthly_rent || 0)}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            {/* COMMERCIAL TENANTS */}
            {commercialRoll.length > 0 && (
                <div style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                    <h2>Commercial Tenants</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Tenant</th>
                                <th>SF</th>
                                <th>Rent $/SF/Yr</th>
                            </tr>
                        </thead>
                        <tbody>
                            {commercialRoll.map((t: any, i: number) => (
                                <tr key={i}>
                                    <td>{t.tenant_name || `Tenant ${i + 1}`}</td>
                                    <td className="num">{(t.square_feet || t.sf || 0).toLocaleString()}</td>
                                    <td className="num">{fmtFull(t.rent_per_sf_per_year || t.rent_psf || 0)}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            <PrintFooter />
        </div>
    )
}

// ─── SHARED FOOTER ───────────────────────────────────────────────────

function PrintFooter() {
    return (
        <div className="footer">
            <p>Generated by DealLens | {new Date().toLocaleDateString()}</p>
        </div>
    )
}

// ─── PRINT STYLES ────────────────────────────────────────────────────

const printStyles = `
    * { box-sizing: border-box; margin: 0; padding: 0; }

    .print-page {
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
        color: #111;
        background: #fff;
        max-width: 900px;
        margin: 0 auto;
        padding: 32px 40px;
        font-size: 13px;
        line-height: 1.5;
    }

    .header {
        border-bottom: 3px solid ${GOLD};
        padding-bottom: 16px;
        margin-bottom: 24px;
    }

    .header-row {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
    }

    .header-brand {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 6px;
        flex-shrink: 0;
    }

    .header-logo {
        height: 50px;
        max-width: 160px;
        object-fit: contain;
    }

    .header .company-name {
        font-size: 15px;
        font-weight: 700;
        color: #444;
        text-transform: uppercase;
        letter-spacing: 1.5px;
    }

    .header-contact {
        display: flex;
        gap: 8px;
        font-size: 11.5px;
        color: #777;
    }

    .header-contact span + span::before {
        content: '|';
        margin-right: 8px;
        color: #ccc;
    }

    .header h1 {
        font-size: 28px;
        font-weight: 700;
        color: ${GOLD};
        margin-bottom: 4px;
        letter-spacing: 0.5px;
    }

    .header .subtitle {
        font-size: 14px;
        color: #555;
    }

    .header .label {
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 2px;
        color: #999;
        margin-top: 8px;
    }

    h2 {
        font-size: 16px;
        font-weight: 600;
        color: ${GOLD};
        margin: 24px 0 8px 0;
        padding-bottom: 4px;
        border-bottom: 1px solid #eee;
    }

    .table-subtitle {
        font-size: 11px;
        color: #888;
        margin-bottom: 8px;
    }

    table {
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 16px;
        font-size: 12px;
    }

    thead tr {
        background: #f8f3e8;
    }

    th {
        text-align: left;
        padding: 8px 12px;
        font-weight: 600;
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #7a6530;
        border-bottom: 2px solid #e8dfc8;
    }

    td {
        padding: 6px 12px;
        border-bottom: 1px solid #eee;
        color: #333;
    }

    .num {
        text-align: right;
        font-variant-numeric: tabular-nums;
        font-family: 'SF Mono', 'Menlo', 'Monaco', monospace;
    }

    .pct {
        text-align: right;
        font-size: 11px;
        color: #999;
    }

    .total-row td {
        font-weight: 700;
        color: ${GOLD};
        border-top: 2px solid ${GOLD};
        border-bottom: none;
    }

    .highlight-row td {
        font-weight: 600;
        color: ${GOLD};
        background: #fdf8ec;
    }

    .exit-row td {
        font-weight: 600;
        color: ${GOLD};
        background: #fdf8ec;
    }

    .two-col {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 24px;
    }

    .two-col h2 { margin-top: 16px; }


    .sensitivity th.base,
    .sensitivity td.base {
        font-weight: 700;
        color: ${GOLD};
    }

    .sensitivity .base-cell {
        text-align: right;
        font-weight: 700;
        color: ${GOLD};
        background: #fdf8ec;
        font-variant-numeric: tabular-nums;
        font-family: 'SF Mono', 'Menlo', 'Monaco', monospace;
    }

    .footer {
        margin-top: 32px;
        padding-top: 12px;
        border-top: 1px solid #ddd;
        text-align: center;
        font-size: 10px;
        color: #aaa;
    }

    @media print {
        body { background: #fff !important; }
        .print-page { padding: 16px 24px; max-width: 100%; }
        h2 { break-after: avoid; }
        table { break-inside: avoid; page-break-inside: avoid; }
        tr { break-inside: avoid; }
        .two-col { break-inside: avoid; page-break-inside: avoid; }
    }
`
