'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import { motion, useInView, useScroll, useTransform, useReducedMotion } from 'framer-motion'
import Link from 'next/link'
import { HardHat, Building2, RefreshCw, BarChart3, Home, ArrowRight } from 'lucide-react'
import { GlassCard } from '@/components/ui/GlassCard'
import { MetricCard } from '@/components/ui/MetricCard'
import { GoldButton } from '@/components/ui/GoldButton'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { OwlLogo } from '@/components/ui/OwlLogo'
import {
  fadeInUp,
  staggerContainer,
  GOLD,
} from '@/lib/motion'

// ─── Inline useCountUp for stats bar ──────────────────────────
function useCountUp(
  end: number,
  duration: number,
  decimals: number,
  shouldStart: boolean,
) {
  const [value, setValue] = useState(0)
  const frameRef = useRef<number>(0)

  const easeOutExpo = useCallback(
    (t: number) => (t === 1 ? 1 : 1 - Math.pow(2, -10 * t)),
    [],
  )

  useEffect(() => {
    if (!shouldStart) return
    const start = performance.now()
    function update(now: number) {
      const progress = Math.min((now - start) / duration, 1)
      const current = end * easeOutExpo(progress)
      setValue(Number(current.toFixed(decimals)))
      if (progress < 1) {
        frameRef.current = requestAnimationFrame(update)
      }
    }
    frameRef.current = requestAnimationFrame(update)
    return () => cancelAnimationFrame(frameRef.current)
  }, [end, duration, decimals, shouldStart, easeOutExpo])

  return value
}

// ─── Data ──────────────────────────────────────────────────────
const DEAL_TYPES = [
  { icon: HardHat, title: 'Ground-Up Development', desc: 'Full construction lifecycle with S-curve draws, IO periods, and perm takeout.' },
  { icon: Building2, title: 'Value-Add Acquisition', desc: 'Renovate-and-stabilize multifamily with bridge-to-perm debt modeling.' },
  { icon: RefreshCw, title: 'Refinance', desc: 'Existing asset refi analysis with rate comparison and cash-out scenarios.' },
  { icon: BarChart3, title: 'Stabilized Acquisition', desc: 'In-place NOI underwriting with cap rate sensitivity and leverage optimization.', comingSoon: true },
  { icon: Home, title: 'Build-to-Rent (BTR)', desc: 'Horizontal construction with phased delivery and single-family lease-up.', comingSoon: true },
]

const STEPS = [
  { num: '01', title: 'Input Your Deal', desc: 'Enter budget, debt terms, rent roll, and timeline — 150+ fields mapped to institutional proformas.' },
  { num: '02', title: 'Engine Runs', desc: '120-month DCF with construction draws, vacancy ramp, perm takeout, and GP/LP waterfall — computed in seconds.' },
  { num: '03', title: 'Get Your Returns', desc: 'Project IRR, equity multiples, viability flags, and a 10-year cash flow statement — ready to share with LPs.' },
]

const ENGINE_CARDS = [
  { symbol: '∫', title: 'S-Curve Construction', desc: 'Monthly draw scheduling with beta-distribution modeling for realistic cost phasing.' },
  { symbol: 'Σ', title: 'Constraint-Based Sizing', desc: 'LTV, LTC, DSCR, and debt yield — simultaneous constraint satisfaction for optimal leverage.' },
  { symbol: 'λ', title: 'GP/LP Waterfall', desc: 'N-tier promote structure with return-of-capital, preferred return hurdles, and catch-up provisions.' },
  { symbol: '∂', title: 'XIRR + Equity Multiple', desc: 'Date-weighted internal rate of return with monthly precision and multi-tranche equity tracking.' },
]

const VISION_CARDS = [
  { badge: 'PLATFORM', title: 'Investor Portal', desc: 'LP dashboards, document rooms, and real-time portfolio tracking for institutional capital.' },
  { badge: 'FINANCING', title: 'Lender Matching', desc: 'Automated term sheet comparison with rate-lock tracking and closing checklist generation.' },
  { badge: 'API', title: 'Developer API', desc: 'Programmatic access to the underwriting engine for custom integrations and bulk analysis.' },
]

// ─── Sparkle positions (CSS-only gold particles) ───────────────
const SPARKLES = [
  { top: '12%', left: '8%', size: 3, delay: 0 },
  { top: '18%', right: '12%', size: 2, delay: 1.2 },
  { top: '35%', left: '15%', size: 2.5, delay: 0.6 },
  { top: '45%', right: '8%', size: 2, delay: 1.8 },
  { top: '60%', left: '5%', size: 3, delay: 0.3 },
  { top: '72%', right: '15%', size: 2, delay: 1.5 },
  { top: '85%', left: '12%', size: 2.5, delay: 0.9 },
  { top: '22%', left: '45%', size: 1.5, delay: 2.1 },
  { top: '55%', right: '25%', size: 2, delay: 1.0 },
  { top: '90%', left: '35%', size: 1.5, delay: 0.4 },
]

