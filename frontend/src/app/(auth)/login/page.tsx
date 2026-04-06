'use client'

import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { createClient } from '@/lib/supabase/client'
import { useRouter } from 'next/navigation'

// --- Timing ---
const T = {
    particlesStart: 0,
    buildStart: 0.2,
    buildDuration: 2.5,
    lensSwirl: 1.8,
    textDrop: 2.8,
    tagline: 3.2,
    formSlide: 3.4,
    buildFade: 3.6,
}

const EASE = [0.16, 1, 0.3, 1] as const
const GOLD = 'rgba(200,169,96,'

// ════════════════════════════════════════════════
//  LAYER 1 (BACK) — Persistent Gold Particles
// ════════════════════════════════════════════════
function GoldParticles() {
    const particles = Array.from({ length: 50 }, (_, i) => ({
        id: i,
        x: Math.random() * 100,
        y: 60 + Math.random() * 40,
        size: Math.random() * 2.5 + 0.5,
        delay: Math.random() * 5,
        duration: 4 + Math.random() * 6,
        drift: (Math.random() - 0.5) * 30,
        opacity: 0.15 + Math.random() * 0.4,
    }))

    return (
        <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
            {particles.map((p) => (
                <motion.div
                    key={p.id}
                    className="absolute rounded-full"
                    style={{
                        left: `${p.x}%`,
                        bottom: `${100 - p.y}%`,
                        width: p.size,
                        height: p.size,
                        background: `${GOLD}${p.opacity})`,
                        boxShadow: `0 0 ${p.size * 4}px ${GOLD}0.3)`,
                    }}
                    animate={{
                        y: [0, -(100 + Math.random() * 300)],
                        x: [0, p.drift],
                        opacity: [0, p.opacity, p.opacity, 0],
                    }}
                    transition={{
                        duration: p.duration,
                        delay: p.delay,
                        repeat: Infinity,
                        ease: 'linear',
                    }}
                />
            ))}
        </div>
    )
}

