'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { motion, useInView } from 'framer-motion'
import { OwlLogo } from '@/components/ui/OwlLogo'

// ─── Animated counter ─────────────────────────────────────────
function useCountUp(end: number, duration: number, decimals: number, shouldStart: boolean) {
  const [value, setValue] = useState(0)
  const frameRef = useRef<number>(0)
  const easeOutCubic = useCallback((t: number) => 1 - Math.pow(1 - t, 3), [])
  useEffect(() => {
    if (!shouldStart) return
    const start = performance.now()
    function update(now: number) {
      const progress = Math.min((now - start) / duration, 1)
      setValue(Number((end * easeOutCubic(progress)).toFixed(decimals)))
      if (progress < 1) frameRef.current = requestAnimationFrame(update)
    }
    frameRef.current = requestAnimationFrame(update)
    return () => cancelAnimationFrame(frameRef.current)
  }, [end, duration, decimals, shouldStart, easeOutCubic])
  return value
}

function Counter({ value, suffix = '', decimals = 0 }: { value: number; suffix?: string; decimals?: number }) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { once: true, amount: 0.3 })
  const current = useCountUp(value, 1400, decimals, inView)
  return <span ref={ref}>{current.toFixed(decimals)}{suffix}</span>
}

// ─── Reveal wrapper ───────────────────────────────────────────
function Reveal({
  children,
  delay = 0,
  className = '',
}: {
  children: React.ReactNode
  delay?: number
  className?: string
}) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{ duration: 0.9, ease: [0.2, 0.8, 0.2, 1], delay }}
    >
      {children}
    </motion.div>
  )
}

// ─── Nav ──────────────────────────────────────────────────────
function Nav() {
  return (
    <nav className="sticky top-0 z-50 border-b border-[color:var(--ll-line)] bg-[rgba(244,242,237,0.72)] backdrop-blur-[18px] [backdrop-filter:blur(18px)_saturate(140%)]">
      <div className="mx-auto flex max-w-[1240px] items-center justify-between px-8 py-4">
        <Link href="/" className="flex items-center gap-3 font-display text-[26px] leading-none tracking-tight text-[color:var(--ll-ink)] no-underline">
          <OwlLogo size={44} color="#B08E40" className="drop-shadow-[0_2px_4px_rgba(200,169,96,0.25)]" />
          DealLens
        </Link>
        <div className="hidden items-center gap-8 text-sm text-[color:var(--ll-ink-2)] md:flex">
          <a href="#how" className="transition-colors hover:text-[color:var(--ll-ink)]">How it works</a>
          <a href="#deals" className="transition-colors hover:text-[color:var(--ll-ink)]">Deal types</a>
          <a href="#engine" className="transition-colors hover:text-[color:var(--ll-ink)]">Engine</a>
          <a href="#features" className="transition-colors hover:text-[color:var(--ll-ink)]">Platform</a>
          <Link href="/login" className="ll-nav-cta">Start free</Link>
        </div>
      </div>
    </nav>
  )
}

