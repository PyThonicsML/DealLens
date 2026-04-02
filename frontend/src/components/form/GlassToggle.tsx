export function GlassToggle({
    label,
    checked,
    onChange,
    labelColor = '#1A1A1A',
}: {
    label: string
    checked: boolean
    onChange: (checked: boolean) => void
    labelColor?: string
}) {
    return (
        <div className="flex items-center justify-between">
            {label && (
                <span
                    className="text-sm font-medium"
                    style={{ color: labelColor }}
                >
                    {label}
                </span>
            )}
            <button
                type="button"
                role="switch"
                aria-checked={checked}
                onClick={() => onChange(!checked)}
                className="relative inline-flex items-center w-11 h-6 rounded-full transition-all duration-300 cursor-pointer"
                style={{
                    background: checked ? 'rgba(200,169,96,0.6)' : '#E5E2DC',
                    boxShadow: checked ? '0 0 12px rgba(200,169,96,0.3)' : 'none',
                }}
            >
                <span
                    className="absolute top-[2px] w-5 h-5 rounded-full bg-white transition-transform duration-300"
                    style={{ transform: checked ? 'translateX(22px)' : 'translateX(2px)' }}
                />
            </button>
        </div>
    )
}