// ════════════════════════════════════════════════
//  LAYER 2 (MID) — Architectural Blueprint Build
// ════════════════════════════════════════════════
function BlueprintBuilding() {
    const stroke = `${GOLD}0.5)`
    const strokeLight = `${GOLD}0.25)`
    const strokeBright = `${GOLD}0.7)`

    // Scaffolding X-braces for each floor section
    const scaffolding = [
        // Left scaffolding
        { x1: 30, y1: 240, x2: 42, y2: 200, d: 0.3 },
        { x1: 42, y1: 240, x2: 30, y2: 200, d: 0.35 },
        { x1: 30, y1: 200, x2: 42, y2: 160, d: 0.5 },
        { x1: 42, y1: 200, x2: 30, y2: 160, d: 0.55 },
        { x1: 30, y1: 160, x2: 42, y2: 120, d: 0.7 },
        { x1: 42, y1: 160, x2: 30, y2: 120, d: 0.75 },
        // Right scaffolding
        { x1: 158, y1: 240, x2: 170, y2: 200, d: 0.35 },
        { x1: 170, y1: 240, x2: 158, y2: 200, d: 0.4 },
        { x1: 158, y1: 200, x2: 170, y2: 160, d: 0.55 },
        { x1: 170, y1: 200, x2: 158, y2: 160, d: 0.6 },
        { x1: 158, y1: 160, x2: 170, y2: 120, d: 0.75 },
        { x1: 170, y1: 160, x2: 158, y2: 120, d: 0.8 },
    ]

    // Floor beams (horizontal structural lines)
    const floors = [
        { y: 200, d: 0.4 }, { y: 160, d: 0.6 },
        { y: 120, d: 0.8 }, { y: 80, d: 1.0 },
        { y: 55, d: 1.2 },
    ]

    // Window rows — 4 floors, 5 windows each
    const windows: { x: number; y: number; w: number; h: number; delay: number }[] = []
    const windowFloors = [170, 130, 90, 62]
    windowFloors.forEach((fy, fi) => {
        for (let col = 0; col < 5; col++) {
            windows.push({
                x: 58 + col * 19,
                y: fy,
                w: 12,
                h: fi === 3 ? 12 : 18,
                delay: 1.2 + fi * 0.15 + col * 0.06,
            })
        }
    })

    // Which windows light up (random subset)
    const litWindows = [0, 3, 6, 8, 11, 14, 16, 19]

    return (
        <motion.div
            className="absolute inset-0 flex items-center justify-center pointer-events-none z-10"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: T.buildStart, duration: 0.3 }}
        >
            <motion.svg viewBox="0 0 200 280" className="w-64 h-auto" style={{ filter: `drop-shadow(0 0 8px ${GOLD}0.15))` }}>
                {/* Blueprint grid (faint background) */}
                {Array.from({ length: 14 }, (_, i) => (
                    <motion.line
                        key={`hgrid-${i}`}
                        x1="0" y1={i * 20} x2="200" y2={i * 20}
                        stroke={`${GOLD}0.04)`} strokeWidth="0.3"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: T.buildStart + 0.1, duration: 0.5 }}
                    />
                ))}
                {Array.from({ length: 10 }, (_, i) => (
                    <motion.line
                        key={`vgrid-${i}`}
                        x1={i * 20} y1="0" x2={i * 20} y2="280"
                        stroke={`${GOLD}0.04)`} strokeWidth="0.3"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: T.buildStart + 0.1, duration: 0.5 }}
                    />
                ))}

                {/* Ground / Foundation */}
                <motion.line
                    x1="15" y1="242" x2="185" y2="242"
                    stroke={strokeBright} strokeWidth="2"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.buildStart, duration: 0.4 }}
                />
                <motion.line
                    x1="25" y1="245" x2="175" y2="245"
                    stroke={strokeLight} strokeWidth="0.5"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.buildStart + 0.05, duration: 0.35 }}
                />

                {/* Main structure — walls rising */}
                <motion.line
                    x1="45" y1="242" x2="45" y2="48"
                    stroke={strokeBright} strokeWidth="1.5"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.buildStart + 0.2, duration: 1.0, ease: 'easeOut' }}
                />
                <motion.line
                    x1="155" y1="242" x2="155" y2="48"
                    stroke={strokeBright} strokeWidth="1.5"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.buildStart + 0.25, duration: 1.0, ease: 'easeOut' }}
                />
                {/* Inner structural columns */}
                <motion.line
                    x1="100" y1="242" x2="100" y2="55"
                    stroke={strokeLight} strokeWidth="0.5" strokeDasharray="2 4"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.buildStart + 0.4, duration: 0.8 }}
                />

                {/* Floor beams */}
                {floors.map((f, i) => (
                    <motion.line
                        key={`floor-${i}`}
                        x1="45" y1={f.y} x2="155" y2={f.y}
                        stroke={stroke} strokeWidth="1"
                        initial={{ pathLength: 0 }}
                        animate={{ pathLength: 1 }}
                        transition={{ delay: T.buildStart + f.d, duration: 0.3 }}
                    />
                ))}

                {/* Roof / crown */}
                <motion.path
                    d="M 40 48 L 100 30 L 160 48"
                    fill="none" stroke={strokeBright} strokeWidth="1.5"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.buildStart + 1.3, duration: 0.4, ease: 'easeOut' }}
                />
                <motion.line
                    x1="100" y1="30" x2="100" y2="18"
                    stroke={strokeBright} strokeWidth="1"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.buildStart + 1.5, duration: 0.2 }}
                />
                {/* Antenna / spire detail */}
                <motion.circle
                    cx="100" cy="15" r="2.5"
                    fill="none" stroke={stroke} strokeWidth="0.8"
                    initial={{ scale: 0, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ delay: T.buildStart + 1.6, duration: 0.2 }}
                />

                {/* Scaffolding X-braces */}
                {scaffolding.map((s, i) => (
                    <motion.line
                        key={`scaff-${i}`}
                        x1={s.x1} y1={s.y1} x2={s.x2} y2={s.y2}
                        stroke={`${GOLD}0.15)`} strokeWidth="0.5"
                        initial={{ pathLength: 0 }}
                        animate={{ pathLength: [0, 1, 1, 0] }}
                        transition={{
                            delay: T.buildStart + s.d,
                            duration: 2.0,
                            times: [0, 0.3, 0.7, 1],
                        }}
                    />
                ))}

                {/* Windows */}
                {windows.map((w, i) => (
                    <motion.rect
                        key={`win-${i}`}
                        x={w.x} y={w.y} width={w.w} height={w.h} rx="1"
                        fill="none"
                        stroke={strokeLight}
                        strokeWidth="0.6"
                        initial={{ opacity: 0, scale: 0 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{
                            delay: T.buildStart + w.delay,
                            duration: 0.2,
                            ease: 'backOut',
                        }}
                    />
                ))}

                {/* Window lights turning on */}
                {litWindows.map((idx) => {
                    const w = windows[idx]
                    if (!w) return null
                    return (
                        <motion.rect
                            key={`lit-${idx}`}
                            x={w.x + 1} y={w.y + 1}
                            width={w.w - 2} height={w.h - 2} rx="0.5"
                            fill={`${GOLD}0.2)`}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: [0, 0.8, 0.4, 0.7, 0.5] }}
                            transition={{
                                delay: T.buildStart + w.delay + 0.4,
                                duration: 3,
                                repeat: Infinity,
                                repeatType: 'reverse',
                            }}
                        />
                    )
                })}

                {/* Crane — animated arm */}
                <motion.g
                    initial={{ opacity: 0 }}
                    animate={{ opacity: [0, 0.6, 0.6, 0] }}
                    transition={{ delay: T.buildStart, duration: T.buildDuration, times: [0, 0.1, 0.8, 1] }}
                >
                    {/* Crane mast */}
                    <line x1="170" y1="242" x2="170" y2="10" stroke={`${GOLD}0.25)`} strokeWidth="1" />
                    {/* Crane jib (horizontal arm) */}
                    <line x1="170" y1="12" x2="80" y2="12" stroke={`${GOLD}0.25)`} strokeWidth="0.8" />
                    {/* Counter-jib */}
                    <line x1="170" y1="12" x2="190" y2="12" stroke={`${GOLD}0.2)`} strokeWidth="0.8" />
                    {/* Counterweight */}
                    <rect x="185" y="10" width="8" height="6" fill={`${GOLD}0.15)`} rx="1" />
                    {/* Cable from jib */}
                    <motion.line
                        x1="110" y1="12" x2="110" y2="12"
                        stroke={`${GOLD}0.3)`} strokeWidth="0.5"
                        animate={{ y2: [12, 55, 55, 80, 80, 12], x1: [110, 110, 90, 90, 110, 110], x2: [110, 110, 90, 90, 110, 110] }}
                        transition={{ delay: T.buildStart + 0.3, duration: 2.2, ease: 'easeInOut' }}
                    />
                    {/* Hook */}
                    <motion.circle
                        cx="110" cy="12" r="2"
                        fill="none" stroke={`${GOLD}0.3)`} strokeWidth="0.5"
                        animate={{ cy: [12, 55, 55, 80, 80, 12], cx: [110, 110, 90, 90, 110, 110] }}
                        transition={{ delay: T.buildStart + 0.3, duration: 2.2, ease: 'easeInOut' }}
                    />
                    {/* Structural bracing on mast */}
                    {[40, 80, 120, 160, 200].map((y, i) => (
                        <motion.line
                            key={`brace-${i}`}
                            x1="168" y1={y} x2="172" y2={y - 30}
                            stroke={`${GOLD}0.12)`} strokeWidth="0.4"
                            initial={{ pathLength: 0 }}
                            animate={{ pathLength: 1 }}
                            transition={{ delay: T.buildStart + 0.1 + i * 0.05, duration: 0.3 }}
                        />
                    ))}
                </motion.g>

                {/* Dimension lines (architectural detail) */}
                <motion.g
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 0.3 }}
                    transition={{ delay: T.buildStart + 0.5, duration: 0.5 }}
                >
                    <line x1="20" y1="48" x2="20" y2="242" stroke={`${GOLD}0.15)`} strokeWidth="0.3" />
                    <line x1="18" y1="48" x2="22" y2="48" stroke={`${GOLD}0.15)`} strokeWidth="0.3" />
                    <line x1="18" y1="242" x2="22" y2="242" stroke={`${GOLD}0.15)`} strokeWidth="0.3" />
                </motion.g>
            </motion.svg>
        </motion.div>
    )
}

