import { GOLD } from '@/lib/motion'

export function ProgressDots({
    activeSection,
    total,
    sectionNames,
    inactiveDotColor = '#E5E2DC',
    tooltipShadow = false,
}: {
    activeSection: number
    total: number
    sectionNames: string[]
    inactiveDotColor?: string
    tooltipShadow?: boolean
}) {
    return (
        <div className="fixed right-6 top-1/2 -translate-y-1/2 z-30 hidden lg:flex flex-col gap-2.5">
            {Array.from({ length: total }).map((_, i) => {
                const isActive = i + 1 === activeSection
                const isPast = i + 1 < activeSection
                return (
                    <div key={i} className="relative group flex items-center justify-end">
                        <div
                            className="absolute right-5 opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none whitespace-nowrap px-2 py-1 rounded text-[10px] font-body"
                            style={{
                                background: '#FFFFFF',
                                border: '1px solid #E5E2DC',
                                ...(tooltipShadow ? { boxShadow: '0 2px 8px rgba(0,0,0,0.1)' } : {}),
                                color: isActive ? '#c8a960' : '#6B6B6B',
                            }}
                        >
                            {sectionNames[i] || `Section ${i + 1}`}
                        </div>
                        <div
                            className="w-2 h-2 rounded-full transition-all duration-300 cursor-pointer"
                            style={{
                                background: isActive
                                    ? '#c8a960'
                                    : isPast
                                    ? `${GOLD}0.5)`
                                    : inactiveDotColor,
                                boxShadow: isActive
                                    ? `0 0 8px ${GOLD}0.5)`
                                    : 'none',
                                transform: isActive ? 'scale(1.5)' : 'scale(1)',
                            }}
                        />
                    </div>
                )
            })}
        </div>
    )
}
