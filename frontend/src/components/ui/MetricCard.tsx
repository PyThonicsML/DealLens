'use client'

import { motion, useInView } from 'framer-motion'
import { useRef, useEffect, useState, useCallback } from 'react'
import { scaleIn } from '@/lib/motion'

const GOLD = 'rgba(200,169,96,'

interface MetricCardProps {
  label: string
  value: number
  prefix?: string
  suffix?: string
  decimals?: number
  duration?: number
  icon?: React.ReactNode
  profile?: 'restrained' | 'precise' | 'expressive'
  className?: string
}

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

export function MetricCard({
  label,
  value,
  prefix = '',
  suffix = '',
  decimals = 0,
  duration = 1200,
  icon,
  profile = 'restrained',
  className = '',
}: MetricCardProps) {
  const ref = useRef<HTMLDivElement>(null)
  const isInView = useInView(ref, { once: true, margin: '-50px' })
  const animatedValue = useCountUp(value, duration, decimals, isInView)

  const formatted =
    decimals > 0
      ? animatedValue.toFixed(decimals)
      : animatedValue.toLocaleString()

  return (
    <motion.div
      ref={ref}
      variants={scaleIn(profile)}
      initial="hidden"
      animate={isInView ? "visible" : "hidden"}
      className={`
        group relative overflow-hidden rounded-xl p-5
        border border-[#E5E2DC]
        transition-all duration-300
        hover:border-[#D5D2CC] hover:-translate-y-0.5
        ${className}
      `}
      style={{
        background: '#FFFFFF',
        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
      }}
      whileHover={{
        boxShadow: `0 0 24px ${GOLD}0.15), 0 8px 32px rgba(0,0,0,0.08)`,
      }}
    >
      {/* Top edge glow */}
      <div
        className="absolute top-0 left-[10%] right-[10%] h-px pointer-events-none"
        style={{
          background: `linear-gradient(90deg, transparent, ${GOLD}0.2), transparent)`,
        }}
      />
      {/* Gradient border glow on hover */}
      <div
        className="absolute inset-0 rounded-xl pointer-events-none opacity-0 group-hover:opacity-60 transition-opacity duration-300"
        style={{
          padding: '1px',
          background: `linear-gradient(135deg, ${GOLD}0.3), transparent 40%, transparent 60%, ${GOLD}0.3))`,
          WebkitMask:
            'linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)',
          WebkitMaskComposite: 'xor',
          maskComposite: 'exclude',
        }}
      />

      <div className="flex items-center justify-between mb-2">
        <span
          className="text-xs uppercase tracking-wider font-body"
          style={{ color: '#6B6B6B' }}
        >
          {label}
        </span>
        {icon && (
          <span style={{ color: '#8A8A8A' }}>{icon}</span>
        )}
      </div>
      <div
        className="font-mono text-2xl font-medium tracking-tight"
        style={{ color: '#1A1A1A' }}
      >
        {prefix}
        {formatted}
        {suffix}
      </div>
    </motion.div>
  )
}