// ════════════════════════════════════════════════
//  Swirling Lens Logo (Superman 540° entrance)
// ════════════════════════════════════════════════
function LensLogo() {
    return (
        <motion.div
            className="relative w-28 h-28 mx-auto"
            initial={{ opacity: 0, scale: 0, rotate: -540 }}
            animate={{ opacity: 1, scale: 1, rotate: 0 }}
            transition={{ delay: T.lensSwirl, duration: 1.4, ease: EASE }}
        >
            {/* Outer glow ring */}
            <motion.div
                className="absolute -inset-3 rounded-full"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: T.lensSwirl + 0.5, duration: 0.6 }}
                style={{
                    background: `radial-gradient(circle, ${GOLD}0.08) 0%, transparent 70%)`,
                }}
            />
            {/* Outer ring */}
            <motion.div
                className="absolute inset-0 rounded-full"
                style={{
                    border: `2px solid ${GOLD}0.7)`,
                    boxShadow: `0 0 30px ${GOLD}0.3), 0 0 60px ${GOLD}0.15), inset 0 0 20px ${GOLD}0.08)`,
                }}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: T.lensSwirl + 0.3, duration: 0.5 }}
            />
            {/* Middle ring */}
            <motion.div
                className="absolute inset-2.5 rounded-full"
                style={{ border: `1px solid ${GOLD}0.35)` }}
                initial={{ opacity: 0, scale: 0.6 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: T.lensSwirl + 0.5, duration: 0.4, ease: 'backOut' }}
            />
            {/* Inner ring */}
            <motion.div
                className="absolute inset-5 rounded-full"
                style={{ border: `1px solid ${GOLD}0.2)` }}
                initial={{ opacity: 0, scale: 0.4 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: T.lensSwirl + 0.6, duration: 0.4, ease: 'backOut' }}
            />
            {/* Lens glass effect */}
            <motion.div
                className="absolute inset-5 rounded-full"
                style={{
                    background: `radial-gradient(circle at 40% 35%, ${GOLD}0.08), transparent 60%)`,
                }}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: T.lensSwirl + 0.7, duration: 0.5 }}
            />
            {/* SVG crosshair + inner detail */}
            <motion.svg viewBox="0 0 112 112" className="absolute inset-0 w-full h-full">
                {/* Center focal circle */}
                <motion.circle
                    cx="56" cy="56" r="10"
                    fill="none" stroke={`${GOLD}0.5)`} strokeWidth="1"
                    initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }}
                    transition={{ delay: T.lensSwirl + 0.7, duration: 0.4 }}
                />
                <motion.circle
                    cx="56" cy="56" r="4"
                    fill={`${GOLD}0.3)`}
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: T.lensSwirl + 0.9, duration: 0.3, ease: 'backOut' }}
                />
                {/* Crosshair lines */}
                {[
                    { x1: 56, y1: 14, x2: 56, y2: 40 },
                    { x1: 56, y1: 72, x2: 56, y2: 98 },
                    { x1: 14, y1: 56, x2: 40, y2: 56 },
                    { x1: 72, y1: 56, x2: 98, y2: 56 },
                ].map((l, i) => (
                    <motion.line
                        key={i} {...l}
                        stroke={`${GOLD}0.3)`} strokeWidth="0.8"
                        initial={{ pathLength: 0 }}
                        animate={{ pathLength: 1 }}
                        transition={{ delay: T.lensSwirl + 0.8 + i * 0.05, duration: 0.25 }}
                    />
                ))}
                {/* Tick marks on crosshairs */}
                {[20, 28, 84, 92].map((pos, i) => (
                    <motion.line
                        key={`htick-${i}`}
                        x1={pos} y1="54" x2={pos} y2="58"
                        stroke={`${GOLD}0.2)`} strokeWidth="0.5"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: T.lensSwirl + 1.0, duration: 0.2 }}
                    />
                ))}
                {[20, 28, 84, 92].map((pos, i) => (
                    <motion.line
                        key={`vtick-${i}`}
                        x1="54" y1={pos} x2="58" y2={pos}
                        stroke={`${GOLD}0.2)`} strokeWidth="0.5"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: T.lensSwirl + 1.0, duration: 0.2 }}
                    />
                ))}
                {/* Diagonal accent lines */}
                {[
                    { x1: 26, y1: 26, x2: 38, y2: 38 },
                    { x1: 86, y1: 26, x2: 74, y2: 38 },
                    { x1: 26, y1: 86, x2: 38, y2: 74 },
                    { x1: 86, y1: 86, x2: 74, y2: 74 },
                ].map((l, i) => (
                    <motion.line
                        key={`diag-${i}`} {...l}
                        stroke={`${GOLD}0.15)`} strokeWidth="0.5"
                        initial={{ pathLength: 0 }}
                        animate={{ pathLength: 1 }}
                        transition={{ delay: T.lensSwirl + 0.9 + i * 0.04, duration: 0.3 }}
                    />
                ))}
            </motion.svg>
            {/* Breathing glow pulse */}
            <motion.div
                className="absolute -inset-1 rounded-full"
                animate={{
                    boxShadow: [
                        `0 0 20px ${GOLD}0.15), 0 0 40px ${GOLD}0.05)`,
                        `0 0 35px ${GOLD}0.3), 0 0 70px ${GOLD}0.1)`,
                        `0 0 20px ${GOLD}0.15), 0 0 40px ${GOLD}0.05)`,
                    ],
                }}
                transition={{ delay: T.lensSwirl + 1.2, duration: 3, repeat: Infinity, ease: 'easeInOut' }}
            />
        </motion.div>
    )
}

