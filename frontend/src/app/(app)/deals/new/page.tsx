'use client'

import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import { staggerContainer, fadeInUp, scaleIn, EASE, GOLD } from '@/lib/motion'
import { GoldDivider } from '@/components/ui/GoldDivider'

// ─── Deal type definitions ───────────────────────────────────
const DEAL_TYPES = [
  {
    id: 'ground_up',
    title: 'Ground-Up Development',
    description: 'Full lifecycle from land acquisition through construction to stabilization and exit.',
    icon: BuildingIcon,
    comingSoon: false,
  },
  {
    id: 'refinance',
    title: 'Stabilized Refinance',
    description: 'Refinance analysis for stabilized properties with existing rent rolls.',
    icon: KeyIcon,
    comingSoon: false,
  },
  {
    id: 'value_add',
    title: 'Value-Add',
    description: 'Acquire and renovate existing properties to increase NOI and property value.',
    icon: WrenchIcon,
    comingSoon: false,
  },
  {
    id: 'acquisition',
    title: 'Acquisition',
    description: 'Stabilized property acquisition with hold period analysis and exit modeling.',
    icon: HandshakeIcon,
    comingSoon: false,
  },
  {
    id: 'fix_flip',
    title: 'Fix & Flip',
    description: 'Buy, renovate, and sell residential properties for short-term profit.',
    icon: HammerIcon,
    comingSoon: false,
  },
] as const

// ─── SVG Icons with pathLength draw animation ───────────────
function BuildingIcon({ hovered }: { hovered: boolean }) {
  const stroke = `${GOLD}${hovered ? '0.8)' : '0.4)'}`
  return (
    <svg viewBox="0 0 48 48" className="w-12 h-12" fill="none">
      {/* Foundation */}
      <motion.line
        x1="8" y1="40" x2="40" y2="40"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.6 }}
        transition={{ duration: 0.4 }}
      />
      {/* Left wall */}
      <motion.line
        x1="12" y1="40" x2="12" y2="12"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.5 }}
        transition={{ duration: 0.5, delay: 0.1 }}
      />
      {/* Right wall */}
      <motion.line
        x1="36" y1="40" x2="36" y2="12"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.5 }}
        transition={{ duration: 0.5, delay: 0.15 }}
      />
      {/* Roof */}
      <motion.path
        d="M 8 12 L 24 4 L 40 12"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.3 }}
        transition={{ duration: 0.4, delay: 0.2 }}
      />
      {/* Floors */}
      {[20, 28, 34].map((y, i) => (
        <motion.line
          key={y}
          x1="12" y1={y} x2="36" y2={y}
          stroke={`${GOLD}${hovered ? '0.4)' : '0.2)'}`}
          strokeWidth="0.5"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: hovered ? 1 : 0 }}
          transition={{ duration: 0.3, delay: 0.3 + i * 0.08 }}
        />
      ))}
      {/* Windows */}
      {hovered && [
        { x: 17, y: 14 }, { x: 25, y: 14 },
        { x: 17, y: 22 }, { x: 25, y: 22 },
        { x: 17, y: 30 }, { x: 25, y: 30 },
      ].map((w, i) => (
        <motion.rect
          key={i}
          x={w.x} y={w.y} width="5" height="4" rx="0.5"
          fill={`${GOLD}0.15)`}
          stroke={`${GOLD}0.3)`} strokeWidth="0.5"
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.2, delay: 0.4 + i * 0.05 }}
        />
      ))}
    </svg>
  )
}

function KeyIcon({ hovered }: { hovered: boolean }) {
  const stroke = `${GOLD}${hovered ? '0.8)' : '0.4)'}`
  return (
    <svg viewBox="0 0 48 48" className="w-12 h-12" fill="none">
      {/* Key ring */}
      <motion.circle
        cx="18" cy="18" r="8"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.6 }}
        transition={{ duration: 0.5 }}
      />
      <motion.circle
        cx="18" cy="18" r="3"
        stroke={`${GOLD}${hovered ? '0.5)' : '0.25)'}`} strokeWidth="1"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.4 }}
        transition={{ duration: 0.4, delay: 0.1 }}
      />
      {/* Key shaft */}
      <motion.line
        x1="24" y1="24" x2="40" y2="40"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.5 }}
        transition={{ duration: 0.4, delay: 0.2 }}
      />
      {/* Key teeth */}
      {hovered && (
        <>
          <motion.line
            x1="32" y1="32" x2="36" y2="28"
            stroke={`${GOLD}0.6)`} strokeWidth="1"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: 0.2, delay: 0.4 }}
          />
          <motion.line
            x1="36" y1="36" x2="40" y2="32"
            stroke={`${GOLD}0.6)`} strokeWidth="1"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: 0.2, delay: 0.45 }}
          />
        </>
      )}
    </svg>
  )
}

