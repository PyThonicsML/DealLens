export function SubLabel({
    children,
    color = '#6B6B6B',
}: {
    children: React.ReactNode
    color?: string
}) {
    return (
        <div className="flex items-center gap-3 mt-2 mb-4">
            <div className="w-1 h-1 rounded-full" style={{ background: '#c8a960' }} />
            <h3
                className="text-xs font-medium uppercase tracking-wider"
                style={{ color }}
            >
                {children}
            </h3>
            <div
                className="flex-1 h-px"
                style={{ background: 'linear-gradient(90deg, #E5E2DC, transparent)' }}
            />
        </div>
    )
}
