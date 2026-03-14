'use client'

import { motion } from 'framer-motion'
import { EASE } from '@/lib/motion'

interface GoldDividerProps {
  className?: string
  width?: string
  delay?: number
  animated?: boolean
}

export function GoldDivider({
  className = '',
  width = '50%',
  delay = 0,
  animated = true,
}: GoldDividerProps) {
  if (!animated) {
    return (
      <div
        className={`mx-auto h-px ${className}`}
        style={{
          width,
          background:
            'linear-gradient(90deg, transparent, rgba(200,169,96,0.5), transparent)',
        }}
      />
    )
  }

  return (
    <motion.div
      className={`mx-auto h-px ${className}`}
      style={{
        background:
          'linear-gradient(90deg, transparent, rgba(200,169,96,0.5), transparent)',
      }}
      initial={{ width: 0, opacity: 0 }}
      animate={{ width, opacity: 1 }}
      transition={{
        delay,
        duration: 0.6,
        ease: EASE as unknown as [number, number, number, number],
      }}
    />
  )
}
