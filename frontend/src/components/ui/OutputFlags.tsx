'use client'

import { AlertTriangle } from 'lucide-react'

interface OutputFlag {
    name: string
    detail: string
}

export function OutputFlags({ flags }: { flags?: OutputFlag[] | null }) {
    if (!flags || flags.length === 0) return null

    return (
        <div
            className="rounded-lg border px-4 py-3 mt-4"
            style={{
                background: 'rgba(255,152,0,0.06)',
                borderColor: '#F9A825',
            }}
        >
            <div className="flex items-center gap-2 mb-2">
                <AlertTriangle size={14} style={{ color: '#F9A825' }} />
                <span className="text-[11px] font-mono font-medium" style={{ color: '#E65100' }}>
                    {flags.length} benchmark comparison{flags.length > 1 ? 's' : ''}
                </span>
            </div>
            <div className="space-y-1.5">
                {flags.map((f) => (
                    <div key={f.name} className="flex items-start gap-2">
                        <span className="text-[10px] mt-0.5" style={{ color: '#F9A825' }}>●</span>
                        <span className="text-[11px] font-body" style={{ color: '#6B6459' }}>
                            {f.detail}
                        </span>
                    </div>
                ))}
            </div>
        </div>
    )
}
