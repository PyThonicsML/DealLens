'use client'

import { useState } from 'react'
import { ChevronDown, ChevronRight, Settings2, Plus, X } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'

export interface WaterfallTierValue {
    irr_hurdle: number
    gp_promote_pct: number
}

export interface ModelSettingsValues {
    debt_sizing_method: string
    waterfall_structure: string
    exit_valuation: string
    exit_price_per_unit: number | null
    exit_price_per_sf: number | null
    construction_draws: string
    rent_growth_model: string
    hold_period_months: number
    waterfall_mode: string
    waterfall_tiers: WaterfallTierValue[] | null
    gp_catchup: boolean
    gp_equity_share: number | null
    lp_equity_share: number | null
    residual_gp_promote_pct: number
}

const DEFAULT_TIERS: WaterfallTierValue[] = [
    { irr_hurdle: 8, gp_promote_pct: 0 },
    { irr_hurdle: 12, gp_promote_pct: 20 },
    { irr_hurdle: 18, gp_promote_pct: 40 },
]

export const MODEL_SETTINGS_DEFAULTS: ModelSettingsValues = {
    debt_sizing_method: 'dscr',
    waterfall_structure: 'two_tier',
    exit_valuation: 'cap_rate',
    exit_price_per_unit: null,
    exit_price_per_sf: null,
    construction_draws: 's_curve',
    rent_growth_model: 'blended',
    hold_period_months: 120,
    waterfall_mode: 'simple',
    waterfall_tiers: null,
    gp_catchup: false,
    gp_equity_share: null,
    lp_equity_share: null,
    residual_gp_promote_pct: 50,
}

// Which settings apply to which deal type
const APPLICABLE: Record<string, Set<string>> = {
    ground_up: new Set(['debt_sizing_method', 'waterfall_structure', 'exit_valuation', 'construction_draws', 'rent_growth_model', 'hold_period_months']),
    value_add: new Set(['debt_sizing_method', 'waterfall_structure', 'exit_valuation', 'rent_growth_model', 'hold_period_months']),
    refinance: new Set(['debt_sizing_method', 'waterfall_structure', 'rent_growth_model', 'hold_period_months']),
    acquisition: new Set(['debt_sizing_method', 'waterfall_structure', 'exit_valuation', 'rent_growth_model', 'hold_period_months']),
    fix_flip: new Set(['debt_sizing_method', 'waterfall_structure', 'construction_draws']),
    fix_and_flip: new Set(['debt_sizing_method', 'waterfall_structure', 'construction_draws']),
}

interface DropdownConfig {
    key: keyof ModelSettingsValues
    label: string
    hint: string
    options: { value: string; label: string }[]
}

const ALL_DROPDOWNS: DropdownConfig[] = [
    {
        key: 'debt_sizing_method',
        label: 'Debt Sizing Method',
        hint: 'How the max loan amount is calculated',
        options: [
            { value: 'dscr', label: 'DSCR-constrained' },
            { value: 'ltv', label: 'LTV-only' },
            { value: 'min_both', label: 'Min of DSCR and LTV' },
        ],
    },
    {
        key: 'waterfall_structure',
        label: 'Waterfall Structure',
        hint: 'How profits are split between GP and LP',
        options: [
            { value: 'two_tier', label: '2-tier with pref return + promote' },
            { value: 'one_tier', label: '1-tier straight split' },
            { value: 'three_tier', label: '3-tier dual hurdle' },
            { value: 'multi_tier', label: 'N-tier IRR-based' },
        ],
    },
    {
        key: 'exit_valuation',
        label: 'Exit Valuation',
        hint: 'How the property sale price is determined at exit',
        options: [
            { value: 'cap_rate', label: 'Cap rate reversion' },
            { value: 'price_per_unit', label: 'Price per unit' },
            { value: 'price_per_sf', label: 'Price per SF' },
        ],
    },
    {
        key: 'construction_draws',
        label: 'Construction Draws',
        hint: 'How construction costs are drawn over the build period',
        options: [
            { value: 's_curve', label: 'S-Curve (sigmoid)' },
            { value: 'straight_line', label: 'Straight-line' },
        ],
    },
    {
        key: 'rent_growth_model',
        label: 'Rent Growth Model',
        hint: 'How rent increases are projected over the hold period',
        options: [
            { value: 'blended', label: 'Blended annual rate' },
            { value: 'per_unit', label: 'Per-unit schedule' },
        ],
    },
]

