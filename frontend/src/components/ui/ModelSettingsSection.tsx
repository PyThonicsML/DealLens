'use client'

import { useState } from 'react'
import { ChevronDown, ChevronRight, Settings2 } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'

export interface ModelSettingsValues {
    debt_sizing_method: string
    waterfall_structure: string
    exit_valuation: string
    exit_price_per_unit: number | null
    exit_price_per_sf: number | null
    construction_draws: string
    rent_growth_model: string
    hold_period_months: number
}

export const MODEL_SETTINGS_DEFAULTS: ModelSettingsValues = {
    debt_sizing_method: 'dscr',
    waterfall_structure: 'two_tier',
    exit_valuation: 'cap_rate',
    exit_price_per_unit: null,
    exit_price_per_sf: null,
    construction_draws: 's_curve',
    rent_growth_model: 'blended',
    hold_period_months: 120,
}

// Which settings apply to which deal type
const APPLICABLE: Record<string, Set<string>> = {
    ground_up: new Set(['debt_sizing_method', 'waterfall_structure', 'exit_valuation', 'construction_draws', 'rent_growth_model', 'hold_period_months']),
    value_add: new Set(['debt_sizing_method', 'waterfall_structure', 'exit_valuation', 'rent_growth_model', 'hold_period_months']),
    refinance: new Set(['debt_sizing_method', 'rent_growth_model', 'hold_period_months']),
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
        onChange({ ...values, [key]: val })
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
                                    <div key={dropdown.key}>
                                        <label className="block text-[12px] font-body font-medium mb-1.5" style={{ color: '#6B6B6B' }}>
                                            {dropdown.label}
                                        </label>
                                        <select
                                            value={values[dropdown.key] as string}
                                            onChange={(e) => update(dropdown.key, e.target.value)}
                                            className="w-full text-sm font-body px-3 py-2.5 rounded-lg border outline-none transition-colors duration-150 appearance-none bg-white"
                                            style={{
                                                borderColor: '#E5E2DC',
                                                color: '#1A1A1A',
                                                backgroundImage: `url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b6b6b' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e")`,
                                                backgroundPosition: 'right 8px center',
                                                backgroundRepeat: 'no-repeat',
                                                backgroundSize: '20px',
                                                paddingRight: '32px',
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
                                                style={{ borderColor: '#E5E2DC', color: '#1A1A1A' }}
                                            />
                                        )}
                                        {dropdown.key === 'exit_valuation' && values.exit_valuation === 'price_per_sf' && (
                                            <input
                                                type="number"
                                                placeholder="Price per SF ($)"
                                                value={values.exit_price_per_sf || ''}
                                                onChange={(e) => update('exit_price_per_sf', e.target.value ? Number(e.target.value) : null)}
                                                className="w-full text-sm font-body px-3 py-2 rounded-lg border outline-none mt-2"
                                                style={{ borderColor: '#E5E2DC', color: '#1A1A1A' }}
                                            />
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
                                            style={{
                                                borderColor: '#E5E2DC',
                                                color: '#1A1A1A',
                                                backgroundImage: `url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b6b6b' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e")`,
                                                backgroundPosition: 'right 8px center',
                                                backgroundRepeat: 'no-repeat',
                                                backgroundSize: '20px',
                                                paddingRight: '32px',
                                            }}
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
                                                style={{ borderColor: '#E5E2DC', color: '#1A1A1A' }}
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