// ════════════════════════════════════════════════
//  Golden Streak Flash (on text arrival)
// ════════════════════════════════════════════════
function GoldenStreak() {
    return (
        <motion.div
            className="absolute inset-0 overflow-hidden pointer-events-none"
            initial={{ opacity: 0 }}
            animate={{ opacity: [0, 1, 0] }}
            transition={{ delay: T.textDrop, duration: 0.6 }}
        >
            <motion.div
                className="absolute top-1/2 h-[2px] w-[120%] -translate-y-1/2"
                style={{
                    background: `linear-gradient(90deg, transparent 0%, ${GOLD}0) 20%, ${GOLD}0.8) 50%, ${GOLD}0) 80%, transparent 100%)`,
                }}
                initial={{ left: '-120%' }}
                animate={{ left: '120%' }}
                transition={{ delay: T.textDrop, duration: 0.5, ease: 'easeIn' }}
            />
        </motion.div>
    )
}

// ════════════════════════════════════════════════
//  MAIN PAGE
// ════════════════════════════════════════════════
export default function LoginPage() {
    const [isLogin, setIsLogin] = useState(true)
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [confirmPassword, setConfirmPassword] = useState('')
    const [error, setError] = useState<string | null>(null)
    const [successMsg, setSuccessMsg] = useState<string | null>(null)
    const [loading, setLoading] = useState(false)
    const [introComplete, setIntroComplete] = useState(false)
    const router = useRouter()

    useEffect(() => {
        const timer = setTimeout(() => setIntroComplete(true), (T.buildFade) * 1000)
        return () => clearTimeout(timer)
    }, [])

    useEffect(() => {
        setError(null)
        setSuccessMsg(null)
        setPassword('')
        setConfirmPassword('')
    }, [isLogin])

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        setError(null)
        setSuccessMsg(null)
        setLoading(true)

        const supabase = createClient()

        try {
            if (isLogin) {
                const { error } = await supabase.auth.signInWithPassword({ email, password })
                if (error) throw error
                router.push('/dashboard')
            } else {
                if (password !== confirmPassword) throw new Error('Passwords do not match')
                const { error } = await supabase.auth.signUp({ email, password })
                if (error) throw error
                setSuccessMsg("Check your email to confirm your account")
            }
        } catch (err: any) {
            setError(err.message || 'An error occurred during authentication')
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="relative w-full min-h-screen flex flex-col justify-center items-center overflow-hidden" style={{ background: '#F4F2ED' }}>
            {/* ── LAYER 1: Particles (persistent, always visible) ── */}
            <GoldParticles />

            {/* ── Radial vignette ── */}
            <div className="absolute inset-0 pointer-events-none z-[1]" style={{
                background: 'radial-gradient(ellipse at 50% 40%, rgba(200,169,96,0.05) 0%, transparent 50%)',
            }} />

            {/* ── LAYER 2: Building blueprint (fades after intro) ── */}
            <motion.div
                animate={{
                    opacity: introComplete ? 0 : 1,
                    scale: introComplete ? 0.92 : 1,
                    filter: introComplete ? 'blur(4px)' : 'blur(0px)',
                }}
                transition={{ duration: 0.8, ease: EASE }}
                className="absolute inset-0 pointer-events-none"
            >
                <BlueprintBuilding />
            </motion.div>

            {/* ── Ambient glow behind form (appears after building fades) ── */}
            <motion.div
                className="absolute pointer-events-none z-[2]"
                style={{
                    width: '500px',
                    height: '500px',
                    top: '35%',
                    left: '50%',
                    transform: 'translate(-50%, -50%)',
                    background: `radial-gradient(circle, ${GOLD}0.06) 0%, ${GOLD}0.02) 40%, transparent 70%)`,
                }}
                initial={{ opacity: 0 }}
                animate={{ opacity: introComplete ? 1 : 0 }}
                transition={{ duration: 1.2 }}
            />

            {/* ── LAYER 3: Content (front / floating) ── */}
            <div className="relative z-10 w-full max-w-md px-6">
                {/* Lens Logo */}
                <div className="mb-6">
                    <LensLogo />
                </div>

                {/* "DEALLENS" text with golden streak */}
                <div className="relative mb-1">
                    <motion.div
                        className="text-center"
                        initial={{ opacity: 0, y: -50, scale: 1.3 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        transition={{ delay: T.textDrop, duration: 0.5, ease: EASE }}
                    >
                        <h1
                            className="font-display text-5xl md:text-6xl tracking-wider"
                            style={{
                                color: '#c8a960',
                            }}
                        >
                            DealLens
                        </h1>
                    </motion.div>
                    <GoldenStreak />
                </div>

                {/* Impact line */}
                <motion.div
                    className="mx-auto mb-2"
                    style={{
                        height: '1px',
                        background: `linear-gradient(90deg, transparent, ${GOLD}0.5), transparent)`,
                    }}
                    initial={{ width: 0, opacity: 0 }}
                    animate={{ width: '50%', opacity: 1 }}
                    transition={{ delay: T.textDrop + 0.15, duration: 0.6, ease: EASE }}
                />

                {/* Tagline */}
                <motion.p
                    className="text-center text-sm tracking-[0.25em] uppercase mb-10 font-body"
                    style={{ color: '#8A8A8A' }}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: T.tagline, duration: 0.5, ease: EASE }}
                >
                    Institutional-Grade Underwriting
                </motion.p>

                {/* ── FORM CARD (the hero moment) ── */}
                <motion.div
                    initial={{ opacity: 0, y: 60 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: T.formSlide, duration: 0.8, ease: EASE }}
                    className="group/card"
                >
                    <div
                        className="relative overflow-hidden rounded-2xl p-8 transition-shadow duration-500"
                        style={{
                            background: '#FFFFFF',
                            border: `1px solid ${GOLD}0.12)`,
                            boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.boxShadow = '0 2px 8px rgba(0,0,0,0.08), 0 8px 32px rgba(0,0,0,0.06)'
                            e.currentTarget.style.borderColor = `${GOLD}0.22)`
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.boxShadow = '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)'
                            e.currentTarget.style.borderColor = `${GOLD}0.12)`
                        }}
                    >
                        {/* Top edge glow line */}
                        <div
                            className="absolute top-0 left-[10%] right-[10%] h-px"
                            style={{ background: `linear-gradient(90deg, transparent, ${GOLD}0.3), transparent)` }}
                        />

                        <form onSubmit={handleSubmit} className="flex flex-col gap-5">
                            <AnimatePresence mode="wait">
                                {error && (
                                    <motion.div
                                        key="error"
                                        initial={{ opacity: 0, height: 0 }}
                                        animate={{ opacity: 1, height: 'auto' }}
                                        exit={{ opacity: 0, height: 0 }}
                                        className="text-sm text-center animate-shake"
                                        style={{ color: '#C62828' }}
                                    >
                                        {error}
                                    </motion.div>
                                )}
                                {successMsg && (
                                    <motion.div
                                        key="success"
                                        initial={{ opacity: 0, height: 0 }}
                                        animate={{ opacity: 1, height: 'auto' }}
                                        exit={{ opacity: 0, height: 0 }}
                                        className="text-sm text-center"
                                        style={{ color: '#2E7D32' }}
                                    >
                                        {successMsg}
                                    </motion.div>
                                )}
                            </AnimatePresence>

                            {/* Email field */}
                            <div className="flex flex-col group/field">
                                <label className="text-xs mb-1.5 font-body transition-colors duration-150"
                                    style={{ color: '#8A8A8A' }}>
                                    Email
                                </label>
                                <input
                                    type="email"
                                    required
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    className="bg-transparent outline-none py-2.5 font-body text-[15px] transition-all duration-300"
                                    style={{
                                        color: '#1A1A1A',
                                        borderBottom: '1px solid #E0DDD6',
                                    }}
                                    onFocus={(e) => {
                                        e.target.style.borderBottom = `1px solid ${GOLD}0.6)`
                                        e.target.style.boxShadow = `0 1px 12px ${GOLD}0.15)`
                                    }}
                                    onBlur={(e) => {
                                        e.target.style.borderBottom = '1px solid #E0DDD6'
                                        e.target.style.boxShadow = 'none'
                                    }}
                                />
                            </div>

                            {/* Password field */}
                            <div className="flex flex-col group/field">
                                <label className="text-xs mb-1.5 font-body transition-colors duration-150"
                                    style={{ color: '#8A8A8A' }}>
                                    Password
                                </label>
                                <input
                                    type="password"
                                    required
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    className="bg-transparent outline-none py-2.5 font-body text-[15px] transition-all duration-300"
                                    style={{
                                        color: '#1A1A1A',
                                        borderBottom: '1px solid #E0DDD6',
                                    }}
                                    onFocus={(e) => {
                                        e.target.style.borderBottom = `1px solid ${GOLD}0.6)`
                                        e.target.style.boxShadow = `0 1px 12px ${GOLD}0.15)`
                                    }}
                                    onBlur={(e) => {
                                        e.target.style.borderBottom = '1px solid #E0DDD6'
                                        e.target.style.boxShadow = 'none'
                                    }}
                                />
                            </div>

                            {/* Confirm Password (sign up only) */}
                            <AnimatePresence>
                                {!isLogin && (
                                    <motion.div
                                        initial={{ opacity: 0, height: 0 }}
                                        animate={{ opacity: 1, height: 'auto' }}
                                        exit={{ opacity: 0, height: 0 }}
                                        transition={{ duration: 0.3, ease: 'easeInOut' }}
                                        className="overflow-hidden"
                                    >
                                        <div className="flex flex-col pt-1 pb-1">
                                            <label className="text-xs mb-1.5 font-body"
                                                style={{ color: '#8A8A8A' }}>
                                                Confirm Password
                                            </label>
                                            <input
                                                type="password"
                                                required={!isLogin}
                                                value={confirmPassword}
                                                onChange={(e) => setConfirmPassword(e.target.value)}
                                                className="w-full bg-transparent outline-none py-2.5 font-body text-[15px] transition-all duration-300"
                                                style={{
                                                    color: '#1A1A1A',
                                                    borderBottom: '1px solid #E0DDD6',
                                                }}
                                                onFocus={(e) => {
                                                    e.target.style.borderBottom = `1px solid ${GOLD}0.6)`
                                                    e.target.style.boxShadow = `0 1px 12px ${GOLD}0.15)`
                                                }}
                                                onBlur={(e) => {
                                                    e.target.style.borderBottom = '1px solid #E0DDD6'
                                                    e.target.style.boxShadow = 'none'
                                                }}
                                            />
                                        </div>
                                    </motion.div>
                                )}
                            </AnimatePresence>

                            {/* Sign In button — gradient with shimmer */}
                            <motion.button
                                type="submit"
                                disabled={loading}
                                className="relative mt-5 w-full font-medium py-3.5 rounded-lg overflow-hidden flex justify-center items-center h-[52px] transition-transform duration-300"
                                style={{
                                    background: 'linear-gradient(135deg, #c8a960 0%, #a88a3d 50%, #c8a960 100%)',
                                    color: '#1A1A1A',
                                    boxShadow: '0 2px 8px rgba(0,0,0,0.08), 0 4px 16px rgba(0,0,0,0.06)',
                                }}
                                whileHover={{ scale: 1.02, boxShadow: `0 0 30px ${GOLD}0.35), 0 4px 20px rgba(0,0,0,0.4)` }}
                                whileTap={{ scale: 0.98 }}
                            >
                                {/* Shimmer sweep on hover */}
                                <motion.div
                                    className="absolute inset-0 pointer-events-none"
                                    style={{
                                        background: 'linear-gradient(105deg, transparent 40%, rgba(255,255,255,0.25) 50%, transparent 60%)',
                                    }}
                                    initial={{ x: '-100%' }}
                                    whileHover={{ x: '100%' }}
                                    transition={{ duration: 0.6, ease: 'easeInOut' }}
                                />
                                {loading ? (
                                    <svg className="animate-spin h-5 w-5" style={{ color: '#1A1A1A' }} xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                                    </svg>
                                ) : (
                                    <span className="relative z-10 text-[15px] font-semibold tracking-wide">
                                        {isLogin ? 'Sign In' : 'Sign Up'}
                                    </span>
                                )}
                            </motion.button>
                        </form>

                        <div className="mt-6 text-center text-sm">
                            <button
                                type="button"
                                onClick={() => setIsLogin(!isLogin)}
                                className="font-body transition-colors duration-200"
                                style={{ color: '#8A8A8A' }}
                                onMouseEnter={(e) => { e.currentTarget.style.color = '#6B6B6B' }}
                                onMouseLeave={(e) => { e.currentTarget.style.color = '#8A8A8A' }}
                            >
                                {isLogin ? "Don't have an account? Sign up" : "Already have an account? Sign in"}
                            </button>
                        </div>

                        <p className="mt-4 text-center text-[11px] font-body" style={{ color: '#AAAAAA' }}>
                            By signing up, you agree to our{' '}
                            <a href="/terms" className="underline" style={{ color: '#c8a960' }}>Terms of Service</a>
                            {' '}and{' '}
                            <a href="/privacy" className="underline" style={{ color: '#c8a960' }}>Privacy Policy</a>.
                        </p>
                    </div>
                </motion.div>
            </div>
        </div>
    )
}
