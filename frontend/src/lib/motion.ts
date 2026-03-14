import type { Variants, Transition } from 'framer-motion'

// ─── Easing ───────────────────────────────────────────────────
export const EASE = [0.16, 1, 0.3, 1] as const
export const EASE_SPRING = [0.34, 1.56, 0.64, 1] as const
export const EASE_SMOOTH = [0.4, 0, 0.2, 1] as const

// ─── Gold constant (matches login page) ──────────────────────
export const GOLD = 'rgba(200,169,96,'

// ─── Motion Profiles ─────────────────────────────────────────
export const PROFILES = {
  restrained: { duration: 0.4, y: 10, ease: EASE },
  precise: { duration: 0.3, y: 8, ease: EASE_SMOOTH },
  expressive: { duration: 0.7, y: 20, ease: EASE_SPRING },
} as const

// ─── Shared Variants ─────────────────────────────────────────

export const staggerContainer = (
  stagger = 0.08,
  delay = 0,
): Variants => ({
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: stagger,
      delayChildren: delay,
    },
  },
})

export const fadeInUp = (
  profile: keyof typeof PROFILES = 'restrained',
): Variants => {
  const p = PROFILES[profile]
  return {
    hidden: { opacity: 0, y: p.y },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: p.duration, ease: p.ease as unknown as [number, number, number, number] },
    },
  }
}

export const scaleIn = (
  profile: keyof typeof PROFILES = 'restrained',
): Variants => {
  const p = PROFILES[profile]
  return {
    hidden: { opacity: 0, scale: 0.95 },
    visible: {
      opacity: 1,
      scale: 1,
      transition: { duration: p.duration, ease: p.ease as unknown as [number, number, number, number] },
    },
  }
}

export const slideInLeft: Variants = {
  hidden: { opacity: 0, x: -30 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.5, ease: EASE as unknown as [number, number, number, number] },
  },
}

export const slideInRight: Variants = {
  hidden: { opacity: 0, x: 30 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.5, ease: EASE as unknown as [number, number, number, number] },
  },
}

// ─── Hover presets ────────────────────────────────────────────

export const glassHover = {
  whileHover: {
    y: -2,
    transition: { duration: 0.25 },
  },
}

export const buttonHover = {
  whileHover: { scale: 1.02 },
  whileTap: { scale: 0.98 },
}
