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
              ? '#6B6B6B'
              : '#8A8A8A',
          }}
        >
          {label}
        </label>
        <div className="relative flex items-center">
          {prefix && (
            <span
              className="absolute left-0 text-xs font-mono z-10"
              style={{ color: '#8A8A8A' }}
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
              color: props.readOnly ? '#999999' : '#1A1A1A',
              borderBottom: `1px solid ${
                error
                  ? '#C62828'
                  : props.readOnly
                    ? '#E5E2DC'
                    : focused
                      ? '#C8A960'
                      : '#E0DDD6'
              }`,
              borderStyle: props.readOnly ? 'dashed' : 'solid',
              boxShadow: focused
                ? error
                  ? '0 1px 12px rgba(198,40,40,0.15)'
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
              style={{ color: '#8A8A8A' }}
            >
              {suffix}
            </span>
          )}
        </div>
        {error && (
          <span
            className="text-xs mt-1 font-body"
            style={{ color: '#C62828' }}
          >
            {error}
          </span>
        )}
        {hint && !error && (
          <span
            className="text-xs mt-1 font-body"
            style={{ color: '#999999' }}
          >
            {hint}
          </span>
        )}
      </div>
    )
  },
)
