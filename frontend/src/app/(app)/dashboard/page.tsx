'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { ChevronDown, ChevronUp, AlertCircle, RefreshCw, Plus, ArrowUpRight, Trash2, Loader2 } from 'lucide-react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion, AnimatePresence } from 'framer-motion'
import { staggerContainer, fadeInUp, scaleIn, EASE, GOLD } from '@/lib/motion'
import { GoldButton } from '@/components/ui/GoldButton'
import { MetricCard } from '@/components/ui/MetricCard'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { api } from '@/lib/api'
import { formatCurrency, formatPercent, formatDate } from '@/lib/formatters'
import { toast } from 'sonner'

// ─── Helpers ─────────────────────────────────────────────────
function extractBudget(dashboard: any): number {
    const b = dashboard?.budget
    if (!b) return 0
    return (b.land_purchase || 0)
        + (b.construction_base || 0)
        + (b.soft_cost_total || b.soft_costs || 0)
        + (b.financing_costs || 0)
}

function extractNoi(dashboard: any): number | null {
    const rentRoll = dashboard?.rent_roll
    if (!rentRoll?.length) return null
    const annualRent = rentRoll.reduce(
        (sum: number, u: any) => sum + (u.monthly_rent || 0) * (u.units || 1) * 12,
        0,
    )
    const vacancy = dashboard?.vacancy_rate ?? dashboard?.stabilized_vacancy ?? 0.05
    const opexRatio = dashboard?.opex_ratio ?? 0.35
    const egi = annualRent * (1 - vacancy)
    return egi * (1 - opexRatio)
}

