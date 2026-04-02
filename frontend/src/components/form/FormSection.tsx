'use client'

import { useRef, useEffect } from 'react'
import { motion, useInView } from 'framer-motion'
import { fadeInUp, GOLD } from '@/lib/motion'

const sectionVariants = fadeInUp('precise')

/**
 * Badge variant controls the number circle styling:
 * - 'solid-sm': 30px solid gold background, white text (page.tsx / ground-up)
 * - 'solid': 32px solid gold background, white text (fix-flip-form.tsx)
 * - 'glass': 32px translucent gold with border + glow (refinance + acquisition)
 */
type BadgeVariant = 'solid-sm' | 'solid' | 'glass'

/**
 * Error intensity controls opacity values for error states:
 * - 'high': stronger borders/shadows (page.tsx / ground-up)
 * - 'low': subtler error styling (refinance, fix-flip, acquisition)
 */
type ErrorIntensity = 'high' | 'low'

export function FormSection({
    number,
    title,
    children,
    onVisible,
    errorCount = 0,
    badgeVariant = 'glass',
    errorIntensity = 'low',
}: {
    number: number
    title: string
    children: React.ReactNode
    onVisible?: (n: number) => void
    errorCount?: number
    badgeVariant?: BadgeVariant
    errorIntensity?: ErrorIntensity
}) {
    const ref = useRef<HTMLDivElement>(null)
    const isInView = useInView(ref, { once: false, amount: 0.3 })
    const hasErrors = errorCount > 0

    useEffect(() => {
        if (isInView && onVisible) {
            onVisible(number)
        }
    }, [isInView, number, onVisible])

    const isHigh = errorIntensity === 'high'

    return (
        <motion.section
            ref={ref}
            id={`form-section-${number}`}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.1 }}
            variants={sectionVariants}
            className="relative overflow-hidden rounded-xl border p-6 mb-6 transition-all duration-300"
            style={{
                background: hasErrors ? 'rgba(198,40,40,0.03)' : '#FFFFFF',
                borderColor: hasErrors ? (isHigh ? 'rgba(198,40,40,0.25)' : 'rgba(198,40,40,0.15)') : '#E5E2DC',
                boxShadow: hasErrors ? (isHigh ? '0 0 20px rgba(198,40,40,0.08)' : '0 0 20px rgba(198,40,40,0.06)') : '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                borderRadius: 12,
            }}
        >
            <div
                className="absolute top-0 left-0 right-0 h-px pointer-events-none"
                style={{
                    background: hasErrors
                        ? `linear-gradient(90deg, transparent 10%, rgba(198,40,40,${isHigh ? '0.4' : '0.3'}), transparent 90%)`
                        : isHigh
                            ? 'linear-gradient(90deg, transparent 10%, rgba(200,169,96,0.2), transparent 90%)'
                            : `linear-gradient(90deg, transparent 10%, ${GOLD}0.25), transparent 90%)`,
                }}
            />
            <div className="flex items-center gap-3 mb-6">
                {badgeVariant === 'solid-sm' ? (
                    <div
                        className="rounded-full flex items-center justify-center text-sm font-mono font-medium shrink-0"
                        style={{
                            width: 30,
                            height: 30,
                            background: hasErrors ? 'rgba(198,40,40,0.12)' : '#C8A960',
                            color: hasErrors ? '#C62828' : '#FFFFFF',
                        }}
                    >
                        {number}
                    </div>
                ) : badgeVariant === 'solid' ? (
                    <div
                        className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-mono font-medium shrink-0"
                        style={{
                            background: hasErrors ? 'rgba(198,40,40,0.1)' : '#C8A960',
                            color: hasErrors ? '#C62828' : '#FFFFFF',
                        }}
                    >
                        {number}
                    </div>
                ) : (
                    <div
                        className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-mono font-medium shrink-0"
                        style={{
                            background: hasErrors ? 'rgba(198,40,40,0.1)' : `${GOLD}0.1)`,
                            color: hasErrors ? '#C62828' : '#c8a960',
                            border: `1px solid ${hasErrors ? 'rgba(198,40,40,0.2)' : `${GOLD}0.2)`}`,
                            boxShadow: hasErrors ? '0 0 12px rgba(198,40,40,0.1)' : `0 0 12px ${GOLD}0.1)`,
                        }}
                    >
                        {number}
                    </div>
                )}
                <h2
                    className="font-display text-xl tracking-wide"
                    style={{ color: '#1A1A1A' }}
                >
                    {title}
                </h2>
                {hasErrors && (
                    <span
                        className="text-[10px] font-mono px-2 py-0.5 rounded-full"
                        style={{
                            background: isHigh ? 'rgba(198,40,40,0.12)' : 'rgba(198,40,40,0.08)',
                            color: '#C62828',
                            border: `1px solid ${isHigh ? 'rgba(198,40,40,0.2)' : 'rgba(198,40,40,0.15)'}`,
                        }}
                    >
                        {errorCount} {errorCount === 1 ? 'issue' : 'issues'}
                    </span>
                )}
            </div>
            {children}
        </motion.section>
    )
}