function WrenchIcon({ hovered }: { hovered: boolean }) {
  const stroke = `${GOLD}${hovered ? '0.8)' : '0.4)'}`
  return (
    <svg viewBox="0 0 48 48" className="w-12 h-12" fill="none">
      <motion.path
        d="M 34 8 C 30 8, 26 12, 26 16 C 26 18, 27 20, 28 21 L 14 35 C 12 37, 12 40, 14 42 C 16 44, 19 44, 21 42 L 35 28 C 36 29, 38 30, 40 30 C 44 30, 48 26, 48 22"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.5 }}
        transition={{ duration: 0.6 }}
      />
    </svg>
  )
}

function HandshakeIcon({ hovered }: { hovered: boolean }) {
  const stroke = `${GOLD}${hovered ? '0.8)' : '0.4)'}`
  return (
    <svg viewBox="0 0 48 48" className="w-12 h-12" fill="none">
      <motion.path
        d="M 6 28 L 14 20 L 22 20 L 28 14 L 36 14 L 42 20"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.5 }}
        transition={{ duration: 0.5 }}
      />
      <motion.path
        d="M 14 20 L 24 30 L 34 20"
        stroke={`${GOLD}${hovered ? '0.5)' : '0.25)'}`} strokeWidth="1"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.3 }}
        transition={{ duration: 0.4, delay: 0.2 }}
      />
    </svg>
  )
}

function HammerIcon({ hovered }: { hovered: boolean }) {
  const stroke = `${GOLD}${hovered ? '0.8)' : '0.4)'}`
  return (
    <svg viewBox="0 0 48 48" className="w-12 h-12" fill="none">
      {/* Hammer head */}
      <motion.rect
        x="18" y="6" width="20" height="10" rx="2"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.5 }}
        transition={{ duration: 0.5 }}
      />
      {/* Handle */}
      <motion.line
        x1="24" y1="16" x2="24" y2="42"
        stroke={stroke} strokeWidth="1.5"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: hovered ? 1 : 0.5 }}
        transition={{ duration: 0.4, delay: 0.15 }}
      />
      {/* Claw notch */}
      {hovered && (
        <motion.path
          d="M 18 6 L 14 2 M 18 10 L 14 14"
          stroke={`${GOLD}0.6)`} strokeWidth="1" strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: 0.3, delay: 0.3 }}
        />
      )}
    </svg>
  )
}

// ─── Gold Corner Brackets ────────────────────────────────────
function GoldCorners({ visible }: { visible: boolean }) {
  const size = 14
  const stroke = `${GOLD}0.5)`
  return (
    <div className="absolute inset-0 pointer-events-none transition-opacity duration-500" style={{ opacity: visible ? 1 : 0 }}>
      {/* Top-left */}
      <svg className="absolute top-3 left-3" width={size} height={size} viewBox={`0 0 ${size} ${size}`} fill="none">
        <path d={`M0 ${size} V1 Q1 0 2 0 H${size}`} stroke={stroke} strokeWidth="1.5" />
      </svg>
      {/* Top-right */}
      <svg className="absolute top-3 right-3" width={size} height={size} viewBox={`0 0 ${size} ${size}`} fill="none">
        <path d={`M0 0 H${size - 2} Q${size - 1} 0 ${size} 1 V${size}`} stroke={stroke} strokeWidth="1.5" style={{ transform: 'translateX(-0.5px)' }} />
      </svg>
      {/* Bottom-left */}
      <svg className="absolute bottom-3 left-3" width={size} height={size} viewBox={`0 0 ${size} ${size}`} fill="none">
        <path d={`M0 0 V${size - 2} Q0 ${size - 1} 2 ${size} H${size}`} stroke={stroke} strokeWidth="1.5" style={{ transform: 'translateY(-0.5px)' }} />
      </svg>
      {/* Bottom-right */}
      <svg className="absolute bottom-3 right-3" width={size} height={size} viewBox={`0 0 ${size} ${size}`} fill="none">
        <path d={`M${size} 0 V${size - 2} Q${size} ${size - 1} ${size - 2} ${size} H0`} stroke={stroke} strokeWidth="1.5" style={{ transform: 'translate(-0.5px, -0.5px)' }} />
      </svg>
    </div>
  )
}