// ─── Page Component ──────────────────────────────────────────
export default function DashboardPage() {
    const router = useRouter()
    const queryClient = useQueryClient()
    const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null)
    const [confirmDeleteName, setConfirmDeleteName] = useState('')

    const { data: deals = [], isLoading, isError, refetch } = useQuery({
        queryKey: ['deals'],
        queryFn: () => api.get('/api/v1/deals'),
    })

    const deleteMutation = useMutation({
        mutationFn: (dealId: string) => api.delete(`/api/v1/deals/${dealId}`),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['deals'] })
            setConfirmDeleteId(null)
            toast.success('Deal deleted')
        },
        onError: () => {
            setConfirmDeleteId(null)
            toast.error('Failed to delete deal')
        },
    })

    // Derived Stats
    const activeDeals = deals.filter((d: any) => d.status === 'active')
    const totalPortfolioValue = deals.reduce(
        (acc: number, d: any) => acc + extractBudget(d.proforma_data?.dashboard),
        0,
    )
    const noiValues = deals
        .map((d: any) => extractNoi(d.proforma_data?.dashboard))
        .filter((v: number | null): v is number => v !== null)
    const avgNoi = noiValues.length > 0
        ? noiValues.reduce((a: number, b: number) => a + b, 0) / noiValues.length
        : 0

    // Table Sorting
    const [sortField, setSortField] = useState<string>('updated_at')
    const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('desc')

    const handleSort = (field: string) => {
        if (sortField === field) {
            setSortDirection((prev) => (prev === 'asc' ? 'desc' : 'asc'))
        } else {
            setSortField(field)
            setSortDirection('desc')
        }
    }

    const sortedDeals = [...deals].sort((a: any, b: any) => {
        let aVal: any, bVal: any
        const aD = a.proforma_data?.dashboard || {}
        const bD = b.proforma_data?.dashboard || {}

        switch (sortField) {
            case 'title': aVal = a.name || ''; bVal = b.name || ''; break
            case 'address': aVal = aD.address || ''; bVal = bD.address || ''; break
            case 'total_budget': aVal = extractBudget(aD); bVal = extractBudget(bD); break
            case 'noi': aVal = extractNoi(aD) ?? 0; bVal = extractNoi(bD) ?? 0; break
            case 'status': aVal = a.status || ''; bVal = b.status || ''; break
            case 'updated_at': aVal = new Date(a.updated_at).getTime(); bVal = new Date(b.updated_at).getTime(); break
            default: aVal = 0; bVal = 0
        }

        if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1
        if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1
        return 0
    })

    // ─── Sortable Header ─────────────────────────────────────
    const SortableHeader = ({
        field,
        label,
        align = 'left',
    }: {
        field: string
        label: string
        align?: 'left' | 'right'
    }) => {
        const isActive = sortField === field
        return (
            <th
                className={`px-6 py-4 font-body text-[11px] font-semibold uppercase tracking-[0.12em] cursor-pointer transition-colors duration-200 select-none ${
                    align === 'right' ? 'text-right' : 'text-left'
                }`}
                style={{ color: isActive ? '#c8a960' : '#999999' }}
                onClick={() => handleSort(field)}
            >
                <div className={`flex items-center gap-1.5 ${align === 'right' ? 'justify-end' : ''}`}>
                    {label}
                    <div className="flex flex-col -space-y-1">
                        <ChevronUp
                            size={10}
                            className="transition-opacity duration-150"
                            style={{
                                opacity: isActive && sortDirection === 'asc' ? 1 : 0.2,
                                color: isActive && sortDirection === 'asc' ? '#c8a960' : '#999999',
                            }}
                        />
                        <ChevronDown
                            size={10}
                            className="transition-opacity duration-150"
                            style={{
                                opacity: isActive && sortDirection === 'desc' ? 1 : 0.2,
                                color: isActive && sortDirection === 'desc' ? '#c8a960' : '#999999',
                            }}
                        />
                    </div>
                </div>
            </th>
        )
    }

    // ─── Error State ─────────────────────────────────────────
    if (isError) {
        return (
            <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="flex flex-col items-center justify-center p-12 rounded-2xl border"
                style={{
                    background: '#FFFFFF',
                    borderColor: 'rgba(198,40,40,0.2)',
                }}
            >
                <AlertCircle className="w-12 h-12 mb-4 animate-pulse" style={{ color: '#C62828' }} />
                <h2 className="text-xl font-display mb-2" style={{ color: '#1A1A1A' }}>
                    Failed to load deals
                </h2>
                <p className="text-sm mb-6 font-body" style={{ color: '#6B6B6B' }}>
                    There was an error communicating with the calculation engine.
                </p>
                <GoldButton variant="ghost" onClick={() => refetch()}>
                    <RefreshCw size={16} />
                    Retry
                </GoldButton>
            </motion.div>
        )
    }

    // ─── Status Badge Styles ─────────────────────────────────
    const statusStyles: Record<string, { bg: string; text: string; border: string; dot: string }> = {
        active: { bg: 'rgba(46,125,50,0.08)', text: '#2E7D32', border: 'rgba(46,125,50,0.2)', dot: '#2E7D32' },
        draft: { bg: 'rgba(249,168,37,0.08)', text: '#F9A825', border: 'rgba(249,168,37,0.2)', dot: '#F9A825' },
        deleted: { bg: '#F8F7F4', text: '#999999', border: '#E5E2DC', dot: '#999999' },
    }

    return (
        <motion.div
            variants={staggerContainer(0.1, 0.1)}
            initial="hidden"
            animate="visible"
            className="flex flex-col gap-8 pb-12"
        >
            {/* Page Header */}
            <motion.div
                variants={fadeInUp('restrained')}
                className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4"
            >
                <div>
                    <p
                        className="text-[11px] uppercase tracking-[0.2em] font-body mb-2"
                        style={{ color: '#999999' }}
                    >
                        Portfolio Overview
                    </p>
                    <h1
                        className="font-display text-4xl tracking-wide"
                        style={{
                            color: '#c8a960',
                        }}
                    >
                        Dashboard
                    </h1>
                    <GoldDivider width="60px" delay={0.3} className="mt-3 !mx-0" />
                </div>
                <Link href="/deals/new">
                    <GoldButton>
                        <Plus size={16} />
                        New Deal
                    </GoldButton>
                </Link>
            </motion.div>

            {/* Hero Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {isLoading ? (
                    Array.from({ length: 3 }).map((_, i) => (
                        <div
                            key={i}
                            className="h-28 rounded-xl border animate-pulse"
                            style={{
                                background: '#E5E2DC',
                                borderColor: '#E5E2DC',
                            }}
                        />
                    ))
                ) : (
                    <>
                        <MetricCard
                            label="Active Deals"
                            value={activeDeals.length}
                            profile="restrained"
                        />
                        <MetricCard
                            label="Total Portfolio Value"
                            value={totalPortfolioValue}
                            prefix="$"
                            profile="restrained"
                        />
                        <MetricCard
                            label="Avg Stabilized NOI"
                            value={avgNoi}
                            prefix="$"
                            profile="restrained"
                        />
                    </>
                )}
            </div>

            {/* Pipeline Table */}
            <motion.div
                variants={fadeInUp('restrained')}
                className="relative overflow-hidden rounded-2xl border"
                style={{
                    background: '#FFFFFF',
                    borderColor: '#E5E2DC',
                    boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                }}
            >
                {/* Table header label */}
                <div
                    className="flex items-center justify-between px-6 py-4 border-b"
                    style={{ borderColor: '#E5E2DC' }}
                >
                    <div className="flex items-center gap-3">
                        <h2
                            className="font-display text-lg"
                            style={{ color: '#1A1A1A' }}
                        >
                            Deal Pipeline
                        </h2>
                        {!isLoading && deals.length > 0 && (
                            <span
                                className="text-[10px] font-mono px-2 py-0.5 rounded-full"
                                style={{
                                    background: `${GOLD}0.1)`,
                                    color: '#c8a960',
                                    border: `1px solid ${GOLD}0.15)`,
                                }}
                            >
                                {deals.length}
                            </span>
                        )}
                    </div>
                </div>

                <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                        <thead
                            className="border-b"
                            style={{
                                background: '#F5EFE0',
                                borderColor: '#E5E2DC',
                            }}
                        >
                            <tr>
                                <SortableHeader field="title" label="Deal Name" />
                                <SortableHeader field="address" label="Location" />
                                <SortableHeader field="total_budget" label="Total Budget" align="right" />
                                <SortableHeader field="noi" label="NOI (Yr 1)" align="right" />
                                <SortableHeader field="status" label="Status" />
                                <SortableHeader field="updated_at" label="Updated" />
                            </tr>
                        </thead>
                        <tbody>
                            {isLoading
                                ? [68, 82, 74, 90].map((w, i) => (
                                      <tr
                                          key={i}
                                          className="border-b"
                                          style={{ borderColor: '#E8E5DF' }}
                                      >
                                          <td colSpan={6} className="px-6 py-4">
                                              <div
                                                  className="h-5 rounded animate-pulse"
                                                  style={{
                                                      background: '#E5E2DC',
                                                      width: `${w}%`,
                                                  }}
                                              />
                                          </td>
                                      </tr>
                                  ))
                                : deals.length === 0
                                  ? (
                                      <tr>
                                          <td colSpan={6} className="px-6 py-20 text-center">
                                              <motion.div
                                                  initial={{ opacity: 0, y: 10 }}
                                                  animate={{ opacity: 1, y: 0 }}
                                                  transition={{ delay: 0.3 }}
                                                  className="flex flex-col items-center"
                                              >
                                                  <svg viewBox="0 0 64 64" className="w-16 h-16 mb-6" fill="none">
                                                      <motion.rect
                                                          x="16" y="12" width="32" height="44" rx="2"
                                                          stroke={`${GOLD}0.2)`} strokeWidth="1"
                                                          initial={{ pathLength: 0 }}
                                                          animate={{ pathLength: 1 }}
                                                          transition={{ duration: 1.2, delay: 0.5 }}
                                                      />
                                                      {[20, 28, 36, 44].map((y, i) => (
                                                          <motion.line
                                                              key={y}
                                                              x1="20" y1={y} x2="44" y2={y}
                                                              stroke={`${GOLD}0.1)`} strokeWidth="0.5"
                                                              initial={{ pathLength: 0 }}
                                                              animate={{ pathLength: 1 }}
                                                              transition={{ duration: 0.4, delay: 0.8 + i * 0.1 }}
                                                          />
                                                      ))}
                                                  </svg>
                                                  <p
                                                      className="font-display text-2xl mb-2"
                                                      style={{ color: '#1A1A1A' }}
                                                  >
                                                      No deals yet
                                                  </p>
                                                  <p
                                                      className="font-body mb-6 text-sm"
                                                      style={{ color: '#6B6B6B' }}
                                                  >
                                                      Create your first deal to start building your pipeline.
                                                  </p>
                                                  <Link href="/deals/new">
                                                      <GoldButton variant="ghost" size="sm">
                                                          <Plus size={14} />
                                                          Create Deal
                                                      </GoldButton>
                                                  </Link>
                                              </motion.div>
                                          </td>
                                      </tr>
                                  )
                                  : sortedDeals.map((deal: any, i: number) => {
                                      const dashboard = deal.proforma_data?.dashboard || {}
                                      const budget = extractBudget(dashboard)
                                      const noi = extractNoi(dashboard)
                                      const status = deal.status || 'active'
                                      const s = statusStyles[status] || statusStyles.deleted

                                      return (
                                          <motion.tr
                                              key={deal.id}
                                              initial={{ opacity: 0, y: 6 }}
                                              animate={{ opacity: 1, y: 0 }}
                                              transition={{ delay: 0.15 + i * 0.04, duration: 0.3 }}
                                              onClick={() => router.push(`/deals/${deal.id}/results`)}
                                              className="group cursor-pointer border-b relative transition-all duration-200"
                                              style={{
                                                  borderColor: '#E8E5DF',
                                                  background: i % 2 === 1 ? '#FAFAF8' : 'transparent',
                                              }}
                                              onMouseEnter={(e) => {
                                                  ;(e.currentTarget as HTMLElement).style.background = '#FAFAF8'
                                              }}
                                              onMouseLeave={(e) => {
                                                  ;(e.currentTarget as HTMLElement).style.background = i % 2 === 1 ? '#FAFAF8' : 'transparent'
                                              }}
                                          >
                                              {/* Deal Name */}
                                              <td className="px-6 py-4 whitespace-nowrap">
                                                  <div className="flex items-center gap-2">
                                                      <span
                                                          className="font-body font-medium transition-colors duration-200 group-hover:text-[#c8a960]"
                                                          style={{ color: '#1A1A1A' }}
                                                      >
                                                          {deal.name}
                                                      </span>
                                                      <ArrowUpRight
                                                          size={14}
                                                          className="opacity-0 group-hover:opacity-60 transition-opacity duration-200"
                                                          style={{ color: '#c8a960' }}
                                                      />
                                                  </div>
                                              </td>

                                              {/* Location */}
                                              <td
                                                  className="px-6 py-4 font-body whitespace-nowrap"
                                                  style={{ color: '#6B6B6B' }}
                                              >
                                                  {dashboard.address || '—'}
                                              </td>

                                              {/* Total Budget */}
                                              <td
                                                  className="px-6 py-4 font-mono text-right whitespace-nowrap"
                                                  style={{ color: '#1A1A1A' }}
                                              >
                                                  {budget > 0 ? formatCurrency(budget) : '—'}
                                              </td>

                                              {/* NOI */}
                                              <td
                                                  className="px-6 py-4 font-mono text-right whitespace-nowrap"
                                                  style={{ color: noi ? '#1A1A1A' : '#999999' }}
                                              >
                                                  {noi ? formatCurrency(noi) : '—'}
                                              </td>

                                              {/* Status */}
                                              <td className="px-6 py-4 whitespace-nowrap">
                                                  <span
                                                      className="inline-flex items-center gap-1.5 px-2.5 py-1 text-[11px] font-medium rounded-full capitalize"
                                                      style={{
                                                          background: s.bg,
                                                          color: s.text,
                                                          border: `1px solid ${s.border}`,
                                                      }}
                                                  >
                                                      <span
                                                          className="w-1.5 h-1.5 rounded-full"
                                                          style={{ background: s.dot }}
                                                      />
                                                      {status}
                                                  </span>
                                              </td>

                                              {/* Updated + Delete icon overlay */}
                                              <td
                                                  className="px-6 py-4 font-mono text-xs whitespace-nowrap relative"
                                                  style={{ color: '#999999' }}
                                              >
                                                  {formatDate(deal.updated_at)}
                                                  <button
                                                      onClick={(e) => {
                                                          e.stopPropagation()
                                                          setConfirmDeleteId(deal.id)
                                                          setConfirmDeleteName(deal.name || 'Untitled Deal')
                                                      }}
                                                      className="absolute right-2 top-1/2 -translate-y-1/2 opacity-0 group-hover:opacity-100 p-1.5 rounded-lg transition-all duration-150 hover:bg-red-50 cursor-pointer"
                                                      style={{ color: '#C62828' }}
                                                      title="Delete deal"
                                                  >
                                                      <Trash2 size={14} />
                                                  </button>
                                              </td>
                                          </motion.tr>
                                      )
                                  })}
                        </tbody>
                    </table>
                </div>
            </motion.div>

            {/* DELETE CONFIRMATION DIALOG */}
            <AnimatePresence>
                {confirmDeleteId && (
                    <motion.div
                        className="fixed inset-0 z-50 flex items-center justify-center"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                    >
                        <div
                            className="absolute inset-0 bg-black/30 backdrop-blur-sm"
                            onClick={() => setConfirmDeleteId(null)}
                        />
                        <motion.div
                            className="relative w-full max-w-sm rounded-2xl border shadow-xl p-6"
                            style={{ background: '#FFFFFF', borderColor: '#E5E2DC' }}
                            initial={{ opacity: 0, scale: 0.95, y: 20 }}
                            animate={{ opacity: 1, scale: 1, y: 0 }}
                            exit={{ opacity: 0, scale: 0.95, y: 20 }}
                            transition={{ duration: 0.2 }}
                        >
                            <h3 className="font-display text-lg mb-2" style={{ color: '#1A1A1A' }}>
                                Delete Deal
                            </h3>
                            <p className="text-sm font-body mb-5" style={{ color: '#6B6B6B' }}>
                                Are you sure you want to delete <strong>{confirmDeleteName}</strong>? This cannot be undone.
                            </p>
                            <div className="flex justify-end gap-3">
                                <button
                                    onClick={() => setConfirmDeleteId(null)}
                                    className="px-4 py-2 rounded-lg text-sm font-body font-medium transition cursor-pointer hover:bg-gray-50"
                                    style={{ color: '#6B6B6B', border: '1px solid #E5E2DC' }}
                                >
                                    Cancel
                                </button>
                                <button
                                    onClick={() => confirmDeleteId && deleteMutation.mutate(confirmDeleteId)}
                                    disabled={deleteMutation.isPending}
                                    className="px-5 py-2 rounded-lg text-sm font-body font-semibold text-white transition cursor-pointer disabled:opacity-50"
                                    style={{ background: '#C62828' }}
                                >
                                    {deleteMutation.isPending ? (
                                        <span className="flex items-center gap-2">
                                            <Loader2 size={14} className="animate-spin" /> Deleting...
                                        </span>
                                    ) : (
                                        'Delete'
                                    )}
                                </button>
                            </div>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.div>
    )
}
