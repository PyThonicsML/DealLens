'use client'

import { motion } from 'framer-motion'
import { fadeInUp } from '@/lib/motion'
import { GoldDivider } from './GoldDivider'

interface SectionHeaderProps {
  title: string
  subtitle?: string
  className?: string
  dividerWidth?: string
}

export function SectionHeader({
  title,
  subtitle,
  className = '',
  dividerWidth = '60px',
}: SectionHeaderProps) {
  return (
    <motion.div
      variants={fadeInUp('restrained')}
      className={`mb-6 ${className}`}
    >
      <h2
        className="font-display text-2xl tracking-wide"
        style={{ color: 'rgba(255,255,255,0.92)' }}
      >
        {title}
      </h2>
      {subtitle && (
        <p
          className="mt-1 text-sm font-body"
          style={{ color: 'rgba(255,255,255,0.45)' }}
        >
          {subtitle}
        </p>
      )}
      <GoldDivider
        className="mt-3 !mx-0"
        width={dividerWidth}
        delay={0.2}
      />
    </motion.div>
  )
}