// ─── Hero ─────────────────────────────────────────────────────
function HeroStage() {
  const [hovered, setHovered] = useState(false)
  const years = Array.from({ length: 10 }, (_, i) => i + 1)
  const cashFlows = [-42, -28, 3.2, 4.8, 5.6, 6.1, 6.4, 6.7, 7.0, 58]
  const absMax = Math.max(...cashFlows.map(Math.abs))
  const waterfall = [
    { lbl: '8% Pref', v: 28, color: 'var(--ll-ink-3)' },
    { lbl: 'Catchup', v: 12, color: 'var(--ll-ink-4)' },
    { lbl: '70/30 Tier', v: 36, color: 'var(--ll-gold)' },
    { lbl: '50/50 Promote', v: 24, color: 'var(--ll-gold-2)' },
  ]
  const totalW = waterfall.reduce((s, w) => s + w.v, 0)
  return (
    <div
      className={`ll-hero-stage ${hovered ? 'hovered' : ''}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <div className="ll-stage-floor" />
      <div className="ll-stage-inner">
        <div className="ll-app-browser">
          <div className="ll-ab-chrome">
            <div className="ll-ab-dots"><span className="ll-r" /><span className="ll-y" /><span className="ll-g" /></div>
            <div className="ll-ab-url"><span className="ll-lock">⌂</span>app.deallens.io / deals / current</div>
            <div className="ll-ab-actions"><span>↻</span><span>☰</span></div>
          </div>
          <div className="ll-ab-body">
            <aside className="ll-ab-side">
              <div className="ll-ab-side-label">Workspace</div>
              <div className="ll-ab-nav-item active"><span className="ll-dot" /> Returns</div>
              <div className="ll-ab-nav-item">Cash Flow</div>
              <div className="ll-ab-nav-item">Waterfall</div>
              <div className="ll-ab-nav-item">Assumptions</div>
              <div className="ll-ab-nav-item">Sensitivity</div>
              <div className="ll-ab-side-label" style={{ marginTop: 20 }}>Deal Types</div>
              <div className="ll-ab-nav-item sm">Ground-Up</div>
              <div className="ll-ab-nav-item sm">Value-Add</div>
              <div className="ll-ab-nav-item sm">Refinance</div>
            </aside>
            <main className="ll-ab-main">
              <div className="ll-ab-toolbar">
                <div className="ll-ab-title">Returns Summary</div>
                <div className="ll-ab-tag">10-YR HOLD · LEVERED</div>
              </div>
              <div className="ll-ab-kpis">
                <div className="ll-ab-kpi gold">
                  <div className="ll-k-lbl">Deal IRR</div>
                  <div className="ll-k-val"><Counter value={18.7} suffix="%" decimals={1} /></div>
                </div>
                <div className="ll-ab-kpi">
                  <div className="ll-k-lbl">Equity Multiple</div>
                  <div className="ll-k-val"><Counter value={2.48} suffix="x" decimals={2} /></div>
                </div>
                <div className="ll-ab-kpi">
                  <div className="ll-k-lbl">Untrended YoC</div>
                  <div className="ll-k-val"><Counter value={7.8} suffix="%" decimals={1} /></div>
                </div>
                <div className="ll-ab-kpi">
                  <div className="ll-k-lbl">Avg DSCR</div>
                  <div className="ll-k-val"><Counter value={1.42} suffix="x" decimals={2} /></div>
                </div>
              </div>
              <div className="ll-ab-card">
                <div className="ll-ab-card-head">
                  <div>
                    <div className="ll-ch-title">10-Year Levered Cash Flow</div>
                    <div className="ll-ch-sub">$M · NET TO EQUITY</div>
                  </div>
                  <div className="ll-ch-legend"><span className="ll-lg-dot gold" /> Cash Flow</div>
                </div>
                <div className="ll-ab-bars">
                  {cashFlows.map((cf, i) => {
                    const h = (Math.abs(cf) / absMax) * 100
                    return (
                      <div className="ll-bar-col" key={i}>
                        <div className={`ll-b ${cf < 0 ? 'neg' : ''}`} style={{ height: `${h}%` }} />
                        <div className="ll-y">Y{years[i]}</div>
                      </div>
                    )
                  })}
                </div>
              </div>
              <div className="ll-ab-card">
                <div className="ll-ab-card-head">
                  <div>
                    <div className="ll-ch-title">GP/LP Waterfall</div>
                    <div className="ll-ch-sub">DISTRIBUTION BY TIER</div>
                  </div>
                  <div className="ll-ch-legend">4 tiers · N-tier catchup</div>
                </div>
                <div className="ll-ab-waterfall">
                  {waterfall.map((w, i) => (
                    <div className="ll-wf-seg" key={i} style={{ flex: w.v, background: w.color }}>
                      <span className="ll-wf-lbl">{w.lbl}</span>
                      <span className="ll-wf-pct">{((w.v / totalW) * 100).toFixed(0)}%</span>
                    </div>
                  ))}
                </div>
              </div>
            </main>
          </div>
        </div>
        <div className="ll-badge ll-b-irr">
          <div className="ll-b-ic up">
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M6 9V3M6 3L3 6M6 3L9 6" stroke="#6B8A5C" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </div>
          <div><div className="ll-b-lbl">IRR</div><div className="ll-b-val">18.7%</div></div>
        </div>
        <div className="ll-badge ll-b-dscr">
          <div className="ll-b-ic">
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2 9L5 6L7 8L10 3" stroke="#B08E40" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </div>
          <div><div className="ll-b-lbl">DSCR</div><div className="ll-b-val">1.42x</div></div>
        </div>
        <div className="ll-badge ll-b-verified">
          <div className="ll-b-ic check">
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 6L5 8.5L9.5 3.5" stroke="white" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </div>
          <div><div className="ll-b-lbl">Status</div><div className="ll-b-val">Math Verified</div></div>
        </div>
      </div>
    </div>
  )
}

function Hero() {
  return (
    <section className="ll-hero relative overflow-hidden pt-16 pb-[140px]">
      <div className="ll-hero-bg pointer-events-none absolute inset-0 overflow-hidden" />
      <div className="ll-hero-grid-bg pointer-events-none absolute inset-0" />
      <div className="relative mx-auto max-w-[1240px] px-8">
        <div className="ll-hero-inner">
          <div>
            <div className="ll-eyebrow mb-6"><span className="ll-eyebrow-dot" /> Real Estate Underwriting Engine</div>
            <h1 className="ll-hero-h1 mb-6 font-display leading-[1.02] tracking-[-0.02em]">
              Upload an OM. Get a fully linked <em>Excel proforma</em>. In minutes.
            </h1>
            <p className="ll-hero-sub mb-9 max-w-[520px] text-[color:var(--ll-ink-3)]">
              120-month DCF engine calibrated against real proformas. Institutional precision, without the institution.
            </p>
            <div className="mb-10 flex flex-wrap gap-3">
              <Link href="/login" className="ll-btn ll-btn-gold">
                Analyze Your First Deal <span>→</span>
              </Link>
              <a href="#how" className="ll-btn ll-btn-outline">See How It Works</a>
            </div>
            <div className="ll-hero-trust">
              <span>5 deal types live</span>
            </div>
          </div>
          <HeroStage />
        </div>
      </div>
    </section>
  )
}

// ─── Problem ──────────────────────────────────────────────────
function Problem() {
  return (
    <section className="ll-problem relative py-[100px]">
      <div className="mx-auto max-w-[1240px] px-8">
        <Reveal className="relative mx-auto max-w-[980px] text-center">
          <div className="ll-eyebrow mb-6"><span className="ll-eyebrow-dot" /> The Problem</div>
          <h2 className="ll-problem-h2 font-display leading-[1.12] tracking-[-0.015em]">
            Developers model <em>$50M deals</em> in{' '}
            <span className="ll-strike">broken spreadsheets</span> with hardcoded formulas, no version control, and zero auditability.
          </h2>
          <div className="ll-problem-note">One wrong cell reference can cost millions.</div>
        </Reveal>
      </div>
    </section>
  )
}

// ─── How it works ─────────────────────────────────────────────
function HowItWorks() {
  return (
    <section id="how" className="relative py-[120px]">
      <div className="mx-auto max-w-[1240px] px-8">
        <Reveal className="mb-[72px] text-center">
          <div className="ll-eyebrow mb-5"><span className="ll-eyebrow-dot" /> How It Works</div>
          <h2 className="ll-section-h2 mx-auto max-w-[820px] font-display">From OM to institutional-grade model in three moves.</h2>
          <p className="mx-auto mt-5 max-w-[640px] text-[18px] text-[color:var(--ll-ink-3)]">
            No templates to maintain. No wheels to reinvent. The engine does the modeling — you do the underwriting.
          </p>
        </Reveal>
        <Reveal className="ll-steps">
          <div className="ll-step">
            <div className="ll-step-node">01</div>
            <h3 className="font-display">Upload OM</h3>
            <p>Drop a PDF offering memorandum or enter assumptions manually. Our AI extracts rent rolls, construction budgets, and operating pro formas.</p>
            <div className="ll-step-visual">
              <div className="ll-sv-upload">
                <div className="ll-sv-icon" />
                <div className="ll-sv-meta">
                  <div className="ll-sv-name">Offering-Memorandum.pdf</div>
                  <div className="ll-sv-size">4.2 MB · 38 pages</div>
                </div>
                <div className="ll-sv-chk">✓</div>
              </div>
              <div className="ll-sv-lines">
                <div className="ll-sv-line"><span className="k">Units</span><span className="v">284</span></div>
                <div className="ll-sv-line"><span className="k">Stabilized Rent</span><span className="v">$2,140 / unit</span></div>
              </div>
            </div>
          </div>
          <div className="ll-step">
            <div className="ll-step-node">02</div>
            <h3 className="font-display">Engine Runs</h3>
            <p>120-month DCF with construction draws, vacancy ramp, perm takeout, and N-tier GP/LP waterfall. Calibrated to within 25 bps.</p>
            <div className="ll-step-visual">
              <div className="ll-sv-engine">
                <div className="ll-sv-bar b1"><span className="ll-lbl">S-Curve</span><div className="ll-track"><div className="ll-fill" /></div></div>
                <div className="ll-sv-bar b2"><span className="ll-lbl">Sizing</span><div className="ll-track"><div className="ll-fill" /></div></div>
                <div className="ll-sv-bar b3"><span className="ll-lbl">Waterfall</span><div className="ll-track"><div className="ll-fill" /></div></div>
                <div className="ll-sv-bar b4"><span className="ll-lbl">XIRR</span><div className="ll-track"><div className="ll-fill" /></div></div>
              </div>
            </div>
          </div>
          <div className="ll-step">
            <div className="ll-step-node">03</div>
            <h3 className="font-display">Download Excel</h3>
            <p>A fully linked workbook. Every cell traces to an assumption. Change a driver, the whole model recalculates natively.</p>
            <div className="ll-step-visual">
              <div className="ll-sv-excel">
                <div className="ll-sv-excel-header">
                  <div className="ll-xicon">X</div>
                  <div className="ll-fname">Deal_Model.xlsx</div>
                </div>
                <div className="ll-sv-grid">
                  <div className="ll-cell head"> </div>
                  <div className="ll-cell head">A</div>
                  <div className="ll-cell head">B</div>
                  <div className="ll-cell head">C</div>
                  <div className="ll-cell head">D</div>
                  <div className="ll-cell rh">1</div>
                  <div className="ll-cell">Rev</div>
                  <div className="ll-cell num">7.2M</div>
                  <div className="ll-cell num">7.6M</div>
                  <div className="ll-cell f">=SUM</div>
                  <div className="ll-cell rh">2</div>
                  <div className="ll-cell">NOI</div>
                  <div className="ll-cell num">4.1M</div>
                  <div className="ll-cell num">4.4M</div>
                  <div className="ll-cell f">=B2-C2</div>
                </div>
              </div>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  )
}

// ─── Excel section ────────────────────────────────────────────
function ExcelSection() {
  const rows = [
    { a: 'Vacancy', b: '5.0%', c: '4.5%', d: '4.0%', e: '4.0%', f: '4.0%', g: '4.0%', fm: false, sel: false },
    { a: 'Gross Rent', b: '7,284,000', c: '7,648,200', d: '7,992,368', e: '8,312,063', f: '8,644,545', g: '8,990,327', fm: true, sel: false },
    { a: 'Effective Rev', b: '6,919,800', c: '7,304,030', d: '7,672,673', e: '7,979,580', f: '8,298,763', g: '8,630,714', fm: true, sel: true },
    { a: 'OpEx', b: '(2,512,000)', c: '(2,587,360)', d: '(2,665,000)', e: '(2,744,951)', f: '(2,827,299)', g: '(2,912,118)', fm: false, sel: false },
    { a: 'NOI', b: '4,407,800', c: '4,716,670', d: '5,007,673', e: '5,234,629', f: '5,471,464', g: '5,718,596', fm: true, sel: false },
    { a: 'Debt Service', b: '(2,186,112)', c: '(2,186,112)', d: '(2,186,112)', e: '(2,186,112)', f: '(2,186,112)', g: '(2,186,112)', fm: false, sel: false },
    { a: 'CFADS', b: '2,221,688', c: '2,530,558', d: '2,821,561', e: '3,048,517', f: '3,285,352', g: '3,532,484', fm: true, sel: false },
  ]
  return (
    <section className="ll-excel-section relative overflow-hidden py-[120px]">
      <div className="mx-auto max-w-[1240px] px-8">
        <div className="ll-excel-inner">
          <Reveal>
            <div className="ll-eyebrow mb-5"><span className="ll-eyebrow-dot" /> Excel Export</div>
            <h2 className="ll-excel-h2 mb-5 font-display leading-[1.1]">Not a data dump. A <em>fully linked</em> financial model.</h2>
            <p className="ll-excel-lead mb-7 text-[17px] leading-[1.55] text-[color:var(--ll-ink-3)]">
              Every output traces to an assumption. Every formula is live. Drop it into your IC memo, extend it, audit it, own it.
            </p>
            <div className="ll-excel-callout mb-5">
              Change <code>vacancy</code> on the Assumptions tab and NOI, loan sizing, and IRR all recalculate natively in Excel.
            </div>
            <div className="ll-excel-highlights mt-6 flex flex-wrap gap-3">
              <div className="ll-excel-hl"><span className="ll-dot" /> All 5 deal types</div>
              <div className="ll-excel-hl"><span className="ll-dot" /> Live formulas</div>
              <div className="ll-excel-hl"><span className="ll-dot" /> Institutional trust</div>
            </div>
          </Reveal>
          <Reveal>
            <div className="ll-excel-mockup">
              <div className="ll-excel-window">
                <div className="ll-xl-titlebar">
                  <div className="ll-xl-dots"><span className="ll-r" /><span className="ll-y" /><span className="ll-g" /></div>
                  <div className="ll-xl-title">Deal_Proforma.xlsx — Excel</div>
                </div>
                <div className="ll-xl-ribbon">
                  <div className="ll-xl-tab">File</div>
                  <div className="ll-xl-tab active">Assumptions</div>
                  <div className="ll-xl-tab">Proforma</div>
                  <div className="ll-xl-tab">Waterfall</div>
                  <div className="ll-xl-tab">Returns</div>
                </div>
                <div className="ll-xl-formula-bar">
                  <span className="ll-fname">C5</span>
                  <span className="ll-fcontent">=C4 * (1 - C2) - C6</span>
                </div>
                <div className="ll-xl-grid">
                  <div className="ll-xl-cell head"> </div>
                  <div className="ll-xl-cell head">A</div>
                  <div className="ll-xl-cell head">B</div>
                  <div className="ll-xl-cell head">C</div>
                  <div className="ll-xl-cell head">D</div>
                  <div className="ll-xl-cell head">E</div>
                  <div className="ll-xl-cell head">F</div>
                  <div className="ll-xl-cell head">G</div>
                  {rows.map((r, i) => (
                    <div key={i} style={{ display: 'contents' }}>
                      <div className="ll-xl-cell rh">{i + 1}</div>
                      <div className="ll-xl-cell">{r.a}</div>
                      {(['b', 'c', 'd', 'e', 'f', 'g'] as const).map((k) => {
                        let cls = 'll-xl-cell num'
                        if (r.fm) cls += ' formula'
                        if (r.sel && k === 'c') cls += ' selected'
                        return <div key={k} className={cls}>{r[k]}</div>
                      })}
                    </div>
                  ))}
                </div>
                <div className="ll-xl-tabs">
                  <div className="ll-xl-sheet">Cover</div>
                  <div className="ll-xl-sheet active">Assumptions</div>
                  <div className="ll-xl-sheet">Proforma</div>
                  <div className="ll-xl-sheet">Debt</div>
                  <div className="ll-xl-sheet">Waterfall</div>
                  <div className="ll-xl-sheet">Returns</div>
                </div>
              </div>
              <div className="ll-excel-badge">
                <span className="gold">✓</span> Math Verified
              </div>
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  )
}

// ─── Deal Types ───────────────────────────────────────────────
const DEALS = [
  {
    t: 'Ground-Up Development',
    d: 'Construction draws, lease-up ramp, perm takeout. S-curve cost phasing with delay risk.',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M4 20V9L12 4L20 9V20" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /><path d="M9 20V14H15V20" stroke="#C8A960" strokeWidth="1.6" strokeLinejoin="round" /><path d="M3 20H21" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" /></svg>
    ),
  },
  {
    t: 'Value-Add Acquisition',
    d: 'In-place NOI, reno CapEx by unit, post-reno rent lifts, and stabilized exit cap.',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M4 18L10 12L14 16L20 10" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /><path d="M15 10H20V15" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /><path d="M4 21H20" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" /></svg>
    ),
  },
  {
    t: 'Refinance',
    d: 'Cash-out test, DSCR constraint, rate-lock modeling. Preserve basis, free up equity.',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M4 8C5.5 5 8.5 3 12 3C16 3 19 6 20 9" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" /><path d="M20 16C18.5 19 15.5 21 12 21C8 21 5 18 4 15" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" /><path d="M16 9H20V5" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /><path d="M8 15H4V19" stroke="#C8A960" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
    ),
  },
  {
    t: 'Acquisition / Disposition',
    d: 'Full-cycle buy, hold, sell. Exit-cap sensitivity and levered vs unlevered splits.',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none"><rect x="3" y="8" width="18" height="12" rx="1.5" stroke="#C8A960" strokeWidth="1.6" /><path d="M8 8V5.5A1.5 1.5 0 0 1 9.5 4H14.5A1.5 1.5 0 0 1 16 5.5V8" stroke="#C8A960" strokeWidth="1.6" /><path d="M3 13H21" stroke="#C8A960" strokeWidth="1.6" /></svg>
    ),
  },
  {
    t: 'Fix-and-Flip',
    d: 'Short-hold rehab projects. Hard money, holding costs, ARV-based exit, and IRR by month.',
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M13 3L5 14H11L10 21L18 10H12L13 3Z" stroke="#C8A960" strokeWidth="1.6" strokeLinejoin="round" /></svg>
    ),
  },
]

function DealTypes() {
  return (
    <section id="deals" className="py-[120px]">
      <div className="mx-auto max-w-[1240px] px-8">
        <Reveal className="mb-[72px] text-center">
          <div className="ll-eyebrow mb-5"><span className="ll-eyebrow-dot" /> Deal Types</div>
          <h2 className="ll-section-h2 mx-auto max-w-[820px] font-display">Five underwriting playbooks. <em>All live.</em></h2>
          <p className="mx-auto mt-5 max-w-[640px] text-[18px] text-[color:var(--ll-ink-3)]">
            Every product type gets first-class treatment — not a toggle buried in a config.
          </p>
        </Reveal>
        <div className="ll-deals-grid">
          {DEALS.map((d, i) => (
            <Reveal key={i} delay={i * 0.06}>
              <motion.div className="ll-deal" whileHover={{ y: -4 }} transition={{ duration: 0.3 }}>
                <span className="ll-live">Live</span>
                <div className="ll-deal-icon">{d.icon}</div>
                <h3 className="font-display">{d.t}</h3>
                <p>{d.d}</p>
              </motion.div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  )
}

// ─── Engine (dark) ────────────────────────────────────────────
const ENGINE = [
  { t: 'S-Curve Construction', d: 'Beta-distribution draw scheduling models the real cost phasing of a build — front-weighted, middle-peak, or back-loaded.', tag: 'Beta distribution' },
  { t: 'Constraint-Based Sizing', d: 'Loans size against the binding constraint: LTV, LTC, DSCR, or debt yield. The engine picks the tightest automatically.', tag: 'LTV · LTC · DSCR · DY' },
  { t: 'GP/LP Waterfall', d: 'N-tier IRR-based promote structure with catchup, preferred returns, and full cash-on-cash auditing.', tag: 'N-tier · Catchup' },
  { t: 'XIRR + Equity Multiple', d: 'Exact date-weighted returns over 120 monthly periods. No annual approximations, no compounding drift.', tag: '120-month DCF' },
]

function Engine() {
  return (
    <section id="engine" className="ll-engine relative overflow-hidden py-[120px]">
      <div className="relative z-[1] mx-auto max-w-[1240px] px-8">
        <Reveal className="mb-[72px] text-center">
          <div className="ll-eyebrow mb-5"><span className="ll-eyebrow-dot" /> Under the Hood</div>
          <h2 className="ll-section-h2 mx-auto max-w-[820px] font-display text-[color:var(--ll-stone)]">An engine calibrated against real proformas.</h2>
          <p className="mx-auto mt-5 max-w-[640px] text-[18px] text-[rgba(244,242,237,0.6)]">
            Four primitives do the heavy lifting. Each one tested, versioned, and open to inspection.
          </p>
        </Reveal>
        <div className="ll-engine-grid">
          {ENGINE.map((e, i) => (
            <Reveal key={i} delay={i * 0.08}>
              <motion.div className="ll-engine-card" whileHover={{ y: -4 }} transition={{ duration: 0.3 }}>
                <div className="ll-eicon">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                    <circle cx="12" cy="12" r="8" stroke="#C8A960" strokeWidth="1.6" />
                    <circle cx="12" cy="12" r="3" fill="#C8A960" />
                  </svg>
                </div>
                <h3 className="font-display">{e.t}</h3>
                <p>{e.d}</p>
                <span className="ll-engine-tag">{e.tag}</span>
              </motion.div>
            </Reveal>
          ))}
        </div>
        <Reveal>
          <div className="ll-stats-bar">
            <div className="ll-stat">
              <div className="ll-val"><Counter value={25} /> bps</div>
              <div className="ll-lbl">Calibration Tolerance</div>
            </div>
            <div className="ll-stat">
              <div className="ll-val"><Counter value={120} /></div>
              <div className="ll-lbl">Monthly Cash Flow Points</div>
            </div>
            <div className="ll-stat">
              <div className="ll-val"><Counter value={381} /></div>
              <div className="ll-lbl">Regression Tests</div>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  )
}

// ─── Platform Features ────────────────────────────────────────
function MonteCarloViz() {
  const bars = [6, 12, 22, 38, 58, 78, 92, 88, 72, 54, 36, 22, 14, 8, 4]
  return <div className="ll-viz-histogram">{bars.map((h, i) => <div className="ll-h" key={i} style={{ height: `${h}%` }} />)}</div>
}
function ScenariosViz() {
  return (
    <div className="ll-viz-scenarios">
      <div className="ll-viz-scenario"><span className="n">Conservative Lender</span><span className="v">12.1%</span></div>
      <div className="ll-viz-scenario active"><span className="n">Aggressive Sponsor</span><span className="v">22.4%</span></div>
      <div className="ll-viz-scenario"><span className="n">Institutional LP</span><span className="v">16.8%</span></div>
    </div>
  )
}
function PdfViz() {
  return (
    <div className="ll-viz-pdf">
      <div className="ll-pdf-icon">OM</div>
      <div className="ll-arrow">→</div>
      <div className="ll-extracted">
        <div className="ll-row"><span className="k">Units</span><span className="v">284</span></div>
        <div className="ll-row"><span className="k">Rent</span><span className="v">$2,140</span></div>
        <div className="ll-row"><span className="k">Cap</span><span className="v">5.25%</span></div>
      </div>
    </div>
  )
}
function ChecksViz() {
  return (
    <div className="ll-viz-checks">
      <div className="ll-viz-check"><span className="ll-chk">✓</span><span className="ll-label">Sources = Uses</span></div>
      <div className="ll-viz-check"><span className="ll-chk">✓</span><span className="ll-label">NOI reconciles</span></div>
      <div className="ll-viz-check"><span className="ll-chk">✓</span><span className="ll-label">Waterfall clears</span></div>
    </div>
  )
}
function RatesViz() {
  return (
    <div className="ll-viz-rates">
      <div className="ll-viz-rate"><span className="n">10Y UST</span><span className="v">4.12%<span className="ll-delta">▲ 3bps</span></span></div>
      <div className="ll-viz-rate"><span className="n">SOFR</span><span className="v">5.31%<span className="ll-delta down">▼ 2bps</span></span></div>
      <div className="ll-viz-rate"><span className="n">BBB Spread</span><span className="v">155bps<span className="ll-delta">▲ 4bps</span></span></div>
    </div>
  )
}
function TogglesViz() {
  return (
    <div className="ll-viz-toggles">
      <div className="ll-viz-toggle on"><span>Monthly DCF</span><span className="ll-sw" /></div>
      <div className="ll-viz-toggle on"><span>Exit Cap</span><span className="ll-sw" /></div>
      <div className="ll-viz-toggle"><span>Terminal Val</span><span className="ll-sw" /></div>
      <div className="ll-viz-toggle on"><span>Catchup</span><span className="ll-sw" /></div>
    </div>
  )
}

const FEATURES = [
  { t: 'Monte Carlo Risk Analysis', d: '1,000 simulations across rent, cap rate, and construction cost variance. IRR histogram at a glance.', viz: <MonteCarloViz /> },
  { t: 'Scenario Presets', d: 'Conservative Lender, Aggressive Sponsor, Institutional LP — swap assumption sets with one click.', viz: <ScenariosViz /> },
  { t: 'OM Auto-Extraction', d: 'Upload a PDF offering memorandum. AI extracts units, rents, expenses, and construction assumptions.', viz: <PdfViz /> },
  { t: 'Math Guardrails', d: 'Three-level validation catches circularities, ties out sources-and-uses, and earns the Math Verified badge.', viz: <ChecksViz /> },
  { t: 'Market Rates', d: 'Live FRED API integration for Treasuries, SOFR, and credit spreads. Your cost of capital, always current.', viz: <RatesViz /> },
  { t: 'Methodology Toggles', d: 'Six calculation toggles across all engines — monthly vs annual DCF, exit cap vs terminal, catchup on/off.', viz: <TogglesViz /> },
]

function PlatformFeatures() {
  return (
    <section id="features" className="py-[120px]">
      <div className="mx-auto max-w-[1240px] px-8">
        <Reveal className="mb-[72px] text-center">
          <div className="ll-eyebrow mb-5"><span className="ll-eyebrow-dot" /> Platform</div>
          <h2 className="ll-section-h2 mx-auto max-w-[820px] font-display">Everything an institutional underwriter needs.</h2>
          <p className="mx-auto mt-5 max-w-[640px] text-[18px] text-[color:var(--ll-ink-3)]">
            Not one feature bolted on. A coherent platform where every tool speaks to the engine beneath.
          </p>
        </Reveal>
        <div className="ll-features-grid">
          {FEATURES.map((f, i) => (
            <Reveal key={i} delay={i * 0.06}>
              <motion.div className="ll-feature" whileHover={{ y: -4 }} transition={{ duration: 0.3 }}>
                <div className="ll-feature-vis">{f.viz}</div>
                <h3 className="font-display">{f.t}</h3>
                <p>{f.d}</p>
              </motion.div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  )
}

// ─── Roadmap ──────────────────────────────────────────────────
const ROADMAP = [
  { t: 'Deal-vs-Deal Comparison', d: 'Side-by-side underwriting across multiple opportunities. Sort by IRR, equity multiple, or risk-adjusted return.' },
  { t: 'Market Comps Integration', d: 'Pull live sale and rent comps from CoStar, REIS, and AxioMetrics directly into your assumption layer.' },
  { t: 'American-Style Waterfall', d: 'Deal-by-deal promote calculation with lookback provisions and clawback mechanics for fund-level sponsors.' },
]

function Roadmap() {
  return (
    <section className="py-[120px]">
      <div className="mx-auto max-w-[1240px] px-8">
        <Reveal className="mb-[72px] text-center">
          <div className="ll-eyebrow mb-5"><span className="ll-eyebrow-dot" /> Roadmap</div>
          <h2 className="ll-section-h2 mx-auto max-w-[820px] font-display">What we&apos;re shipping next.</h2>
          <p className="mx-auto mt-5 max-w-[640px] text-[18px] text-[color:var(--ll-ink-3)]">
            A public roadmap, because we build with our users — not for them.
          </p>
        </Reveal>
        <div className="ll-roadmap-grid">
          {ROADMAP.map((r, i) => (
            <Reveal key={i} delay={i * 0.06}>
              <motion.div className="ll-roadmap-card" whileHover={{ y: -4 }} transition={{ duration: 0.3 }}>
                <div className="ll-roadmap-badge">Q2 — Q3 2026</div>
                <h3 className="font-display">{r.t}</h3>
                <p>{r.d}</p>
              </motion.div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  )
}

// ─── Final CTA ────────────────────────────────────────────────
function FinalCTA() {
  return (
    <section id="cta" className="ll-final-cta relative overflow-hidden py-[140px] text-center">
      <div className="relative mx-auto max-w-[1240px] px-8">
        <Reveal>
          <div className="ll-sigil" />
          <h2 className="ll-final-h2 font-display leading-[1.02] tracking-[-0.02em]">
            Ready to <em>underwrite?</em>
          </h2>
          <p className="mx-auto mt-6 max-w-[560px] text-[18px] text-[color:var(--ll-ink-3)]">
            Your first deal is free. No credit card, no demo call, no &quot;contact sales.&quot; Upload an OM and download a model in the next five minutes.
          </p>
          <Link href="/login" className="ll-btn ll-btn-gold mt-9 inline-flex" style={{ fontSize: 16, padding: '16px 26px' }}>
            Start Underwriting <span>→</span>
          </Link>
        </Reveal>
      </div>
    </section>
  )
}

// ─── Footer ───────────────────────────────────────────────────
function Footer() {
  return (
    <footer className="border-t border-[color:var(--ll-line)] py-10">
      <div className="mx-auto max-w-[1240px] px-8">
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div className="text-[13px] text-[color:var(--ll-ink-4)]">© 2026 DealLens by PyThonicsLabs. All rights reserved.</div>
          <div className="flex gap-6 text-[13px]">
            <a href="#" className="text-[color:var(--ll-ink-3)] hover:text-[color:var(--ll-ink)]">Terms</a>
            <a href="#" className="text-[color:var(--ll-ink-3)] hover:text-[color:var(--ll-ink)]">Privacy</a>
            <a href="#" className="text-[color:var(--ll-ink-3)] hover:text-[color:var(--ll-ink)]">Security</a>
            <a href="#" className="text-[color:var(--ll-ink-3)] hover:text-[color:var(--ll-ink)]">Contact</a>
          </div>
        </div>
      </div>
    </footer>
  )
}

// ─── Scoped styles ────────────────────────────────────────────
const LANDING_CSS = `
      :root {
        --ll-stone: #F4F2ED;
        --ll-stone-2: #EAE6DC;
        --ll-stone-3: #DED8C9;
        --ll-ink: #1C1B17;
        --ll-ink-2: #3B3A34;
        --ll-ink-3: #6B6A62;
        --ll-ink-4: #9A9890;
        --ll-gold: #C8A960;
        --ll-gold-2: #B08E40;
        --ll-gold-3: #E8D9A8;
        --ll-white: #FEFDFA;
        --ll-line: rgba(28, 27, 23, 0.08);
        --ll-line-strong: rgba(28, 27, 23, 0.14);
        --ll-shadow-sm: 0 1px 2px rgba(28,27,23,0.04), 0 1px 3px rgba(28,27,23,0.06);
        --ll-shadow-md: 0 2px 4px rgba(28,27,23,0.04), 0 8px 24px rgba(28,27,23,0.08);
        --ll-shadow-lg: 0 12px 24px rgba(28,27,23,0.08), 0 32px 64px rgba(28,27,23,0.12);
        --ll-shadow-xl: 0 24px 48px rgba(28,27,23,0.12), 0 48px 96px rgba(28,27,23,0.18);
        --ll-shadow-gold: 0 8px 24px rgba(200, 169, 96, 0.28), 0 2px 6px rgba(200,169,96,0.18);
      }
      html { scroll-behavior: smooth; }
      body.ll-landing-body { background: var(--ll-stone); color: var(--ll-ink); overflow-x: hidden; }
      body.ll-landing-body::selection { background: var(--ll-gold); color: var(--ll-ink); }

      /* Grain overlay */
      body.ll-landing-body::before {
        content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 100; opacity: 0.035;
        background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
      }

      /* Eyebrow */
      .ll-eyebrow {
        display: inline-flex; align-items: center; gap: 8px;
        font-family: var(--font-mono), 'JetBrains Mono', ui-monospace, monospace;
        font-size: 11px; letter-spacing: 0.12em; text-transform: uppercase;
        color: var(--ll-gold-2); padding: 6px 12px;
        background: rgba(200,169,96,0.1);
        border: 1px solid rgba(200,169,96,0.25);
        border-radius: 100px;
      }
      .ll-eyebrow-dot {
        width: 6px; height: 6px; border-radius: 50%; background: var(--ll-gold);
        box-shadow: 0 0 8px var(--ll-gold);
        animation: ll-pulse 2s ease-in-out infinite;
      }
      @keyframes ll-pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.5; transform: scale(1.2); }
      }

      /* Nav CTA */
      .ll-nav-cta {
        padding: 9px 16px; color: #1C1B17 !important;
        background: linear-gradient(180deg, #D4B773 0%, var(--ll-gold) 50%, var(--ll-gold-2) 100%);
        border-radius: 8px; font-size: 14px; font-weight: 600;
        text-decoration: none; transition: all 0.2s;
        box-shadow: 0 4px 12px rgba(200,169,96,0.3), inset 0 1px 0 rgba(255,255,255,0.4);
      }
      .ll-nav-cta:hover { transform: translateY(-1px); box-shadow: 0 6px 16px rgba(200,169,96,0.4), inset 0 1px 0 rgba(255,255,255,0.4); }

      /* Buttons */
      .ll-btn {
        display: inline-flex; align-items: center; gap: 8px;
        padding: 14px 22px; border-radius: 10px; font-size: 15px; font-weight: 500;
        text-decoration: none; border: none; cursor: pointer;
        transition: all 0.25s cubic-bezier(.2,.8,.2,1);
        font-family: inherit;
      }
      .ll-btn-gold {
        background: linear-gradient(180deg, #D4B773 0%, var(--ll-gold) 50%, var(--ll-gold-2) 100%);
        color: #1C1B17;
        box-shadow: var(--ll-shadow-gold), inset 0 1px 0 rgba(255,255,255,0.4);
      }
      .ll-btn-gold:hover {
        transform: translateY(-2px);
        box-shadow: 0 14px 28px rgba(200,169,96,0.38), 0 4px 10px rgba(200,169,96,0.22), inset 0 1px 0 rgba(255,255,255,0.4);
      }
      .ll-btn-outline {
        background: rgba(255,255,255,0.5); color: var(--ll-ink);
        border: 1px solid var(--ll-line-strong);
        backdrop-filter: blur(12px);
      }
      .ll-btn-outline:hover { background: var(--ll-white); transform: translateY(-2px); box-shadow: var(--ll-shadow-md); }

      /* Hero */
      .ll-hero-bg::before {
        content: ''; position: absolute; top: -200px; right: -200px; width: 800px; height: 800px;
        background: radial-gradient(circle, rgba(200,169,96,0.22) 0%, transparent 60%);
        filter: blur(50px);
      }
      .ll-hero-bg::after {
        content: ''; position: absolute; bottom: -300px; left: -200px; width: 700px; height: 700px;
        background: radial-gradient(circle, rgba(200,169,96,0.08) 0%, transparent 60%);
        filter: blur(40px);
      }
      .ll-hero-grid-bg {
        background-image:
          linear-gradient(rgba(28,27,23,0.04) 1px, transparent 1px),
          linear-gradient(90deg, rgba(28,27,23,0.04) 1px, transparent 1px);
        background-size: 64px 64px;
        mask-image: radial-gradient(ellipse at 60% 30%, black 0%, transparent 70%);
        -webkit-mask-image: radial-gradient(ellipse at 60% 30%, black 0%, transparent 70%);
      }
      .ll-hero-inner { display: grid; grid-template-columns: 1fr 1.15fr; gap: 48px; align-items: center; position: relative; }
      .ll-hero-h1 { font-size: clamp(44px, 5.2vw, 72px); }
      .ll-hero-h1 em { font-style: italic; color: var(--ll-gold-2); position: relative; }
      .ll-hero-h1 em::after {
        content: ''; position: absolute; left: 0; right: 0; bottom: 4px; height: 10px;
        background: var(--ll-gold-3); z-index: -1; opacity: 0.6;
      }
      .ll-hero-sub { font-size: 19px; line-height: 1.55; }
      .ll-hero-trust {
        display: flex; align-items: center; gap: 10px;
        color: var(--ll-ink-4); font-size: 13px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace;
        letter-spacing: 0.08em; text-transform: uppercase;
      }
      .ll-hero-trust::before {
        content: ''; width: 6px; height: 6px; border-radius: 50%; background: var(--ll-gold);
        box-shadow: 0 0 8px var(--ll-gold);
      }

      /* Hero stage (3D browser) */
      .ll-hero-stage { position: relative; perspective: 1800px; perspective-origin: 50% 40%; height: 580px; }
      .ll-stage-floor {
        position: absolute; left: -5%; right: -5%; bottom: -30px; height: 80px;
        background: radial-gradient(ellipse at center, rgba(28,27,23,0.18) 0%, transparent 65%);
        filter: blur(18px); opacity: 0.8; transition: opacity 0.6s;
      }
      .ll-stage-inner { position: relative; width: 100%; height: 100%; transform-style: preserve-3d; }

      .ll-app-browser {
        position: absolute; inset: 0;
        background: var(--ll-white);
        border-radius: 14px; border: 1px solid var(--ll-line);
        box-shadow:
          0 1px 0 rgba(255,255,255,0.8) inset,
          0 2px 6px rgba(28,27,23,0.05),
          0 24px 48px rgba(28,27,23,0.14),
          0 48px 96px rgba(28,27,23,0.18);
        overflow: hidden;
        transform: rotateY(-14deg) rotateX(6deg) rotateZ(-0.5deg) translateZ(0);
        transform-origin: center center;
        transition: transform 0.7s cubic-bezier(.2,.8,.2,1), box-shadow 0.7s;
      }
      .ll-hero-stage.hovered .ll-app-browser {
        transform: rotateY(-6deg) rotateX(3deg) rotateZ(0deg) translateZ(20px);
        box-shadow:
          0 1px 0 rgba(255,255,255,0.8) inset,
          0 2px 6px rgba(28,27,23,0.05),
          0 32px 64px rgba(28,27,23,0.18),
          0 64px 120px rgba(28,27,23,0.22);
      }

      .ll-ab-chrome {
        display: flex; align-items: center; gap: 14px;
        height: 40px; padding: 0 14px;
        background: linear-gradient(180deg, #F8F6F1, #EFEAE0);
        border-bottom: 1px solid var(--ll-line);
      }
      .ll-ab-dots { display: flex; gap: 6px; }
      .ll-ab-dots span { width: 11px; height: 11px; border-radius: 50%; }
      .ll-ab-dots .ll-r { background: #E87C5B; }
      .ll-ab-dots .ll-y { background: #E8C45B; }
      .ll-ab-dots .ll-g { background: #8BA680; }
      .ll-ab-url {
        flex: 1; height: 24px; padding: 0 12px;
        background: var(--ll-white); border: 1px solid var(--ll-line);
        border-radius: 6px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 11px;
        color: var(--ll-ink-3); display: flex; align-items: center; gap: 8px;
      }
      .ll-ab-url .ll-lock { color: var(--ll-gold-2); }
      .ll-ab-actions { display: flex; gap: 10px; color: var(--ll-ink-4); font-size: 14px; }

      .ll-ab-body { display: grid; grid-template-columns: 160px 1fr; height: calc(100% - 40px); }
      .ll-ab-side {
        background: linear-gradient(180deg, #FAF8F3, #F4F2ED);
        border-right: 1px solid var(--ll-line);
        padding: 18px 10px; font-size: 12px;
      }
      .ll-ab-side-label {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px;
        letter-spacing: 0.14em; text-transform: uppercase; color: var(--ll-ink-4);
        padding: 0 10px 10px;
      }
      .ll-ab-nav-item {
        padding: 7px 10px; border-radius: 6px; color: var(--ll-ink-3);
        display: flex; align-items: center; gap: 8px; margin-bottom: 2px; font-size: 12px;
      }
      .ll-ab-nav-item.sm { font-size: 11px; color: var(--ll-ink-4); padding: 5px 10px; }
      .ll-ab-nav-item.active {
        background: rgba(200,169,96,0.12); color: var(--ll-gold-2); font-weight: 600;
      }
      .ll-ab-nav-item .ll-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--ll-gold); }

      .ll-ab-main { padding: 18px; overflow: hidden; }
      .ll-ab-toolbar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
      .ll-ab-title { font-family: var(--font-display), 'DM Serif Display', serif; font-size: 18px; color: var(--ll-ink); }
      .ll-ab-tag {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px;
        letter-spacing: 0.12em; color: var(--ll-ink-4);
        padding: 4px 8px; background: var(--ll-stone); border-radius: 5px;
        border: 1px solid var(--ll-line);
      }

      .ll-ab-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 14px; }
      .ll-ab-kpi {
        padding: 10px 12px; border-radius: 10px;
        background: linear-gradient(180deg, var(--ll-stone) 0%, rgba(244,242,237,0.4) 100%);
        border: 1px solid var(--ll-line);
      }
      .ll-ab-kpi.gold {
        background: linear-gradient(180deg, #FAF3E0 0%, #F4E9CF 100%);
        border-color: rgba(200,169,96,0.35);
      }
      .ll-k-lbl {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 8px;
        letter-spacing: 0.14em; color: var(--ll-ink-4); text-transform: uppercase; margin-bottom: 4px;
      }
      .ll-k-val { font-family: var(--font-display), 'DM Serif Display', serif; font-size: 22px; line-height: 1; color: var(--ll-ink); }
      .ll-ab-kpi.gold .ll-k-val { color: var(--ll-gold-2); }

      .ll-ab-card {
        padding: 12px 14px; border-radius: 10px;
        background: var(--ll-white); border: 1px solid var(--ll-line);
        margin-bottom: 10px;
      }
      .ll-ab-card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
      .ll-ch-title { font-family: var(--font-display), 'DM Serif Display', serif; font-size: 13px; color: var(--ll-ink); }
      .ll-ch-sub {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 8px;
        letter-spacing: 0.14em; color: var(--ll-ink-4); text-transform: uppercase; margin-top: 2px;
      }
      .ll-ch-legend {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px;
        color: var(--ll-ink-4); display: flex; align-items: center; gap: 6px;
      }
      .ll-lg-dot { width: 8px; height: 8px; border-radius: 2px; }
      .ll-lg-dot.gold { background: var(--ll-gold); }

      .ll-ab-bars { display: flex; align-items: flex-end; gap: 5px; height: 80px; padding-top: 4px; }
      .ll-bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 3px; height: 100%; justify-content: flex-end; }
      .ll-bar-col .ll-b {
        width: 100%;
        background: linear-gradient(180deg, var(--ll-gold) 0%, var(--ll-gold-2) 100%);
        border-radius: 2px 2px 0 0; min-height: 3px;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.3);
      }
      .ll-bar-col .ll-b.neg {
        background: linear-gradient(180deg, var(--ll-ink-4) 0%, var(--ll-ink-3) 100%);
        opacity: 0.4;
      }
      .ll-bar-col .ll-y { font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 7px; color: var(--ll-ink-4); }

      .ll-ab-waterfall {
        display: flex; height: 36px; border-radius: 7px; overflow: hidden; border: 1px solid var(--ll-line);
      }
      .ll-wf-seg {
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 10px; color: white;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px;
        min-width: 0;
      }
      .ll-wf-lbl { text-transform: uppercase; letter-spacing: 0.05em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .ll-wf-pct { font-weight: 700; }

      /* Floating badges */
      .ll-badge {
        position: absolute;
        display: flex; align-items: center; gap: 10px;
        padding: 10px 14px;
        background: rgba(255, 255, 255, 0.72);
        backdrop-filter: blur(18px) saturate(160%);
        -webkit-backdrop-filter: blur(18px) saturate(160%);
        border: 1px solid rgba(255,255,255,0.9);
        border-radius: 12px;
        box-shadow:
          0 1px 0 rgba(255,255,255,0.8) inset,
          0 10px 24px rgba(28,27,23,0.12),
          0 2px 6px rgba(28,27,23,0.08);
        z-index: 3;
        transition: transform 0.7s cubic-bezier(.2,.8,.2,1);
      }
      .ll-badge .ll-b-ic {
        width: 26px; height: 26px; border-radius: 8px;
        display: flex; align-items: center; justify-content: center;
        background: rgba(255,255,255,0.8);
        border: 1px solid var(--ll-line);
      }
      .ll-badge .ll-b-ic.up { background: rgba(139,166,128,0.15); border-color: rgba(139,166,128,0.3); }
      .ll-badge .ll-b-ic.check {
        background: linear-gradient(180deg, var(--ll-gold), var(--ll-gold-2));
        border: none; box-shadow: 0 2px 6px rgba(200,169,96,0.3);
      }
      .ll-b-lbl {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 8px;
        letter-spacing: 0.14em; color: var(--ll-ink-4); text-transform: uppercase;
      }
      .ll-b-val {
        font-family: var(--font-display), 'DM Serif Display', serif; font-size: 16px;
        color: var(--ll-ink); line-height: 1.1; margin-top: 2px;
      }
      .ll-b-irr { top: -10px; right: -24px; transform: translateZ(80px); }
      .ll-b-dscr { top: 46%; left: -40px; transform: translateZ(60px); }
      .ll-b-verified {
        bottom: -18px; right: -18px;
        background: linear-gradient(180deg, #D4B773 0%, #C8A960 50%, #B08E40 100%) !important;
        backdrop-filter: none; -webkit-backdrop-filter: none;
        border: 1px solid rgba(255,255,255,0.4) !important;
        box-shadow:
          0 1px 0 rgba(255,255,255,0.5) inset,
          0 8px 20px rgba(200,169,96,0.45),
          0 20px 40px rgba(28,27,23,0.25),
          0 2px 4px rgba(28,27,23,0.15) !important;
        z-index: 20 !important;
        padding: 12px 16px;
        transform: translateZ(120px) !important;
      }
      .ll-hero-stage.hovered .ll-b-verified { transform: translateZ(120px) !important; }
      .ll-b-verified .ll-b-ic {
        background: rgba(255,255,255,0.2) !important;
        border: 1px solid rgba(255,255,255,0.5) !important;
        box-shadow: none !important;
      }
      .ll-b-verified .ll-b-lbl { color: rgba(255,255,255,0.75) !important; }
      .ll-b-verified .ll-b-val { color: #FFFFFF !important; }
      .ll-hero-stage.hovered .ll-b-irr { transform: translateZ(80px) translate(12px, -12px); }
      .ll-hero-stage.hovered .ll-b-dscr { transform: translateZ(60px) translate(-14px, -6px); }

      /* Problem */
      .ll-problem { background: linear-gradient(180deg, transparent 0%, rgba(28,27,23,0.02) 50%, transparent 100%); }
      .ll-problem-h2 { font-size: clamp(36px, 4.5vw, 56px); color: var(--ll-ink); }
      .ll-problem-h2 em { font-style: italic; color: var(--ll-gold-2); }
      .ll-strike { position: relative; display: inline-block; color: var(--ll-ink-3); }
      .ll-strike::after {
        content: ''; position: absolute; left: 0; right: 0; top: 55%; height: 2px;
        background: #B04040; transform: rotate(-2deg);
      }
      .ll-problem-note {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 12px;
        color: var(--ll-ink-4); letter-spacing: 0.1em; text-transform: uppercase; margin-top: 32px;
      }

      /* Section heading */
      .ll-section-h2 { font-size: clamp(36px, 4.5vw, 56px); line-height: 1.05; }
      .ll-section-h2 em { font-style: italic; color: var(--ll-gold-2); }

      /* Steps */
      .ll-steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 32px; position: relative; }
      .ll-steps::before {
        content: ''; position: absolute; top: 80px; left: 12%; right: 12%; height: 1px;
        background: linear-gradient(90deg, transparent 0%, var(--ll-gold) 20%, var(--ll-gold) 80%, transparent 100%);
      }
      .ll-step { position: relative; text-align: center; padding: 0 16px; }
      .ll-step-node {
        width: 52px; height: 52px; margin: 0 auto 28px;
        background: var(--ll-white); border-radius: 50%;
        border: 1px solid var(--ll-line-strong);
        display: flex; align-items: center; justify-content: center;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 14px; color: var(--ll-gold-2); font-weight: 600;
        position: relative; z-index: 2;
        box-shadow: var(--ll-shadow-md);
      }
      .ll-step-node::before {
        content: ''; position: absolute; inset: -6px;
        border: 1px solid var(--ll-gold); border-radius: 50%; opacity: 0.3;
      }
      .ll-step h3 { font-size: 24px; margin-bottom: 12px; }
      .ll-step p { color: var(--ll-ink-3); font-size: 15px; line-height: 1.55; max-width: 300px; margin: 0 auto 20px; }
      .ll-step-visual {
        margin-top: 20px; padding: 18px; border-radius: 12px;
        background: var(--ll-white); border: 1px solid var(--ll-line);
        box-shadow: var(--ll-shadow-sm); text-align: left; min-height: 140px;
        transition: transform 0.3s, box-shadow 0.3s;
      }
      .ll-step:hover .ll-step-visual { transform: translateY(-4px); box-shadow: var(--ll-shadow-md); }

      .ll-sv-upload {
        display: flex; align-items: center; gap: 12px;
        padding: 12px; border-radius: 8px;
        background: var(--ll-stone); border: 1px dashed var(--ll-line-strong);
      }
      .ll-sv-icon {
        width: 38px; height: 46px; border-radius: 3px;
        background: linear-gradient(135deg, #E87C5B, #C8613C);
        position: relative; flex-shrink: 0;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
      }
      .ll-sv-icon::before {
        content: 'PDF'; position: absolute; bottom: 4px; left: 0; right: 0;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px;
        text-align: center; color: white; font-weight: 700;
      }
      .ll-sv-meta { flex: 1; min-width: 0; }
      .ll-sv-name { font-size: 12px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .ll-sv-size { font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px; color: var(--ll-ink-4); margin-top: 2px; }
      .ll-sv-chk {
        width: 18px; height: 18px; border-radius: 50%;
        background: var(--ll-gold);
        display: flex; align-items: center; justify-content: center;
        color: white; font-size: 11px;
      }
      .ll-sv-lines { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }
      .ll-sv-line {
        display: flex; justify-content: space-between; padding: 6px 10px;
        background: var(--ll-stone); border-radius: 6px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
      }
      .ll-sv-line .k { color: var(--ll-ink-4); }
      .ll-sv-line .v { color: var(--ll-ink); font-weight: 600; }

      .ll-sv-engine { display: flex; flex-direction: column; gap: 8px; }
      .ll-sv-bar { display: flex; align-items: center; gap: 10px; }
      .ll-sv-bar .ll-lbl {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
        color: var(--ll-ink-4); width: 72px; text-transform: uppercase;
      }
      .ll-sv-bar .ll-track { flex: 1; height: 6px; background: var(--ll-stone); border-radius: 100px; overflow: hidden; }
      .ll-sv-bar .ll-fill {
        height: 100%;
        background: linear-gradient(90deg, var(--ll-gold), var(--ll-gold-2));
        border-radius: 100px;
        animation: ll-loadBar 2s ease-out forwards;
      }
      @keyframes ll-loadBar { from { width: 0; } }
      .ll-sv-bar.b1 .ll-fill { width: 92%; }
      .ll-sv-bar.b2 .ll-fill { width: 78%; animation-delay: 0.2s; }
      .ll-sv-bar.b3 .ll-fill { width: 65%; animation-delay: 0.4s; }
      .ll-sv-bar.b4 .ll-fill { width: 88%; animation-delay: 0.6s; }

      .ll-sv-excel {
        padding: 10px; border-radius: 8px; background: white; border: 1px solid var(--ll-line);
      }
      .ll-sv-excel-header {
        display: flex; align-items: center; gap: 6px; padding-bottom: 6px;
        border-bottom: 1px solid var(--ll-line); margin-bottom: 8px;
      }
      .ll-xicon {
        width: 16px; height: 16px; border-radius: 3px;
        background: #1F6B3D; color: white;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px; font-weight: 700;
        display: flex; align-items: center; justify-content: center;
      }
      .ll-fname { font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px; color: var(--ll-ink-2); }
      .ll-sv-grid {
        display: grid; grid-template-columns: 24px repeat(4, 1fr); gap: 0;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px;
      }
      .ll-sv-grid .ll-cell {
        padding: 3px 4px; border-right: 1px solid var(--ll-line);
        border-bottom: 1px solid var(--ll-line); color: var(--ll-ink-3);
      }
      .ll-sv-grid .ll-cell.head { background: var(--ll-stone); font-weight: 600; color: var(--ll-ink-2); text-align: center; }
      .ll-sv-grid .ll-cell.rh { background: var(--ll-stone); text-align: center; }
      .ll-sv-grid .ll-cell.num { text-align: right; color: var(--ll-ink); }
      .ll-sv-grid .ll-cell.f { color: var(--ll-gold-2); font-weight: 600; }

      /* Excel section */
      .ll-excel-section { background: linear-gradient(180deg, transparent 0%, rgba(200,169,96,0.06) 50%, transparent 100%); }
      .ll-excel-inner { display: grid; grid-template-columns: 1fr 1.1fr; gap: 72px; align-items: center; }
      .ll-excel-h2 { font-size: clamp(36px, 4vw, 48px); }
      .ll-excel-h2 em { font-style: italic; color: var(--ll-gold-2); }
      .ll-excel-callout {
        padding: 18px 20px; border-radius: 12px;
        background: rgba(200,169,96,0.08); border: 1px solid rgba(200,169,96,0.25);
        font-size: 14px; color: var(--ll-ink-2);
        position: relative; padding-left: 48px;
      }
      .ll-excel-callout::before {
        content: ''; position: absolute; left: 18px; top: 50%; transform: translateY(-50%);
        width: 18px; height: 18px; border-radius: 50%;
        background: var(--ll-gold); box-shadow: 0 0 0 4px rgba(200,169,96,0.15);
      }
      .ll-excel-callout code {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 12px;
        background: var(--ll-white); padding: 2px 6px; border-radius: 4px; color: var(--ll-gold-2);
      }
      .ll-excel-hl {
        padding: 8px 14px; border-radius: 100px;
        background: var(--ll-white); border: 1px solid var(--ll-line);
        font-size: 13px; color: var(--ll-ink-2);
        display: flex; align-items: center; gap: 6px;
      }
      .ll-excel-hl .ll-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--ll-gold); }

      /* Excel mockup */
      .ll-excel-mockup { position: relative; perspective: 1600px; height: 520px; }
      .ll-excel-window {
        position: absolute; top: 20px; left: 0; right: 0; bottom: 20px;
        background: white; border-radius: 14px;
        box-shadow: var(--ll-shadow-xl);
        border: 1px solid var(--ll-line);
        overflow: hidden;
      }
      .ll-xl-titlebar {
        height: 32px; background: linear-gradient(180deg, #F7F5F0, #EEE9DE);
        display: flex; align-items: center; padding: 0 14px;
        border-bottom: 1px solid var(--ll-line); gap: 10px;
      }
      .ll-xl-dots { display: flex; gap: 6px; }
      .ll-xl-dots span { width: 10px; height: 10px; border-radius: 50%; }
      .ll-xl-dots .ll-r { background: #E87C5B; }
      .ll-xl-dots .ll-y { background: #E8C45B; }
      .ll-xl-dots .ll-g { background: #8BA680; }
      .ll-xl-title {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 11px;
        color: var(--ll-ink-3); flex: 1; text-align: center;
      }
      .ll-xl-ribbon {
        height: 26px; background: #F7F5F0; display: flex; gap: 0;
        border-bottom: 1px solid var(--ll-line);
      }
      .ll-xl-ribbon .ll-xl-tab { padding: 0 14px; font-size: 11px; display: flex; align-items: center; color: var(--ll-ink-3); }
      .ll-xl-ribbon .ll-xl-tab.active { color: var(--ll-ink); border-bottom: 2px solid #1F6B3D; font-weight: 500; background: white; }
      .ll-xl-formula-bar {
        height: 26px; display: flex; align-items: center; padding: 0 14px;
        border-bottom: 1px solid var(--ll-line); background: white;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 11px;
      }
      .ll-xl-formula-bar .ll-fname { color: var(--ll-ink-4); margin-right: 12px; }
      .ll-xl-formula-bar .ll-fcontent { color: var(--ll-gold-2); }
      .ll-xl-grid {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
        display: grid; grid-template-columns: 30px repeat(7, 1fr); background: white;
      }
      .ll-xl-cell {
        padding: 6px 8px; border-right: 1px solid #EFEBE0; border-bottom: 1px solid #EFEBE0;
        color: var(--ll-ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
      }
      .ll-xl-cell.head { background: #F7F5F0; font-weight: 600; color: var(--ll-ink-2); text-align: center; }
      .ll-xl-cell.rh { background: #F7F5F0; text-align: center; color: var(--ll-ink-4); }
      .ll-xl-cell.num { text-align: right; color: var(--ll-ink); }
      .ll-xl-cell.formula { background: rgba(200,169,96,0.1); color: var(--ll-gold-2); font-weight: 600; }
      .ll-xl-cell.selected { outline: 2px solid #1F6B3D; outline-offset: -2px; z-index: 2; background: rgba(31,107,61,0.05); }
      .ll-xl-tabs {
        position: absolute; bottom: 0; left: 0; right: 0; height: 26px;
        background: #F7F5F0; border-top: 1px solid var(--ll-line);
        display: flex; padding: 0 10px; gap: 2px; align-items: center;
      }
      .ll-xl-sheet {
        padding: 4px 10px; font-size: 10px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; color: var(--ll-ink-3);
        border-radius: 3px 3px 0 0;
      }
      .ll-xl-sheet.active { background: white; color: var(--ll-ink); border: 1px solid var(--ll-line); border-bottom: none; }

      .ll-excel-badge {
        position: absolute; top: 0; right: -10px; z-index: 3;
        padding: 10px 14px; border-radius: 10px;
        background: var(--ll-ink); color: var(--ll-white);
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
        letter-spacing: 0.1em; text-transform: uppercase;
        box-shadow: var(--ll-shadow-md);
      }
      .ll-excel-badge .gold { color: var(--ll-gold); }

      /* Deal types grid */
      .ll-deals-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
      .ll-deal {
        padding: 28px; border-radius: 16px;
        background: var(--ll-white); border: 1px solid var(--ll-line);
        box-shadow: var(--ll-shadow-sm);
        transition: box-shadow 0.3s, border-color 0.3s;
        position: relative; overflow: hidden;
      }
      .ll-deal::before {
        content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
        background: linear-gradient(90deg, transparent, var(--ll-gold), transparent);
        opacity: 0; transition: opacity 0.3s;
      }
      .ll-deal:hover {
        box-shadow: var(--ll-shadow-lg);
        border-color: rgba(200,169,96,0.3);
      }
      .ll-deal:hover::before { opacity: 1; }
      .ll-deal-icon {
        width: 48px; height: 48px; border-radius: 12px;
        background: linear-gradient(180deg, var(--ll-stone) 0%, var(--ll-stone-2) 100%);
        border: 1px solid var(--ll-line);
        display: flex; align-items: center; justify-content: center;
        margin-bottom: 20px; transition: all 0.3s;
      }
      .ll-deal:hover .ll-deal-icon {
        background: linear-gradient(180deg, #FAF3E0 0%, #F4E9CF 100%);
        border-color: rgba(200,169,96,0.35);
        transform: scale(1.05);
      }
      .ll-deal h3 { font-size: 22px; margin-bottom: 8px; }
      .ll-deal p { font-size: 14px; color: var(--ll-ink-3); line-height: 1.5; }
      .ll-deal .ll-live {
        position: absolute; top: 24px; right: 24px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
        color: #6B8A5C; letter-spacing: 0.1em; text-transform: uppercase;
        display: flex; align-items: center; gap: 6px;
      }
      .ll-deal .ll-live::before {
        content: ''; width: 6px; height: 6px; border-radius: 50%; background: #8BA680;
        box-shadow: 0 0 0 3px rgba(139,166,128,0.2);
        animation: ll-pulse 2s infinite;
      }

      /* Engine (dark) */
      .ll-engine { background: var(--ll-ink); color: var(--ll-stone); }
      .ll-engine::before {
        content: ''; position: absolute; inset: 0;
        background-image:
          radial-gradient(ellipse at 20% 10%, rgba(200,169,96,0.15) 0%, transparent 50%),
          radial-gradient(ellipse at 80% 90%, rgba(200,169,96,0.1) 0%, transparent 50%);
        pointer-events: none;
      }
      .ll-engine::after {
        content: ''; position: absolute; inset: 0;
        background-image:
          linear-gradient(rgba(200,169,96,0.04) 1px, transparent 1px),
          linear-gradient(90deg, rgba(200,169,96,0.04) 1px, transparent 1px);
        background-size: 48px 48px;
        mask-image: radial-gradient(ellipse at 50% 50%, black 0%, transparent 70%);
        -webkit-mask-image: radial-gradient(ellipse at 50% 50%, black 0%, transparent 70%);
        pointer-events: none;
      }
      .ll-engine .ll-eyebrow { background: rgba(200,169,96,0.14); color: var(--ll-gold); border-color: rgba(200,169,96,0.3); }
      .ll-engine-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 64px; }
      .ll-engine-card {
        padding: 28px; border-radius: 16px;
        background: rgba(255,255,255,0.04);
        backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
        border: 1px solid rgba(255,255,255,0.08);
        position: relative; overflow: hidden;
        transition: background 0.3s, border-color 0.3s;
      }
      .ll-engine-card:hover {
        background: rgba(255,255,255,0.06);
        border-color: rgba(200,169,96,0.3);
      }
      .ll-eicon {
        width: 40px; height: 40px; border-radius: 10px;
        background: linear-gradient(180deg, rgba(200,169,96,0.25), rgba(200,169,96,0.08));
        border: 1px solid rgba(200,169,96,0.3);
        display: flex; align-items: center; justify-content: center;
        margin-bottom: 18px;
      }
      .ll-engine-card h3 { font-size: 20px; color: var(--ll-stone); margin-bottom: 8px; }
      .ll-engine-card p { font-size: 13px; color: rgba(244,242,237,0.6); line-height: 1.55; }
      .ll-engine-tag {
        display: inline-block; margin-top: 16px;
        padding: 4px 10px; border-radius: 100px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
        color: var(--ll-gold); letter-spacing: 0.08em;
        background: rgba(200,169,96,0.1); border: 1px solid rgba(200,169,96,0.2);
      }
      .ll-stats-bar {
        display: grid; grid-template-columns: repeat(3, 1fr);
        padding: 36px; border-radius: 16px;
        background: linear-gradient(180deg, rgba(200,169,96,0.1) 0%, rgba(200,169,96,0.02) 100%);
        border: 1px solid rgba(200,169,96,0.25);
        gap: 24px;
      }
      .ll-stat { text-align: center; position: relative; }
      .ll-stat:not(:last-child)::after {
        content: ''; position: absolute; right: -12px; top: 10%; bottom: 10%; width: 1px;
        background: rgba(200,169,96,0.18);
      }
      .ll-val { font-family: var(--font-display), 'DM Serif Display', serif; font-size: clamp(36px, 4vw, 56px); color: var(--ll-gold); line-height: 1; }
      .ll-lbl {
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 11px;
        letter-spacing: 0.14em; color: rgba(244,242,237,0.6); text-transform: uppercase; margin-top: 10px;
      }

      /* Platform features */
      .ll-features-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
      .ll-feature {
        padding: 28px; border-radius: 16px;
        background: var(--ll-white); border: 1px solid var(--ll-line);
        box-shadow: var(--ll-shadow-sm);
        transition: box-shadow 0.3s;
        position: relative; overflow: hidden;
      }
      .ll-feature:hover { box-shadow: var(--ll-shadow-md); }
      .ll-feature-vis {
        height: 120px; border-radius: 10px;
        background: linear-gradient(180deg, var(--ll-stone) 0%, var(--ll-stone-2) 100%);
        border: 1px solid var(--ll-line);
        margin-bottom: 20px; position: relative; overflow: hidden;
        display: flex; align-items: center; justify-content: center; padding: 16px;
      }
      .ll-feature h3 { font-size: 20px; margin-bottom: 8px; }
      .ll-feature p { font-size: 14px; color: var(--ll-ink-3); line-height: 1.5; }

      .ll-viz-histogram { display: flex; align-items: flex-end; gap: 3px; width: 100%; height: 100%; }
      .ll-viz-histogram .ll-h {
        flex: 1; background: linear-gradient(180deg, var(--ll-gold) 0%, var(--ll-gold-2) 100%);
        border-radius: 2px 2px 0 0; min-height: 4px;
      }
      .ll-viz-scenarios { display: flex; flex-direction: column; gap: 6px; width: 100%; }
      .ll-viz-scenario {
        display: flex; justify-content: space-between;
        padding: 5px 10px; background: white; border: 1px solid var(--ll-line); border-radius: 6px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
      }
      .ll-viz-scenario.active { border-color: var(--ll-gold); background: rgba(200,169,96,0.08); }
      .ll-viz-scenario .n { color: var(--ll-ink-2); }
      .ll-viz-scenario .v { color: var(--ll-gold-2); font-weight: 600; }

      .ll-viz-pdf { display: flex; align-items: center; gap: 10px; width: 100%; }
      .ll-pdf-icon {
        width: 40px; height: 50px; border-radius: 4px;
        background: linear-gradient(135deg, #E87C5B, #C8613C);
        position: relative; flex-shrink: 0;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 8px; color: white;
        font-weight: 700; display: flex; align-items: flex-end; justify-content: center; padding-bottom: 4px;
      }
      .ll-arrow { color: var(--ll-gold-2); font-size: 18px; }
      .ll-extracted {
        flex: 1; background: white; border: 1px solid var(--ll-line); border-radius: 6px; padding: 6px 8px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px;
      }
      .ll-extracted .ll-row { display: flex; justify-content: space-between; margin-bottom: 2px; }
      .ll-extracted .k { color: var(--ll-ink-4); }
      .ll-extracted .v { color: var(--ll-gold-2); font-weight: 600; }

      .ll-viz-checks { display: flex; flex-direction: column; gap: 6px; width: 100%; }
      .ll-viz-check {
        display: flex; align-items: center; gap: 8px;
        padding: 5px 10px; background: white; border: 1px solid var(--ll-line); border-radius: 6px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
      }
      .ll-viz-check .ll-chk {
        width: 14px; height: 14px; border-radius: 50%;
        background: #8BA680; color: white;
        display: flex; align-items: center; justify-content: center; font-size: 9px;
      }
      .ll-viz-check .ll-label { color: var(--ll-ink-2); flex: 1; }

      .ll-viz-rates { width: 100%; display: flex; flex-direction: column; gap: 8px; }
      .ll-viz-rate {
        display: flex; justify-content: space-between; align-items: center;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
      }
      .ll-viz-rate .n { color: var(--ll-ink-3); }
      .ll-viz-rate .v { color: var(--ll-ink); font-weight: 600; }
      .ll-delta { color: #6B8A5C; font-size: 9px; margin-left: 6px; }
      .ll-delta.down { color: #B04040; }

      .ll-viz-toggles { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; width: 100%; }
      .ll-viz-toggle {
        display: flex; justify-content: space-between; align-items: center;
        padding: 5px 8px; background: white; border: 1px solid var(--ll-line); border-radius: 6px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 9px; color: var(--ll-ink-3);
      }
      .ll-viz-toggle .ll-sw {
        width: 20px; height: 12px; background: var(--ll-stone-3);
        border-radius: 100px; position: relative;
      }
      .ll-viz-toggle .ll-sw::after {
        content: ''; position: absolute; top: 1px; left: 1px;
        width: 10px; height: 10px; background: white; border-radius: 50%;
        transition: transform .2s;
      }
      .ll-viz-toggle.on .ll-sw { background: var(--ll-gold); }
      .ll-viz-toggle.on .ll-sw::after { transform: translateX(8px); }

      /* Roadmap */
      .ll-roadmap-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
      .ll-roadmap-card {
        padding: 28px; border-radius: 16px;
        background: rgba(255,255,255,0.5);
        backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
        border: 1px dashed rgba(28,27,23,0.14);
        transition: border-color 0.3s, border-style 0.3s;
      }
      .ll-roadmap-card:hover { border-style: solid; border-color: rgba(200,169,96,0.3); }
      .ll-roadmap-badge {
        display: inline-block; padding: 4px 10px; border-radius: 100px;
        font-family: var(--font-mono), 'JetBrains Mono', monospace; font-size: 10px;
        letter-spacing: 0.1em; text-transform: uppercase;
        background: rgba(28,27,23,0.05); color: var(--ll-ink-3);
        margin-bottom: 16px;
      }
      .ll-roadmap-card h3 { font-size: 22px; margin-bottom: 8px; }
      .ll-roadmap-card p { font-size: 14px; color: var(--ll-ink-3); line-height: 1.55; }

      /* Final CTA */
      .ll-final-cta::before {
        content: ''; position: absolute; inset: 0;
        background: radial-gradient(ellipse at center, rgba(200,169,96,0.15) 0%, transparent 60%);
        pointer-events: none;
      }
      .ll-final-h2 { font-size: clamp(48px, 6vw, 84px); }
      .ll-final-h2 em { font-style: italic; color: var(--ll-gold-2); }
      .ll-sigil {
        width: 80px; height: 80px; margin: 0 auto 32px;
        border-radius: 20px;
        background: linear-gradient(135deg, var(--ll-gold) 0%, var(--ll-gold-2) 100%);
        box-shadow: 0 20px 40px rgba(200,169,96,0.35), inset 0 1px 0 rgba(255,255,255,0.4);
        position: relative;
        animation: ll-sigilRotate 12s linear infinite;
      }
      .ll-sigil::before {
        content: ''; position: absolute; inset: 18px;
        border: 2px solid rgba(255,255,255,0.9); border-radius: 6px;
        border-right: none; border-bottom: none;
      }
      .ll-sigil::after {
        content: ''; position: absolute; inset: -8px;
        border: 1px solid rgba(200,169,96,0.3); border-radius: 24px;
      }
      @keyframes ll-sigilRotate {
        0% { transform: rotate(0); }
        100% { transform: rotate(360deg); }
      }

      /* Responsive */
      @media (max-width: 1080px) {
        .ll-b-irr { right: -8px; }
        .ll-b-verified { right: -10px; }
        .ll-b-dscr { left: -20px; }
      }
      @media (max-width: 960px) {
        .ll-hero-inner { grid-template-columns: 1fr; gap: 40px; }
        .ll-hero-stage { height: 480px; }
        .ll-app-browser { transform: rotateY(-6deg) rotateX(2deg); }
        .ll-excel-inner { grid-template-columns: 1fr; }
        .ll-excel-mockup { height: 440px; }
        .ll-deals-grid { grid-template-columns: repeat(2, 1fr); }
        .ll-engine-grid { grid-template-columns: repeat(2, 1fr); }
        .ll-stats-bar { grid-template-columns: 1fr; }
        .ll-stat:not(:last-child)::after { display: none; }
        .ll-features-grid { grid-template-columns: repeat(2, 1fr); }
      }
      @media (max-width: 860px) {
        .ll-steps { grid-template-columns: 1fr; }
        .ll-steps::before { display: none; }
        .ll-roadmap-grid { grid-template-columns: 1fr; }
      }
      @media (max-width: 600px) {
        .ll-deals-grid { grid-template-columns: 1fr; }
        .ll-features-grid { grid-template-columns: 1fr; }
      }
    `

function LandingStyles() {
  return <style dangerouslySetInnerHTML={{ __html: LANDING_CSS }} />
}

// ─── Page ─────────────────────────────────────────────────────
export default function LandingPage() {
  useEffect(() => {
    document.body.classList.add('ll-landing-body')
    return () => document.body.classList.remove('ll-landing-body')
  }, [])
  return (
    <>
      <LandingStyles />
      <Nav />
      <Hero />
      <Problem />
      <HowItWorks />
      <ExcelSection />
      <DealTypes />
      <Engine />
      <PlatformFeatures />
      <Roadmap />
      <FinalCTA />
      <Footer />
    </>
  )
}
