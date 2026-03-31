'use client'

import { CheckCircle2, AlertTriangle } from 'lucide-react'

interface CrossValidation {
    passed: boolean
    checks: { name: string; passed: boolean; detail: string }[]
}

export function MathVerified({ crossValidation }: { crossValidation?: CrossValidation | null }) {
    if (!crossValidation) return null

    const { passed, checks } = crossValidation

    if (passed) {
        return (
            <span className="group relative inline-flex items-center">
                <span
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-mono cursor-default"
                    style={{
                        background: 'rgba(46,125,50,0.08)',
                        color: '#2E7D32',
                    }}
                >
                    <CheckCircle2 size={12} />
                    Math verified
                </span>
                {/* Tooltip — appears on hover */}
                <span
                    className="pointer-events-none absolute left-0 top-full mt-2 z-50 rounded-lg border p-3 shadow-lg opacity-0 group-hover:opacity-100 transition-opacity duration-150"
                    style={{ background: '#FFFFFF', borderColor: '#E8E0C8', minWidth: 300 }}
                >
                    <span className="block text-[10px] font-body font-medium mb-2" style={{ color: '#6B6B6B' }}>
                        All accounting identity checks passed
                    </span>
                    {checks.map((c) => (
                        <span key={c.name} className="flex items-start gap-2 mb-1.5 last:mb-0">
                            <CheckCircle2 size={11} className="shrink-0 mt-0.5" style={{ color: '#2E7D32' }} />
                            <span className="text-[10px] font-body" style={{ color: '#6B6B6B' }}>
                                {c.detail}
                            </span>
                        </span>
                    ))}
                </span>
            </span>
        )
    }

    const failedChecks = checks.filter(c => !c.passed)
    return (
        <span
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-mono cursor-default"
            style={{
                background: 'rgba(198,40,40,0.08)',
                color: '#C62828',
            }}
        >
            <AlertTriangle size={12} />
            Verification failed
        </span>
    )
}