// ─── Deal Type Card ──────────────────────────────────────────
function DealTypeCard({
  type,
  index,
  onClick,
}: {
  type: (typeof DEAL_TYPES)[number]
  index: number
  onClick: () => void
}) {
  const [hovered, setHovered] = useState(false)
  const Icon = type.icon
  const isActive = !type.comingSoon

  return (
    <motion.button
      variants={scaleIn('expressive')}
      onClick={onClick}
      disabled={type.comingSoon}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className={`
        group relative text-left overflow-hidden rounded-2xl
        border transition-all duration-500
        ${type.comingSoon
          ? 'opacity-40 cursor-not-allowed border-[#E5E2DC]'
          : 'border-[#E5E2DC] cursor-pointer'
        }
      `}
      style={{
        background: '#FFFFFF',
        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
      }}
      whileHover={
        type.comingSoon
          ? undefined
          : {
              y: -6,
              boxShadow: '0 4px 12px rgba(0,0,0,0.08), 0 16px 40px rgba(0,0,0,0.06)',
            }
      }
      whileTap={type.comingSoon ? undefined : { scale: 0.97 }}
    >
      {/* Inner padding wrapper — keeps content away from corner brackets */}
      <div className="relative z-10 p-8 pb-10">
        {/* Icon container */}
        <div className="mb-6 relative">
          <div
            className="w-16 h-16 rounded-xl flex items-center justify-center transition-all duration-500"
            style={{
              background: hovered && isActive
                ? `linear-gradient(135deg, ${GOLD}0.1), ${GOLD}0.04))`
                : '#F8F7F4',
              border: `1px solid ${hovered && isActive ? `${GOLD}0.25)` : '#E5E2DC'}`,
            }}
          >
            <Icon hovered={hovered && isActive} />
          </div>
        </div>

        {/* Title */}
        <h3
          className="font-display text-xl mb-2 transition-colors duration-300"
          style={{
            color: hovered && isActive ? '#c8a960' : '#1A1A1A',
          }}
        >
          {type.title}
        </h3>

        {/* Description */}
        <p
          className="text-sm font-body leading-relaxed max-w-[280px]"
          style={{ color: '#6B6B6B' }}
        >
          {type.description}
        </p>
      </div>

      {/* Gold corner brackets — appear on hover */}
      <GoldCorners visible={hovered && isActive} />

      {/* Coming Soon badge */}
      {type.comingSoon && (
        <div
          className="absolute top-5 right-5 text-[10px] uppercase tracking-[0.2em] font-body px-3 py-1.5 rounded-full"
          style={{
            color: '#999999',
            border: '1px solid #E5E2DC',
            background: '#F8F7F4',
          }}
        >
          Coming Soon
        </div>
      )}

      {/* Arrow indicator on hover */}
      {isActive && (
        <motion.div
          className="absolute bottom-6 right-6"
          initial={{ opacity: 0, x: -10 }}
          animate={{ opacity: hovered ? 0.7 : 0, x: hovered ? 0 : -10 }}
          transition={{ duration: 0.3, ease: EASE }}
          style={{ color: '#c8a960' }}
        >
          <svg width="22" height="22" viewBox="0 0 20 20" fill="none">
            <path
              d="M4 10h12m0 0l-4-4m4 4l-4 4"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </motion.div>
      )}
    </motion.button>
  )
}

// ─── Need useState import ────────────────────────────────────
import { useState } from 'react'

// ─── Page Component ──────────────────────────────────────────
export default function DealTypePicker() {
  const router = useRouter()

  const handleSelect = (typeId: string) => {
    router.push(`/deals/new/form?type=${typeId}`)
  }

  return (
    <div className="relative min-h-[calc(100vh-2rem)] flex flex-col items-center justify-center px-6 py-16">
      {/* Content */}
      <motion.div
        variants={staggerContainer(0.1, 0.2)}
        initial="hidden"
        animate="visible"
        className="relative z-10 w-full max-w-4xl"
      >
        {/* Header */}
        <motion.div variants={fadeInUp('expressive')} className="text-center mb-4">
          <h1
            className="font-display text-4xl md:text-5xl tracking-wide"
            style={{
              color: '#c8a960',
            }}
          >
            What are you building?
          </h1>
        </motion.div>

        <motion.div variants={fadeInUp('expressive')} className="text-center mb-3">
          <p
            className="text-sm tracking-[0.15em] uppercase font-body"
            style={{ color: '#999999' }}
          >
            Select your deal type to begin underwriting
          </p>
        </motion.div>

        <motion.div variants={fadeInUp('expressive')}>
          <GoldDivider width="120px" delay={0.4} className="mb-12" />
        </motion.div>

        {/* Deal type cards grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {DEAL_TYPES.map((type, index) => (
            <DealTypeCard
              key={type.id}
              type={type}
              index={index}
              onClick={() => handleSelect(type.id)}
            />
          ))}
        </div>

        {/* Bottom hint */}
        <motion.p
          variants={fadeInUp('expressive')}
          className="text-center mt-10 text-xs font-body"
          style={{ color: '#999999' }}
        >
          Each analysis type has its own tailored engine and output format.
        </motion.p>
      </motion.div>
    </div>
  )
}
