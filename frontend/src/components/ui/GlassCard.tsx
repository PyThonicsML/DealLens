'use client'

import { motion } from 'framer-motion'
import { type ReactNode } from 'react'
import { fadeInUp, scaleIn, type PROFILES } from '@/lib/motion'

const GOLD = 'rgba(200,169,96,'

interface GlassCardProps {
  children: ReactNode
  className?: string
  variant?: 'fadeUp' | 'scaleIn'
  profile?: keyof typeof PROFILES
  hover?: boolean
  gradientBorder?: boolean
  padding?: string
}

export function GlassCard({
  children,
  className = '',
  variant = 'fadeUp',
  profile = 'restrained',
  hover = true,
  gradientBorder = false,
  padding = 'p-6',
}: GlassCardProps) {
  const variants = variant === 'scaleIn' ? scaleIn(profile) : fadeInUp(profile)

  return (
    <motion.div
      variants={variants}
      className={`
        relative overflow-hidden rounded-xl ${padding}
        border border-[rgba(255,255,255,0.06)]
        transition-all duration-300
        ${hover ? 'hover:border-[rgba(255,255,255,0.12)] hover:-translate-y-0.5' : ''}
        ${className}
      `}
      style={{
        background: 'rgba(255,255,255,0.03)',
        backdropFilter: 'blur(12px)',
        WebkitBackdropFilter: 'blur(12px)',
      }}
      whileHover={
        hover
          ? {
              boxShadow: `0 0 20px ${GOLD}0.1), 0 8px 32px rgba(0,0,0,0.3)`,
            }
          : undefined
      }
    >
      {/* Gradient border glow (pattern 7) */}
      {gradientBorder && (
        <div
          className="absolute inset-0 rounded-xl pointer-events-none opacity-40 transition-opacity duration-300 group-hover:opacity-100"
          style={{
            padding: '1px',
            background: `linear-gradient(135deg, ${GOLD}0.3), transparent 40%, transparent 60%, ${GOLD}0.3))`,
            WebkitMask:
              'linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)',
            WebkitMaskComposite: 'xor',
            maskComposite: 'exclude',
          }}
        />
      )}
      {/* Top edge glow line */}
      <div
        className="absolute top-0 left-[10%] right-[10%] h-px pointer-events-none"
        style={{
          background: `linear-gradient(90deg, transparent, ${GOLD}0.2), transparent)`,
        }}
      />
      {children}
    </motion.div>
  )
}
