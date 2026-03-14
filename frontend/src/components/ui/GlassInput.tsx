'use client'

import { forwardRef, useState, type InputHTMLAttributes } from 'react'

const GOLD = 'rgba(200,169,96,'

interface GlassInputProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label: string
  error?: string
  hint?: string
  prefix?: string
  suffix?: string
}

export const GlassInput = forwardRef<HTMLInputElement, GlassInputProps>(
  function GlassInput({ label, error, hint, prefix, suffix, className = '', ...props }, ref) {
    const [focused, setFocused] = useState(false)

    return (
      <div className={`flex flex-col ${className}`}>
        <label
          className="text-xs mb-1.5 font-body transition-colors duration-200"
          style={{
            color: focused
              ? 'rgba(255,255,255,0.6)'
              : 'rgba(255,255,255,0.35)',
          }}
        >
          {label}
        </label>
        <div className="relative flex items-center">
          {prefix && (
            <span
              className="absolute left-0 text-xs font-mono z-10"
              style={{ color: 'rgba(255,255,255,0.35)' }}
            >
              {prefix}
            </span>
          )}
          <input
            ref={ref}
            step={props.type === 'number' ? 'any' : undefined}
            {...props}
            className={`bg-transparent outline-none py-2.5 font-body text-[15px] transition-all duration-300 w-full ${
              prefix ? 'pl-4' : ''
            } ${suffix ? 'pr-6' : ''} ${
              props.type === 'number' && !props.readOnly ? 'text-right font-mono' : ''
            } ${props.readOnly ? 'cursor-default' : ''}`}
            style={{
              color: props.readOnly ? 'rgba(255,255,255,0.45)' : 'rgba(255,255,255,0.9)',
              colorScheme: 'dark',
              borderBottom: `1px solid ${
                error
                  ? '#f85149'
                  : props.readOnly
                    ? 'rgba(255,255,255,0.05)'
                    : focused
                      ? `${GOLD}0.6)`
                      : 'rgba(255,255,255,0.1)'
              }`,
              borderStyle: props.readOnly ? 'dashed' : 'solid',
              boxShadow: focused
                ? error
                  ? '0 1px 12px rgba(248,81,73,0.15)'
                  : `0 1px 12px ${GOLD}0.15)`
                : 'none',
            }}
            onFocus={(e) => {
              setFocused(true)
              props.onFocus?.(e)
            }}
            onBlur={(e) => {
              setFocused(false)
              props.onBlur?.(e)
            }}
          />
          {suffix && (
            <span
              className="absolute right-0 text-xs font-mono z-10"
              style={{ color: 'rgba(255,255,255,0.35)' }}
            >
              {suffix}
            </span>
          )}
        </div>
        {error && (
          <span
            className="text-xs mt-1 font-body"
            style={{ color: '#f85149' }}
          >
            {error}
          </span>
        )}
        {hint && !error && (
          <span
            className="text-xs mt-1 font-body"
            style={{ color: 'rgba(255,255,255,0.25)' }}
          >
            {hint}
          </span>
        )}
      </div>
    )
  },
)