const HOLD_OPTIONS = [
    { value: 60, label: '60 months (5 years)' },
    { value: 84, label: '84 months (7 years)' },
    { value: 120, label: '120 months (10 years)' },
    { value: 180, label: '180 months (15 years)' },
    { value: 0, label: 'Custom' },
]

const inputStyle = {
    borderColor: '#E5E2DC',
    color: '#1A1A1A',
}

const selectStyle = {
    ...inputStyle,
    backgroundImage: `url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b6b6b' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e")`,
    backgroundPosition: 'right 8px center',
    backgroundRepeat: 'no-repeat' as const,
    backgroundSize: '20px',
    paddingRight: '32px',
}

interface ModelSettingsSectionProps {
    dealType: string
    values: ModelSettingsValues
    onChange: (values: ModelSettingsValues) => void
    onVisible?: (n: number) => void
}

export function ModelSettingsSection({ dealType, values, onChange, onVisible }: ModelSettingsSectionProps) {
    const [expanded, setExpanded] = useState(false)
    const [customHold, setCustomHold] = useState(false)
    const applicable = APPLICABLE[dealType] || APPLICABLE.ground_up

    const update = (key: keyof ModelSettingsValues, val: any) => {
        const next = { ...values, [key]: val }

        // Sync waterfall_mode from waterfall_structure
        if (key === 'waterfall_structure') {
            if (val === 'multi_tier') {
                next.waterfall_mode = 'multi_tier'
                if (!next.waterfall_tiers || next.waterfall_tiers.length === 0) {
                    next.waterfall_tiers = [...DEFAULT_TIERS]
                }
                if (next.gp_equity_share === null) next.gp_equity_share = 10
                if (next.lp_equity_share === null) next.lp_equity_share = 90
            } else {
                next.waterfall_mode = 'simple'
            }
        }

        onChange(next)
    }

    const tiers = values.waterfall_tiers || DEFAULT_TIERS
    const isMultiTier = values.waterfall_structure === 'multi_tier'

    const updateTier = (idx: number, field: 'irr_hurdle' | 'gp_promote_pct', val: number) => {
        const newTiers = [...tiers]
        newTiers[idx] = { ...newTiers[idx], [field]: val }
        onChange({ ...values, waterfall_tiers: newTiers })
    }

    const addTier = () => {
        if (tiers.length >= 6) return
        const lastHurdle = tiers[tiers.length - 1]?.irr_hurdle || 18
        const newTiers = [...tiers, { irr_hurdle: lastHurdle + 5, gp_promote_pct: 50 }]
        onChange({ ...values, waterfall_tiers: newTiers })
    }

    const removeTier = (idx: number) => {
        if (tiers.length <= 2) return
        const newTiers = tiers.filter((_, i) => i !== idx)
        onChange({ ...values, waterfall_tiers: newTiers })
    }

    const isDefault = (
        values.debt_sizing_method === 'dscr' &&
        values.waterfall_structure === 'two_tier' &&
        values.exit_valuation === 'cap_rate' &&
        values.construction_draws === 's_curve' &&
        values.rent_growth_model === 'blended' &&
        values.hold_period_months === 120
    )

    return (
        <motion.section
            id="form-section-1"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: '-80px' }}
            transition={{ duration: 0.4 }}
            onViewportEnter={() => onVisible?.(1)}
            className="rounded-2xl border overflow-hidden"
            style={{
                background: '#FFFFFF',
                borderColor: expanded ? '#E8E0C8' : '#EDEBE6',
                boxShadow: '0 1px 4px rgba(0,0,0,0.04)',
            }}
        >
            {/* Top gold line */}
            <div className="h-px" style={{ background: 'linear-gradient(90deg, #C8A960, rgba(200,169,96,0.2))' }} />

            {/* Header — always visible */}
            <button
                type="button"
                onClick={() => setExpanded(!expanded)}
                className="w-full flex items-center gap-3 px-6 py-4 transition-colors duration-150"
                style={{ background: expanded ? 'rgba(200,169,96,0.03)' : 'transparent' }}
            >
                <div
                    className="w-[30px] h-[30px] rounded-full flex items-center justify-center text-sm font-mono font-bold shrink-0"
                    style={{ background: '#C8A960', color: '#FFFFFF' }}
                >
                    1
                </div>
                <div className="flex items-center gap-2 flex-1 min-w-0">
                    <Settings2 size={16} style={{ color: '#C8A960' }} />
                    <h2 className="text-[15px] font-display tracking-wide" style={{ color: '#1A1A1A' }}>
                        Calculation Method
                    </h2>
                </div>
                {!expanded && (
                    <span className="text-[12px] font-body" style={{ color: isDefault ? '#AAAAAA' : '#C8A960' }}>
                        {isDefault ? 'Defaults applied. Skip this to use standard methodology.' : 'Custom methodology active'}
                    </span>
                )}
                {expanded ? (
                    <ChevronDown size={16} style={{ color: '#8A8A8A' }} />
                ) : (
                    <ChevronRight size={16} style={{ color: '#8A8A8A' }} />
                )}
            </button>

            {/* Expanded content */}
            <AnimatePresence>
                {expanded && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.25 }}
                        className="overflow-hidden"
                    >
                        <div className="px-6 pb-6 pt-2 space-y-5">
                            <p className="text-[12px] font-body" style={{ color: '#AAAAAA' }}>
                                Optional. Customize how the engine sizes debt, splits returns, and values the exit. If you skip this section, the engine uses industry-standard defaults.
                            </p>

                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                                {ALL_DROPDOWNS.filter(d => applicable.has(d.key)).map(dropdown => (
                                    <div key={dropdown.key} className={dropdown.key === 'waterfall_structure' && isMultiTier ? 'col-span-full' : ''}>
                                        <label className="block text-[12px] font-body font-medium mb-1.5" style={{ color: '#6B6B6B' }}>
                                            {dropdown.label}
                                        </label>
                                        <select
                                            value={values[dropdown.key] as string}
                                            onChange={(e) => update(dropdown.key, e.target.value)}
                                            className="w-full text-sm font-body px-3 py-2.5 rounded-lg border outline-none transition-colors duration-150 appearance-none bg-white"
                                            style={{
                                                ...selectStyle,
                                                maxWidth: dropdown.key === 'waterfall_structure' && isMultiTier ? '400px' : undefined,
                                            }}
                                        >
                                            {dropdown.options.map(opt => (
                                                <option key={opt.value} value={opt.value}>{opt.label}</option>
                                            ))}
                                        </select>
                                        <p className="text-[11px] font-body mt-1" style={{ color: '#AAAAAA' }}>
                                            {dropdown.hint}
                                        </p>

                                        {/* Conditional price inputs for exit valuation */}
                                        {dropdown.key === 'exit_valuation' && values.exit_valuation === 'price_per_unit' && (
                                            <input
                                                type="number"
                                                placeholder="Price per unit ($)"
                                                value={values.exit_price_per_unit || ''}
                                                onChange={(e) => update('exit_price_per_unit', e.target.value ? Number(e.target.value) : null)}
                                                className="w-full text-sm font-body px-3 py-2 rounded-lg border outline-none mt-2"
                                                style={inputStyle}
                                            />
                                        )}
                                        {dropdown.key === 'exit_valuation' && values.exit_valuation === 'price_per_sf' && (
                                            <input
                                                type="number"
                                                placeholder="Price per SF ($)"
                                                value={values.exit_price_per_sf || ''}
                                                onChange={(e) => update('exit_price_per_sf', e.target.value ? Number(e.target.value) : null)}
                                                className="w-full text-sm font-body px-3 py-2 rounded-lg border outline-none mt-2"
                                                style={inputStyle}
                                            />
                                        )}

                                        {/* N-Tier waterfall config panel */}
                                        {dropdown.key === 'waterfall_structure' && isMultiTier && (
                                            <motion.div
                                                initial={{ height: 0, opacity: 0 }}
                                                animate={{ height: 'auto', opacity: 1 }}
                                                transition={{ duration: 0.25 }}
                                                className="mt-4 rounded-xl border p-4 space-y-3"
                                                style={{ borderColor: '#E8E0C8', background: 'rgba(200,169,96,0.02)' }}
                                            >
                                                <div className="flex items-center gap-2 mb-2">
                                                    <span className="text-[12px] font-body font-medium" style={{ color: '#6B6B6B' }}>
                                                        IRR Hurdle Tiers
                                                    </span>
                                                    <div className="flex-1 h-px" style={{ background: '#E5E2DC' }} />
                                                </div>

                                                {/* Header row */}
                                                <div className="flex items-center gap-3 text-[10px] font-body uppercase tracking-wider" style={{ color: '#AAAAAA' }}>
                                                    <span className="w-6" />
                                                    <span className="flex-1">IRR Hurdle</span>
                                                    <span className="flex-1">GP Promote</span>
                                                    <span className="flex-1">LP Share</span>
                                                    <span className="w-6" />
                                                </div>

                                                {/* Tier rows */}
                                                {tiers.map((tier, idx) => {
                                                    const gpEq = (values.gp_equity_share || 10) / 100
                                                    const gpDist = (tier.gp_promote_pct / 100) + gpEq * (1 - tier.gp_promote_pct / 100)
                                                    const lpDist = 1 - gpDist

                                                    return (
                                                        <div key={idx} className="flex items-center gap-3">
                                                            <span
                                                                className="w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-mono font-bold shrink-0"
                                                                style={{ background: 'rgba(200,169,96,0.12)', color: '#C8A960' }}
                                                            >
                                                                {idx + 1}
                                                            </span>
                                                            <div className="flex-1 relative">
                                                                <input
                                                                    type="number"
                                                                    value={tier.irr_hurdle}
                                                                    onChange={(e) => updateTier(idx, 'irr_hurdle', Number(e.target.value) || 0)}
                                                                    className="w-full text-sm font-mono px-3 py-1.5 rounded-lg border outline-none text-right pr-8"
                                                                    style={inputStyle}
                                                                    step={0.5}
                                                                />
                                                                <span className="absolute right-3 top-1/2 -translate-y-1/2 text-[11px] font-body" style={{ color: '#AAAAAA' }}>%</span>
                                                            </div>
                                                            <div className="flex-1 relative">
                                                                <input
                                                                    type="number"
                                                                    value={tier.gp_promote_pct}
                                                                    onChange={(e) => updateTier(idx, 'gp_promote_pct', Number(e.target.value) || 0)}
                                                                    className="w-full text-sm font-mono px-3 py-1.5 rounded-lg border outline-none text-right pr-8"
                                                                    style={inputStyle}
                                                                    step={5}
                                                                />
                                                                <span className="absolute right-3 top-1/2 -translate-y-1/2 text-[11px] font-body" style={{ color: '#AAAAAA' }}>%</span>
                                                            </div>
                                                            <span className="flex-1 text-sm font-mono text-right" style={{ color: '#8A8A8A' }}>
                                                                {(lpDist * 100).toFixed(1)}%
                                                            </span>
                                                            <button
                                                                type="button"
                                                                onClick={() => removeTier(idx)}
                                                                disabled={tiers.length <= 2}
                                                                className="w-6 h-6 flex items-center justify-center rounded transition-colors duration-150"
                                                                style={{ color: tiers.length <= 2 ? '#E5E2DC' : '#8A8A8A' }}
                                                                onMouseEnter={(e) => { if (tiers.length > 2) (e.currentTarget as HTMLElement).style.color = '#C62828' }}
                                                                onMouseLeave={(e) => { if (tiers.length > 2) (e.currentTarget as HTMLElement).style.color = '#8A8A8A' }}
                                                            >
                                                                <X size={14} />
                                                            </button>
                                                        </div>
                                                    )
                                                })}

                                                {/* Residual row */}
                                                <div className="flex items-center gap-3 pt-1 border-t" style={{ borderColor: '#E8E0C8' }}>
                                                    <span className="w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-mono shrink-0" style={{ color: '#AAAAAA' }}>
                                                        R
                                                    </span>
                                                    <span className="flex-1 text-[12px] font-body italic" style={{ color: '#8A8A8A' }}>Above last hurdle</span>
                                                    <span className="flex-1 text-sm font-mono text-right" style={{ color: '#8A8A8A' }}>{values.residual_gp_promote_pct}% GP</span>
                                                    <span className="flex-1 text-sm font-mono text-right" style={{ color: '#8A8A8A' }}>{(100 - values.residual_gp_promote_pct).toFixed(0)}% LP</span>
                                                    <span className="w-6" />
                                                </div>

                                                {/* Add tier button */}
                                                {tiers.length < 6 && (
                                                    <button
                                                        type="button"
                                                        onClick={addTier}
                                                        className="flex items-center gap-1.5 text-[12px] font-body font-medium transition-colors duration-150"
                                                        style={{ color: '#C8A960' }}
                                                        onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.color = '#A88A3D' }}
                                                        onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.color = '#C8A960' }}
                                                    >
                                                        <Plus size={14} />
                                                        Add Tier
                                                    </button>
                                                )}

                                                {/* GP Catchup + Co-Invest */}
                                                <div className="flex flex-col gap-3 pt-3 border-t" style={{ borderColor: '#E8E0C8' }}>
                                                    <label className="flex items-center gap-2.5 cursor-pointer">
                                                        <input
                                                            type="checkbox"
                                                            checked={values.gp_catchup}
                                                            onChange={(e) => onChange({ ...values, gp_catchup: e.target.checked })}
                                                            className="w-4 h-4 rounded border accent-[#C8A960]"
                                                            style={{ borderColor: '#E5E2DC' }}
                                                        />
                                                        <span className="text-[13px] font-body" style={{ color: '#1A1A1A' }}>GP Catch-Up</span>
                                                        <span className="text-[11px] font-body" style={{ color: '#AAAAAA' }}>After LP pref, GP catches up to promote %</span>
                                                    </label>
                                                    <div className="flex items-center gap-4">
                                                        <div className="flex items-center gap-2">
                                                            <label className="text-[12px] font-body" style={{ color: '#6B6B6B' }}>GP Co-Invest</label>
                                                            <div className="relative">
                                                                <input
                                                                    type="number"
                                                                    value={values.gp_equity_share ?? 10}
                                                                    onChange={(e) => {
                                                                        const gp = Number(e.target.value) || 0
                                                                        onChange({ ...values, gp_equity_share: gp, lp_equity_share: 100 - gp })
                                                                    }}
                                                                    className="w-20 text-sm font-mono px-3 py-1.5 rounded-lg border outline-none text-right pr-7"
                                                                    style={inputStyle}
                                                                    min={1}
                                                                    max={50}
                                                                />
                                                                <span className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[11px] font-body" style={{ color: '#AAAAAA' }}>%</span>
                                                            </div>
                                                        </div>
                                                        <span className="text-[12px] font-body" style={{ color: '#AAAAAA' }}>
                                                            LP: {100 - (values.gp_equity_share ?? 10)}%
                                                        </span>
                                                    </div>
                                                </div>
                                            </motion.div>
                                        )}
                                    </div>
                                ))}

                                {/* Hold period — special handling */}
                                {applicable.has('hold_period_months') && (
                                    <div>
                                        <label className="block text-[12px] font-body font-medium mb-1.5" style={{ color: '#6B6B6B' }}>
                                            Hold Period
                                        </label>
                                        <select
                                            value={customHold ? 0 : values.hold_period_months}
                                            onChange={(e) => {
                                                const v = Number(e.target.value)
                                                if (v === 0) {
                                                    setCustomHold(true)
                                                } else {
                                                    setCustomHold(false)
                                                    update('hold_period_months', v)
                                                }
                                            }}
                                            className="w-full text-sm font-body px-3 py-2.5 rounded-lg border outline-none transition-colors duration-150 appearance-none bg-white"
                                            style={selectStyle}
                                        >
                                            {HOLD_OPTIONS.map(opt => (
                                                <option key={opt.value} value={opt.value}>{opt.label}</option>
                                            ))}
                                        </select>
                                        {customHold && (
                                            <input
                                                type="number"
                                                placeholder="Months"
                                                value={values.hold_period_months}
                                                onChange={(e) => update('hold_period_months', Number(e.target.value) || 120)}
                                                className="w-full text-sm font-body px-3 py-2 rounded-lg border outline-none mt-2"
                                                style={inputStyle}
                                            />
                                        )}
                                        <p className="text-[11px] font-body mt-1" style={{ color: '#AAAAAA' }}>
                                            How long the investment is held before exit
                                        </p>
                                    </div>
                                )}
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.section>
    )
}