// ─── Component ─────────────────────────────────────────────────
export default function LandingPage() {
  const prefersReducedMotion = useReducedMotion()
  const [scrolled, setScrolled] = useState(false)

  // Nav scroll glass effect
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 50)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  // Hero parallax
  const heroRef = useRef<HTMLDivElement>(null)
  const { scrollYProgress } = useScroll({
    target: heroRef,
    offset: ['start start', 'end start'],
  })
  const mockupY = useTransform(scrollYProgress, [0, 1], [0, 80])
  const heroOpacity = useTransform(scrollYProgress, [0, 0.8], [1, 0])

  // Section viewport refs
  const problemRef = useRef<HTMLDivElement>(null)
  const problemInView = useInView(problemRef, { once: true, margin: '-100px' })

  const dealTypesRef = useRef<HTMLDivElement>(null)
  const dealTypesInView = useInView(dealTypesRef, { once: true, margin: '-100px' })

  const stepsRef = useRef<HTMLDivElement>(null)
  const stepsInView = useInView(stepsRef, { once: true, margin: '-100px' })

  const engineRef = useRef<HTMLDivElement>(null)
  const engineInView = useInView(engineRef, { once: true, margin: '-100px' })

  const statsRef = useRef<HTMLDivElement>(null)
  const statsInView = useInView(statsRef, { once: true, margin: '-50px' })

  const visionRef = useRef<HTMLDivElement>(null)
  const visionInView = useInView(visionRef, { once: true, margin: '-100px' })

  const ctaRef = useRef<HTMLDivElement>(null)
  const ctaInView = useInView(ctaRef, { once: true, margin: '-100px' })

  // Stats bar countup
  const bps = useCountUp(25, 1200, 0, statsInView)
  const points = useCountUp(120, 1200, 0, statsInView)
  const assertions = useCountUp(50, 1200, 0, statsInView)

  return (
    <div className="min-h-screen overflow-x-hidden" style={{ background: 'var(--bg-base)' }}>

      {/* ─── Skip to content (accessibility) ───────────────── */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-[60] focus:px-4 focus:py-2 focus:rounded-lg focus:text-sm focus:font-body"
        style={{ background: '#c8a960', color: '#0a0a0c' }}
      >
        Skip to content
      </a>

      {/* ─── Floating gold sparkles (CSS-only) ──────────────── */}
      <div className="fixed inset-0 pointer-events-none z-10" aria-hidden="true">
        {SPARKLES.map((s, i) => (
          <motion.div
            key={i}
            className="absolute rounded-full"
            style={{
              top: s.top,
              left: s.left,
              right: s.right,
              width: s.size,
              height: s.size,
              background: `radial-gradient(circle, ${GOLD}0.6), ${GOLD}0))`,
              boxShadow: `0 0 ${s.size * 4}px ${GOLD}0.3)`,
            }}
            animate={prefersReducedMotion ? { opacity: 0.5, scale: 1 } : {
              opacity: [0.2, 0.8, 0.2],
              scale: [0.8, 1.2, 0.8],
            }}
            transition={prefersReducedMotion ? { duration: 0 } : {
              duration: 3 + s.delay,
              repeat: Infinity,
              ease: 'easeInOut',
              delay: s.delay,
            }}
          />
        ))}
      </div>

      {/* ─── Film grain noise texture ────────────────────────── */}
      <div
        className="fixed inset-0 pointer-events-none z-[9999]"
        aria-hidden="true"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
          opacity: 0.03,
          mixBlendMode: 'overlay',
        }}
      />

      {/* ─── 1. Fixed Nav ──────────────────────────────────── */}
      <nav
        className="fixed top-0 left-0 right-0 z-50 transition-all duration-500"
        style={{
          background: scrolled ? 'rgba(9,9,11,0.85)' : 'transparent',
          backdropFilter: scrolled ? 'blur(24px) saturate(1.2)' : 'none',
          WebkitBackdropFilter: scrolled ? 'blur(24px) saturate(1.2)' : 'none',
          borderBottom: scrolled ? '1px solid rgba(255,255,255,0.06)' : '1px solid transparent',
        }}
      >
        <div className="max-w-7xl mx-auto flex items-center justify-between px-6 py-4">
          <Link href="/" className="flex items-center gap-2.5 group">
            <OwlLogo size={28} color="#c8a960" className="transition-transform duration-300 group-hover:scale-110" />
            <span className="font-display text-xl transition-opacity duration-300" style={{ color: '#c8a960' }}>
              DealLens
            </span>
          </Link>
          <div className="flex items-center gap-3">
            <Link href="/login">
              <GoldButton variant="ghost" size="sm">Log In</GoldButton>
            </Link>
            <Link href="/login" className="hidden sm:block">
              <GoldButton size="sm">Get Started</GoldButton>
            </Link>
          </div>
        </div>
      </nav>

      {/* ─── 2. Hero ─────────────────────────────────────────── */}
      <section
        id="main-content"
        ref={heroRef}
        className="relative min-h-screen flex items-center px-6 pt-28 pb-20 overflow-hidden"
      >
        {/* Ambient gold light — top left */}
        <div
          className="absolute -top-[20%] -left-[10%] w-[80vw] h-[80vh] pointer-events-none"
          style={{
            background: `radial-gradient(ellipse 60% 50% at 30% 30%, ${GOLD}0.08) 0%, ${GOLD}0.03) 30%, transparent 70%)`,
          }}
        />
        {/* Secondary glow — bottom right */}
        <div
          className="absolute bottom-[5%] right-[-5%] w-[50vw] h-[50vh] pointer-events-none"
          style={{
            background: `radial-gradient(ellipse 50% 50% at 70% 70%, ${GOLD}0.04) 0%, transparent 60%)`,
            filter: 'blur(60px)',
          }}
        />

        {/* Subtle grid pattern */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            backgroundImage: `
              linear-gradient(rgba(255,255,255,0.015) 1px, transparent 1px),
              linear-gradient(90deg, rgba(255,255,255,0.015) 1px, transparent 1px)
            `,
            backgroundSize: '80px 80px',
            maskImage: 'radial-gradient(ellipse 70% 60% at 50% 50%, black 20%, transparent 80%)',
            WebkitMaskImage: 'radial-gradient(ellipse 70% 60% at 50% 50%, black 20%, transparent 80%)',
          }}
        />

        {/* Hero content */}
        <motion.div
          className="relative z-10 w-full max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-16 lg:gap-12 items-center"
          style={{ opacity: heroOpacity }}
        >
          {/* ─── Left: Headline + CTA ──────────────────── */}
          <motion.div
            className="flex flex-col items-start"
            variants={staggerContainer(0.15)}
            initial="hidden"
            animate="visible"
          >
            {/* Badge */}
            <motion.div variants={fadeInUp('expressive')} className="mb-8">
              <div
                className="inline-flex items-center gap-2 rounded-full px-4 py-1.5 cursor-default"
                style={{
                  background: `linear-gradient(135deg, ${GOLD}0.08), ${GOLD}0.03))`,
                  border: `1px solid ${GOLD}0.2)`,
                  backdropFilter: 'blur(8px)',
                }}
              >
                <div className="w-1.5 h-1.5 rounded-full" style={{ background: '#c8a960', boxShadow: `0 0 6px ${GOLD}0.6)` }} />
                <span className="font-mono text-[11px] uppercase tracking-[0.15em]" style={{ color: '#c8a960' }}>
                  Real Estate Underwriting Engine
                </span>
              </div>
            </motion.div>

            {/* Gradient headline */}
            <motion.h1
              variants={fadeInUp('expressive')}
              className="font-display font-normal leading-[1.05] mb-6"
              style={{
                fontSize: 'clamp(2.8rem, 5.5vw, 5rem)',
                background: `linear-gradient(135deg, #ffffff 0%, ${GOLD}1) 40%, #ffffff 70%, ${GOLD}0.8) 100%)`,
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                backgroundClip: 'text',
                backgroundSize: '200% 200%',
              }}
            >
              Underwrite{' '}
              <br className="hidden sm:block" />
              With Certainty
            </motion.h1>

            {/* Subtitle */}
            <motion.p
              variants={fadeInUp('expressive')}
              className="text-lg sm:text-xl max-w-lg mb-10 font-body leading-relaxed"
              style={{ color: 'var(--text-secondary)' }}
            >
              120-month DCF engine calibrated against real proformas.
              Institutional precision — without the institution.
            </motion.p>

            {/* CTA group */}
            <motion.div variants={fadeInUp('expressive')} className="flex flex-wrap items-center gap-4">
              <Link href="/login">
                <GoldButton size="lg">
                  <span className="flex items-center gap-2">
                    Analyze Your First Deal
                    <ArrowRight size={18} />
                  </span>
                </GoldButton>
              </Link>
              <Link href="#how-it-works">
                <GoldButton variant="ghost" size="lg">
                  See How It Works
                </GoldButton>
              </Link>
            </motion.div>

            {/* Social proof line */}
            <motion.div
              variants={fadeInUp('expressive')}
              className="mt-10 flex items-center gap-3"
            >
              <div className="flex -space-x-2">
                {[0.9, 0.7, 0.5].map((opacity, i) => (
                  <div
                    key={i}
                    className="w-8 h-8 rounded-full border-2"
                    style={{
                      borderColor: 'var(--bg-base)',
                      background: `linear-gradient(135deg, ${GOLD}${opacity}), ${GOLD}${opacity * 0.3}))`,
                    }}
                  />
                ))}
              </div>
              <span className="text-sm font-body" style={{ color: 'var(--text-muted)' }}>
                Trusted by institutional developers
              </span>
            </motion.div>
          </motion.div>

          {/* ─── Right: 3 Stacked Glass Cards ────────────── */}
          <motion.div
            className="relative hidden lg:flex flex-col gap-4 w-full max-w-[420px]"
            style={{ y: mockupY }}
          >
            {/* Card 1 — 10-Year Cash Flow */}
            <motion.div
              className="rounded-2xl border overflow-hidden"
              style={{
                background: 'rgba(255,255,255,0.03)',
                backdropFilter: 'blur(20px)',
                WebkitBackdropFilter: 'blur(20px)',
                borderColor: 'rgba(255,255,255,0.08)',
                boxShadow: `0 15px 40px rgba(0,0,0,0.4), 0 0 30px ${GOLD}0.04)`,
              }}
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.9, delay: 0.5, ease: [0.22, 1, 0.36, 1] }}
            >
              <div className="absolute top-0 left-[10%] right-[10%] h-px" style={{ background: `linear-gradient(90deg, transparent, ${GOLD}0.2), transparent)` }} />
              <div className="px-5 pt-5 pb-3 flex items-center justify-between">
                <span className="font-mono text-[10px] uppercase tracking-[0.15em]" style={{ color: `${GOLD}0.5)` }}>
                  10-Year Cash Flow
                </span>
                <span className="font-mono text-[10px]" style={{ color: `${GOLD}0.3)` }}>
                  Projected
                </span>
              </div>
              <div className="px-5 pb-5">
                <div className="flex items-end gap-1.5 h-16">
                  {[35, 48, 42, 58, 65, 55, 72, 68, 78, 85].map((h, i) => (
                    <motion.div
                      key={i}
                      className="flex-1 rounded-t"
                      style={{
                        height: `${h}%`,
                        background: `linear-gradient(180deg, ${GOLD}0.5) 0%, ${GOLD}0.08) 100%)`,
                        boxShadow: i === 9 ? `0 0 8px ${GOLD}0.2)` : 'none',
                      }}
                      initial={{ scaleY: 0 }}
                      animate={{ scaleY: 1 }}
                      transition={{ duration: 0.5, delay: 0.8 + i * 0.04, ease: [0.22, 1, 0.36, 1] }}
                    />
                  ))}
                </div>
                <div className="flex gap-1.5 mt-1.5">
                  {['Y1', 'Y2', 'Y3', 'Y4', 'Y5', 'Y6', 'Y7', 'Y8', 'Y9', 'Y10'].map((yr) => (
                    <span key={yr} className="flex-1 text-center font-mono text-[7px]" style={{ color: 'rgba(255,255,255,0.15)' }}>{yr}</span>
                  ))}
                </div>
              </div>
            </motion.div>

            {/* Card 2 — Investment Returns */}
            <motion.div
              className="rounded-2xl border overflow-hidden"
              style={{
                background: 'rgba(255,255,255,0.035)',
                backdropFilter: 'blur(20px)',
                WebkitBackdropFilter: 'blur(20px)',
                borderColor: 'rgba(255,255,255,0.1)',
                boxShadow: `0 20px 50px rgba(0,0,0,0.45), 0 0 40px ${GOLD}0.05)`,
              }}
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.9, delay: 0.8, ease: [0.22, 1, 0.36, 1] }}
            >
              <div className="absolute top-0 left-[10%] right-[10%] h-px" style={{ background: `linear-gradient(90deg, transparent, ${GOLD}0.3), transparent)` }} />
              <div className="px-5 pt-5 pb-3 flex items-center justify-between">
                <span className="font-mono text-[10px] uppercase tracking-[0.15em]" style={{ color: `${GOLD}0.5)` }}>
                  Investment Returns
                </span>
                <span
                  className="font-mono text-[10px] uppercase tracking-wider px-2.5 py-1 rounded-full"
                  style={{
                    color: '#3fb950',
                    background: 'rgba(63,185,80,0.08)',
                    border: '1px solid rgba(63,185,80,0.15)',
                  }}
                >
                  Viable
                </span>
              </div>
              <div className="px-5 pb-5 space-y-3">
                {[
                  { label: 'Project IRR', value: '18.7%', bar: 62 },
                  { label: 'GP IRR', value: '24.3%', bar: 78 },
                  { label: 'LP IRR', value: '11.2%', bar: 44 },
                  { label: 'Equity Multiple', value: '2.40x', bar: 60 },
                ].map((item, i) => (
                  <div key={item.label}>
                    <div className="flex justify-between mb-1.5">
                      <span className="text-xs font-body" style={{ color: 'var(--text-secondary)' }}>{item.label}</span>
                      <span className="text-xs font-mono font-medium" style={{ color: '#c8a960' }}>{item.value}</span>
                    </div>
                    <div className="h-1.5 rounded-full overflow-hidden" style={{ background: 'rgba(255,255,255,0.05)' }}>
                      <motion.div
                        className="h-full rounded-full"
                        style={{
                          background: `linear-gradient(90deg, ${GOLD}0.7), ${GOLD}0.3))`,
                          boxShadow: `0 0 8px ${GOLD}0.2)`,
                        }}
                        initial={{ width: 0 }}
                        animate={{ width: `${item.bar}%` }}
                        transition={{ duration: 0.8, delay: 1.1 + i * 0.1, ease: [0.22, 1, 0.36, 1] }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Card 3 — Deal Summary */}
            <motion.div
              className="rounded-2xl border overflow-hidden"
              style={{
                background: 'rgba(255,255,255,0.025)',
                backdropFilter: 'blur(20px)',
                WebkitBackdropFilter: 'blur(20px)',
                borderColor: 'rgba(255,255,255,0.07)',
                boxShadow: `0 15px 40px rgba(0,0,0,0.35), 0 0 20px ${GOLD}0.03)`,
              }}
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.9, delay: 1.1, ease: [0.22, 1, 0.36, 1] }}
            >
              <div className="absolute top-0 left-[10%] right-[10%] h-px" style={{ background: `linear-gradient(90deg, transparent, ${GOLD}0.15), transparent)` }} />
              <div className="px-5 pt-5 pb-3">
                <span className="font-mono text-[10px] uppercase tracking-[0.15em]" style={{ color: `${GOLD}0.5)` }}>
                  Deal Summary
                </span>
              </div>
              <div className="px-5 pb-5 grid grid-cols-2 gap-4">
                <div>
                  <span className="text-[11px] font-body block mb-1" style={{ color: 'var(--text-muted)' }}>Stabilized NOI</span>
                  <span className="text-lg font-mono font-medium" style={{ color: '#c8a960' }}>$2.85M</span>
                </div>
                <div>
                  <span className="text-[11px] font-body block mb-1" style={{ color: 'var(--text-muted)' }}>Perm Loan</span>
                  <span className="text-lg font-mono font-medium" style={{ color: '#c8a960' }}>$31.2M</span>
                </div>
                <div>
                  <span className="text-[11px] font-body block mb-1" style={{ color: 'var(--text-muted)' }}>Total Budget</span>
                  <span className="text-lg font-mono font-medium" style={{ color: 'var(--text-secondary)' }}>$48.6M</span>
                </div>
                <div>
                  <span className="text-[11px] font-body block mb-1" style={{ color: 'var(--text-muted)' }}>Exit Cap</span>
                  <span className="text-lg font-mono font-medium" style={{ color: 'var(--text-secondary)' }}>5.25%</span>
                </div>
              </div>
            </motion.div>
          </motion.div>
        </motion.div>

        {/* Mobile-only metric cards */}
        <motion.div
          className="lg:hidden w-full max-w-sm mx-auto mt-12"
          style={{ perspective: '800px' }}
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.6 }}
        >
          <div className="grid grid-cols-2 gap-3">
            <MetricCard label="Project IRR" value={18.7} suffix="%" decimals={1} profile="expressive" />
            <MetricCard label="Equity Multiple" value={2.40} suffix="x" decimals={2} profile="expressive" />
            <MetricCard label="Stabilized NOI" value={2850} prefix="$" suffix="K" profile="expressive" />
            <MetricCard label="Perm Loan" value={31.2} prefix="$" suffix="M" decimals={1} profile="expressive" />
          </div>
        </motion.div>
      </section>

      {/* ─── 3. The Problem ────────────────────────────────── */}
      <section className="relative py-28 px-6">
        <GoldDivider width="120px" />
        <motion.div
          ref={problemRef}
          className="max-w-[720px] mx-auto text-center mt-16"
          initial="hidden"
          animate={problemInView ? 'visible' : 'hidden'}
          variants={staggerContainer(0.15)}
        >
          <motion.span
            variants={fadeInUp('expressive')}
            className="font-mono text-xs uppercase tracking-[0.2em] block mb-6"
            style={{ color: '#c8a960' }}
          >
            The Problem
          </motion.span>
          <motion.p
            variants={fadeInUp('expressive')}
            className="font-display text-2xl sm:text-3xl md:text-4xl leading-relaxed"
            style={{ color: 'var(--text-primary)' }}
          >
            Developers model $50M deals in{' '}
            <span
              className="relative inline-block"
              style={{
                color: 'var(--accent-danger)',
                textShadow: '0 0 30px rgba(248,81,73,0.3)',
              }}
            >
              broken spreadsheets
              <span
                className="absolute bottom-0 left-0 right-0 h-px"
                style={{ background: 'linear-gradient(90deg, transparent, rgba(248,81,73,0.4), transparent)' }}
              />
            </span>{' '}
            with hardcoded formulas, no version control, and zero auditability.
          </motion.p>
          <motion.p
            variants={fadeInUp('expressive')}
            className="mt-6 text-lg font-body"
            style={{ color: 'var(--text-muted)' }}
          >
            One wrong cell reference can cost millions.
          </motion.p>
        </motion.div>
      </section>

      {/* ─── 4. What We Underwrite ─────────────────────────── */}
      <section className="relative py-28 px-6">
        <motion.div
          ref={dealTypesRef}
          className="max-w-5xl mx-auto"
          initial="hidden"
          animate={dealTypesInView ? 'visible' : 'hidden'}
          variants={staggerContainer(0.1)}
        >
          <motion.span
            variants={fadeInUp('expressive')}
            className="font-mono text-xs uppercase tracking-[0.2em] block text-center mb-3"
            style={{ color: '#c8a960' }}
          >
            Deal Types
          </motion.span>
          <motion.h2
            variants={fadeInUp('expressive')}
            className="font-display text-3xl sm:text-4xl text-center mb-4"
            style={{ color: 'var(--text-primary)' }}
          >
            What We Underwrite
          </motion.h2>
          <motion.p
            variants={fadeInUp('expressive')}
            className="text-center mb-14 font-body max-w-xl mx-auto"
            style={{ color: 'var(--text-secondary)' }}
          >
            Purpose-built models for every stage of the real estate lifecycle.
          </motion.p>

          <motion.div
            className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"
            variants={staggerContainer(0.08)}
          >
            {DEAL_TYPES.map((d) => (
              <GlassCard
                key={d.title}
                profile="expressive"
                hover={!d.comingSoon}
                className={`group ${d.comingSoon ? 'opacity-40' : 'cursor-pointer'}`}
              >
                <div className="relative">
                  {d.comingSoon && (
                    <span
                      className="absolute -top-1 -right-1 font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full border"
                      style={{ borderColor: `${GOLD}0.3)`, color: '#c8a960' }}
                    >
                      Soon
                    </span>
                  )}
                  <div
                    className="w-11 h-11 rounded-xl flex items-center justify-center mb-4 transition-all duration-300 group-hover:shadow-[0_0_20px_rgba(200,169,96,0.2)]"
                    style={{
                      background: `linear-gradient(135deg, ${GOLD}0.12), ${GOLD}0.04))`,
                      border: `1px solid ${GOLD}0.15)`,
                    }}
                  >
                    <d.icon size={20} style={{ color: '#c8a960' }} strokeWidth={1.5} />
                  </div>
                  <h3 className="font-display text-lg mb-2" style={{ color: 'var(--text-primary)' }}>
                    {d.title}
                  </h3>
                  <p className="text-sm font-body leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    {d.desc}
                  </p>
                </div>
              </GlassCard>
            ))}
          </motion.div>
        </motion.div>
      </section>

      {/* ─── 5. How It Works ───────────────────────────────── */}
      <section id="how-it-works" className="relative py-28 px-6">
        <GoldDivider width="120px" />
        <motion.div
          ref={stepsRef}
          className="max-w-5xl mx-auto mt-16"
          initial="hidden"
          animate={stepsInView ? 'visible' : 'hidden'}
          variants={staggerContainer(0.15)}
        >
          <motion.span
            variants={fadeInUp('expressive')}
            className="font-mono text-xs uppercase tracking-[0.2em] block text-center mb-3"
            style={{ color: '#c8a960' }}
          >
            Workflow
          </motion.span>
          <motion.h2
            variants={fadeInUp('expressive')}
            className="font-display text-3xl sm:text-4xl text-center mb-20"
            style={{ color: 'var(--text-primary)' }}
          >
            How It Works
          </motion.h2>

          <div className="relative grid grid-cols-1 md:grid-cols-3 gap-12 md:gap-8">
            {/* Connecting line with gold gradient (desktop) */}
            <div className="hidden md:block absolute top-10 left-[calc(16.67%+32px)] right-[calc(16.67%+32px)] pointer-events-none">
              <motion.div
                className="h-px w-full"
                style={{
                  background: `linear-gradient(90deg, ${GOLD}0.4), ${GOLD}0.15), ${GOLD}0.4))`,
                }}
                initial={{ scaleX: 0 }}
                animate={stepsInView ? { scaleX: 1 } : { scaleX: 0 }}
                transition={{ duration: 1.2, delay: 0.8, ease: [0.22, 1, 0.36, 1] }}
              />
            </div>

            {STEPS.map((s, i) => (
              <motion.div
                key={s.num}
                variants={fadeInUp('expressive')}
                className="flex flex-col items-center text-center"
              >
                {/* Numbered circle with pulse ring */}
                <div className="relative mb-8">
                  {/* Outer pulse ring */}
                  <motion.div
                    className="absolute inset-[-6px] rounded-full"
                    style={{ border: `1px solid ${GOLD}0.15)` }}
                    animate={prefersReducedMotion ? { scale: 1, opacity: 0.3 } : { scale: [1, 1.15, 1], opacity: [0.5, 0, 0.5] }}
                    transition={prefersReducedMotion ? { duration: 0 } : { duration: 3, repeat: Infinity, delay: i * 0.5 }}
                  />
                  <div
                    className="relative flex items-center justify-center w-20 h-20 rounded-full z-10"
                    style={{
                      border: `1.5px solid ${GOLD}0.4)`,
                      background: 'var(--bg-base)',
                      boxShadow: `0 0 30px ${GOLD}0.12), inset 0 0 20px ${GOLD}0.05)`,
                    }}
                  >
                    <span className="font-mono text-xl font-medium" style={{ color: '#c8a960' }}>{s.num}</span>
                  </div>
                </div>
                <h3 className="font-display text-xl mb-3" style={{ color: 'var(--text-primary)' }}>
                  {s.title}
                </h3>
                <p className="text-sm font-body leading-relaxed max-w-[280px]" style={{ color: 'var(--text-secondary)' }}>
                  {s.desc}
                </p>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </section>

      {/* ─── 6. The Engine ─────────────────────────────────── */}
      <section className="relative py-28 px-6">
        <GoldDivider width="120px" />
        <motion.div
          ref={engineRef}
          className="max-w-5xl mx-auto mt-16"
          initial="hidden"
          animate={engineInView ? 'visible' : 'hidden'}
          variants={staggerContainer(0.1)}
        >
          <motion.span
            variants={fadeInUp('expressive')}
            className="font-mono text-xs uppercase tracking-[0.2em] block text-center mb-3"
            style={{ color: '#c8a960' }}
          >
            Under the Hood
          </motion.span>
          <motion.h2
            variants={fadeInUp('expressive')}
            className="font-display text-3xl sm:text-4xl text-center mb-4"
            style={{ color: 'var(--text-primary)' }}
          >
            The Engine
          </motion.h2>
          <motion.p
            variants={fadeInUp('expressive')}
            className="text-center mb-14 font-body max-w-xl mx-auto"
            style={{ color: 'var(--text-secondary)' }}
          >
            Not a template — a calculation engine with 50+ assertions ensuring every output matches institutional standards.
          </motion.p>

          {/* 2x2 capability cards with shimmer hover */}
          <motion.div
            className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8"
            variants={staggerContainer(0.08)}
          >
            {ENGINE_CARDS.map((c) => (
              <GlassCard key={c.title} profile="expressive" className="group cursor-default">
                <div className="flex items-start gap-4">
                  <div
                    className="flex-shrink-0 w-12 h-12 rounded-xl flex items-center justify-center transition-all duration-300 group-hover:shadow-[0_0_20px_rgba(200,169,96,0.15)]"
                    style={{
                      background: `linear-gradient(135deg, ${GOLD}0.1), ${GOLD}0.03))`,
                      border: `1px solid ${GOLD}0.12)`,
                    }}
                  >
                    <span className="font-mono text-2xl" style={{ color: '#c8a960' }}>
                      {c.symbol}
                    </span>
                  </div>
                  <div>
                    <h3 className="font-display text-lg mb-1.5" style={{ color: 'var(--text-primary)' }}>
                      {c.title}
                    </h3>
                    <p className="text-sm font-body leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                      {c.desc}
                    </p>
                  </div>
                </div>
              </GlassCard>
            ))}
          </motion.div>

          {/* Stats bar with gold glow */}
          <motion.div
            ref={statsRef}
            variants={fadeInUp('expressive')}
            className="relative rounded-xl overflow-hidden border"
            style={{
              background: 'rgba(255,255,255,0.02)',
              backdropFilter: 'blur(12px)',
              WebkitBackdropFilter: 'blur(12px)',
              borderColor: 'rgba(255,255,255,0.06)',
            }}
          >
            {/* Top glow line */}
            <div
              className="absolute top-0 left-[10%] right-[10%] h-px pointer-events-none"
              style={{
                background: `linear-gradient(90deg, transparent, ${GOLD}0.25), transparent)`,
              }}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x" style={{ borderColor: 'rgba(255,255,255,0.06)' }}>
              {[
                { label: 'Calibration Tolerance', pre: '<', val: bps, suf: ' bps' },
                { label: 'Monthly Cash Flow Points', pre: '', val: points, suf: '' },
                { label: 'Regression Assertions', pre: '', val: assertions, suf: '+' },
              ].map((s) => (
                <div key={s.label} className="flex flex-col items-center py-7 px-4">
                  <span
                    className="text-xs uppercase tracking-wider font-body mb-3"
                    style={{ color: 'rgba(255,255,255,0.4)' }}
                  >
                    {s.label}
                  </span>
                  <span
                    className="font-mono text-3xl font-medium"
                    style={{
                      color: '#c8a960',
                      textShadow: `0 0 20px ${GOLD}0.3)`,
                    }}
                  >
                    {s.pre}{s.val}{s.suf}
                  </span>
                </div>
              ))}
            </div>
          </motion.div>
        </motion.div>
      </section>

      {/* ─── 7. What's Coming ──────────────────────────────── */}
      <section className="relative py-28 px-6">
        <GoldDivider width="120px" />
        <motion.div
          ref={visionRef}
          className="max-w-4xl mx-auto mt-16"
          initial="hidden"
          animate={visionInView ? 'visible' : 'hidden'}
          variants={staggerContainer(0.12)}
        >
          <motion.span
            variants={fadeInUp('expressive')}
            className="font-mono text-xs uppercase tracking-[0.2em] block text-center mb-3"
            style={{ color: '#c8a960' }}
          >
            Roadmap
          </motion.span>
          <motion.h2
            variants={fadeInUp('expressive')}
            className="font-display text-3xl sm:text-4xl text-center mb-14"
            style={{ color: 'var(--text-primary)' }}
          >
            What&apos;s Coming
          </motion.h2>

          <motion.div
            className="grid grid-cols-1 sm:grid-cols-3 gap-4"
            variants={staggerContainer(0.1)}
          >
            {VISION_CARDS.map((v) => (
              <GlassCard key={v.badge} profile="expressive" className="group">
                <span
                  className="inline-block font-mono text-[10px] uppercase tracking-[0.15em] px-3 py-1 rounded-full border mb-5 transition-all duration-300 group-hover:shadow-[0_0_12px_rgba(200,169,96,0.15)]"
                  style={{ borderColor: `${GOLD}0.25)`, color: '#c8a960' }}
                >
                  {v.badge}
                </span>
                <h3 className="font-display text-lg mb-2" style={{ color: 'var(--text-primary)' }}>
                  {v.title}
                </h3>
                <p className="text-sm font-body leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {v.desc}
                </p>
              </GlassCard>
            ))}
          </motion.div>
        </motion.div>
      </section>

      {/* ─── 8. Closing CTA ───────────────────────────────── */}
      <section className="relative py-28 px-6">
        <motion.div
          ref={ctaRef}
          className="max-w-3xl mx-auto text-center"
          initial="hidden"
          animate={ctaInView ? 'visible' : 'hidden'}
          variants={staggerContainer(0.15)}
        >
          {/* Ambient glow behind CTA */}
          <div
            className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[300px] pointer-events-none"
            style={{
              background: `radial-gradient(ellipse, ${GOLD}0.06) 0%, transparent 70%)`,
              filter: 'blur(60px)',
            }}
          />

          <motion.h2
            variants={fadeInUp('expressive')}
            className="font-display text-3xl sm:text-4xl md:text-5xl mb-6 relative z-10"
            style={{
              background: `linear-gradient(135deg, #ffffff 0%, ${GOLD}1) 50%, #ffffff 100%)`,
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              backgroundClip: 'text',
            }}
          >
            Ready to Underwrite?
          </motion.h2>
          <motion.p
            variants={fadeInUp('expressive')}
            className="text-lg font-body mb-10 relative z-10"
            style={{ color: 'var(--text-secondary)' }}
          >
            Stop wrestling with spreadsheets. Start modeling with precision.
          </motion.p>
          <motion.div variants={fadeInUp('expressive')} className="relative z-10 flex justify-center">
            <Link href="/login">
              <GoldButton size="lg">
                <span className="flex items-center gap-2">
                  Start Underwriting
                  <ArrowRight size={18} />
                </span>
              </GoldButton>
            </Link>
          </motion.div>
        </motion.div>
      </section>

      {/* ─── 9. Footer ─────────────────────────────────────── */}
      <footer className="relative py-14 px-6">
        <div
          className="absolute top-0 left-0 right-0 h-px"
          style={{
            background: 'linear-gradient(90deg, transparent 10%, rgba(255,255,255,0.06) 50%, transparent 90%)',
          }}
        />
        <div className="max-w-5xl mx-auto">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-8">
            <div className="flex items-center gap-3">
              <OwlLogo size={22} color="#c8a960" />
              <span className="font-display text-lg" style={{ color: '#c8a960' }}>
                DealLens
              </span>
            </div>
            <div className="flex items-center gap-6">
              <span className="text-sm font-body" style={{ color: 'var(--text-secondary)' }}>
                Ready to underwrite?
              </span>
              <Link href="/login">
                <GoldButton variant="ghost" size="sm">Log In</GoldButton>
              </Link>
              <Link href="/login" className="hidden sm:block">
                <GoldButton size="sm">Get Started</GoldButton>
              </Link>
            </div>
          </div>
          <div className="mt-8 pt-6 flex flex-col sm:flex-row items-center justify-between gap-4" style={{ borderTop: '1px solid rgba(255,255,255,0.04)' }}>
            <span className="text-xs font-body" style={{ color: 'var(--text-muted)' }}>
              &copy; {new Date().getFullYear()} DealLens by PythonicLabs. All rights reserved.
            </span>
            <span className="text-xs font-body" style={{ color: 'var(--text-muted)' }}>
              Institutional-grade underwriting for modern developers.
            </span>
          </div>
        </div>
      </footer>
    </div>
  )
}
