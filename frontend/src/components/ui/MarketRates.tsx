'use client'

import { useQuery } from '@tanstack/react-query'
import { TrendingUp } from 'lucide-react'
import { api } from '@/lib/api'

interface Rate {
    name: string
    series: string
    value: number | null
    date: string | null
}

function formatDate(dateStr: string): string {
    const d = new Date(dateStr + 'T00:00:00')
    return `${d.getMonth() + 1}/${d.getDate()}/${String(d.getFullYear()).slice(-2)}`
}

export function MarketRates() {
    const { data, isError } = useQuery({
        queryKey: ['marketRates'],
        queryFn: () => api.get('/api/v1/rates'),
        staleTime: 60 * 60 * 1000, // 1 hour client-side
        refetchOnWindowFocus: false,
    })

    const rates: Rate[] = data?.rates || []
    const updatedAt = data?.updated_at

    if (isError || (!data && !rates.length)) {
        return (
            <div
                className="mx-3 mb-3 rounded-lg border px-3 py-2.5"
                style={{ background: '#F8F7F4', borderColor: '#E8E0C8' }}
            >
                <p className="text-[10px] font-body" style={{ color: '#AAAAAA' }}>
                    Rates unavailable
                </p>
            </div>
        )
    }

    return (
        <div
            className="mx-3 mb-3 rounded-lg border px-3 py-3"
            style={{ background: '#F8F7F4', borderColor: '#E8E0C8' }}
        >
            {/* Title */}
            <div className="flex items-center gap-1.5 mb-2.5">
                <TrendingUp size={11} style={{ color: '#C8A960' }} />
                <span
                    className="text-[10px] font-body font-medium uppercase tracking-wider"
                    style={{ color: '#6B6459' }}
                >
                    Market Rates
                </span>
            </div>

            {/* Rates */}
            <div className="space-y-1.5">
                {rates.map((rate) => (
                    <div key={rate.series} className="flex items-center justify-between">
                        <span className="text-[11px] font-body" style={{ color: '#6B6459' }}>
                            {rate.name}
                        </span>
                        <span className="text-[12px] font-mono" style={{ color: '#2C2A25' }}>
                            {rate.value !== null ? `${rate.value.toFixed(2)}%` : '—'}
                        </span>
                    </div>
                ))}
            </div>

            {/* Footer */}
            <div className="mt-2.5 pt-2 border-t" style={{ borderColor: '#E8E0C8' }}>
                {updatedAt && (
                    <p className="text-[9px] font-body" style={{ color: '#AAAAAA' }}>
                        Updated {formatDate(updatedAt)}
                    </p>
                )}
                <p className="text-[9px] font-body" style={{ color: '#AAAAAA' }}>
                    Source: Federal Reserve (FRED)
                </p>
            </div>
        </div>
    )
}
