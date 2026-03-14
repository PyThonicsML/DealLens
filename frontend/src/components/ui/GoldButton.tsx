'use client'

import { motion } from 'framer-motion'
import { type ReactNode } from 'react'

const GOLD = 'rgba(200,169,96,'

interface GoldButtonProps {
  children: ReactNode
  onClick?: () => void
  type?: 'button' | 'submit'
  disabled?: boolean
  loading?: boolean
  variant?: 'primary' | 'ghost'
  className?: string
  size?: 'sm' | 'md' | 'lg'
}

export function GoldButton({
  children,
  onClick,
  type = 'button',
  disabled = false,
  loading = false,
  variant = 'primary',
  className = '',
  size = 'md',
}: GoldButtonProps) {
  const sizeClasses = {
    sm: 'px-4 py-2 text-sm',
    md: 'px-6 py-3 text-[15px]',
    lg: 'px-8 py-3.5 text-base',
  }

  if (variant === 'ghost') {
    return (
      <motion.button
        type={type}
        onClick={onClick}
        disabled={disabled || loading}
        className={`
          relative font-medium rounded-lg overflow-hidden
          border border-[rgba(255,255,255,0.1)]
          transition-all duration-300
          hover:border-[rgba(200,169,96,0.3)]
          disabled:opacity-40 disabled:pointer-events-none
          ${sizeClasses[size]} ${className}
        `}
        style={{
          color: '#c8a960',
          background: 'transparent',
        }}
        whileHover={{
          boxShadow: `0 0 20px ${GOLD}0.12)`,
        }}
        whileTap={{ scale: 0.98 }}
      >
        {loading ? <Spinner /> : children}
      </motion.button>
    )
  }

  return (
    <motion.button
      type={type}
      onClick={onClick}
      disabled={disabled || loading}
      className={`
        relative font-semibold rounded-lg overflow-hidden
        flex justify-center items-center tracking-wide
        disabled:opacity-40 disabled:pointer-events-none
        ${sizeClasses[size]} ${className}
      `}
      style={{
        background: 'linear-gradient(135deg, #c8a960 0%, #a88a3d 50%, #c8a960 100%)',
        color: '#09090b',
        boxShadow: `0 0 20px ${GOLD}0.2), 0 4px 15px rgba(0,0,0,0.3)`,
      }}
      whileHover={{
        scale: 1.02,
        boxShadow: `0 0 30px ${GOLD}0.35), 0 4px 20px rgba(0,0,0,0.4)`,
      }}
      whileTap={{ scale: 0.98 }}
    >
      {/* Shimmer sweep */}
      <motion.div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            'linear-gradient(105deg, transparent 40%, rgba(255,255,255,0.25) 50%, transparent 60%)',
        }}
        initial={{ x: '-100%' }}
        whileHover={{ x: '100%' }}
        transition={{ duration: 0.6, ease: 'easeInOut' }}
      />
      <span className="relative z-10">
        {loading ? <Spinner dark /> : children}
      </span>
    </motion.button>
  )
}

function Spinner({ dark = false }: { dark?: boolean }) {
  return (
    <svg
      className="animate-spin h-5 w-5"
      style={{ color: dark ? '#09090b' : '#c8a960' }}
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
      />
    </svg>
  )
}
