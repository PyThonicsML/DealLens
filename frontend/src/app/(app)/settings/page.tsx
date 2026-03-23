'use client'

import { motion } from 'framer-motion'
import { fadeInUp, GOLD } from '@/lib/motion'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { Settings } from 'lucide-react'

export default function SettingsPage() {
    return (
        <motion.div
            variants={fadeInUp('restrained')}
            initial="hidden"
            animate="visible"
            className="flex flex-col gap-8 pb-12"
        >
            <div>
                <p
                    className="text-[11px] uppercase tracking-[0.2em] font-body mb-2"
                    style={{ color: 'rgba(255,255,255,0.3)' }}
                >
                    Account
                </p>
                <h1
                    className="font-display text-4xl tracking-wide"
                    style={{
                        color: '#c8a960',
                        textShadow: `0 0 40px ${GOLD}0.15)`,
                    }}
                >
                    Settings
                </h1>
                <GoldDivider width="60px" delay={0.3} className="mt-3 !mx-0" />
            </div>

            <div
                className="flex flex-col items-center justify-center p-16 rounded-2xl border"
                style={{
                    background: 'rgba(255,255,255,0.02)',
                    borderColor: 'rgba(255,255,255,0.06)',
                    backdropFilter: 'blur(12px)',
                }}
            >
                <Settings
                    size={48}
                    className="mb-4"
                    style={{ color: 'rgba(255,255,255,0.15)' }}
                />
                <h2
                    className="font-display text-xl mb-2"
                    style={{ color: 'rgba(255,255,255,0.7)' }}
                >
                    Coming Soon
                </h2>
                <p
                    className="font-body text-sm text-center max-w-md"
                    style={{ color: 'rgba(255,255,255,0.35)' }}
                >
                    Account settings, notification preferences, and team management will be available here.
                </p>
            </div>
        </motion.div>
    )
}
