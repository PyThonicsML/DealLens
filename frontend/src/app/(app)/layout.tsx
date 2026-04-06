'use client'

import { useState, useEffect, useRef } from 'react'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { LayoutDashboard, PlusCircle, Settings, LogOut, Menu, X, Building2, MoreHorizontal, Star, Pencil, Trash2 } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createClient } from '@/lib/supabase/client'
import { api } from '@/lib/api'
import { User } from '@supabase/supabase-js'
import { MarketRates } from '@/components/ui/MarketRates'

const GOLD = 'rgba(200,169,96,'

export default function AppLayout({
    children,
}: {
    children: React.ReactNode
}) {
    const pathname = usePathname()
    const router = useRouter()
    const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)
    const [user, setUser] = useState<User | null>(null)
    const [menuOpenId, setMenuOpenId] = useState<string | null>(null)
    const [renamingId, setRenamingId] = useState<string | null>(null)
    const [renameValue, setRenameValue] = useState('')
    const [starredIds, setStarredIds] = useState<Set<string>>(() => {
        if (typeof window !== 'undefined') {
            const saved = localStorage.getItem('deallens-starred')
            return saved ? new Set(JSON.parse(saved)) : new Set()
        }
        return new Set()
    })
    const menuRef = useRef<HTMLDivElement>(null)
    const queryClient = useQueryClient()

    useEffect(() => {
        const fetchUser = async () => {
            // DEV_BYPASS: skip auth redirect in development
            if (process.env.NODE_ENV === 'development' && process.env.NEXT_PUBLIC_DEV_BYPASS_AUTH === 'true') {
                setUser({ email: 'dev@deallens.local', id: 'dev-bypass' } as User)
                return
            }
            const supabase = createClient()
            const { data: { user } } = await supabase.auth.getUser()
            if (user) {
                setUser(user)
            } else {
                router.push('/login')
            }
        }
        fetchUser()
    }, [router])

    const handleLogout = async () => {
        const supabase = createClient()
        await supabase.auth.signOut()
        router.push('/login')
    }

    // Close menu on outside click
    useEffect(() => {
        const handleClickOutside = (e: MouseEvent) => {
            if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
                setMenuOpenId(null)
            }
        }
        if (menuOpenId) document.addEventListener('mousedown', handleClickOutside)
        return () => document.removeEventListener('mousedown', handleClickOutside)
    }, [menuOpenId])

    const handleStar = (dealId: string) => {
        setStarredIds(prev => {
            const next = new Set(prev)
            if (next.has(dealId)) next.delete(dealId)
            else next.add(dealId)
            localStorage.setItem('deallens-starred', JSON.stringify([...next]))
            return next
        })
        setMenuOpenId(null)
    }

    const handleRenameStart = (deal: any) => {
        setRenamingId(deal.id)
        setRenameValue(deal.name)
        setMenuOpenId(null)
    }

    const handleRenameSubmit = async (dealId: string) => {
        if (!renameValue.trim()) return
        const supabase = createClient()
        await supabase.from('deals').update({ name: renameValue.trim() }).eq('deal_id', dealId)
        queryClient.invalidateQueries({ queryKey: ['deals'] })
        setRenamingId(null)
    }

    const handleDelete = async (dealId: string) => {
        setMenuOpenId(null)
        try {
            await api.delete(`/api/v1/deals/${dealId}`)
            queryClient.invalidateQueries({ queryKey: ['deals'] })
            if (pathname.includes(dealId)) router.push('/dashboard')
        } catch { /* silently fail if already deleted */ }
    }

    const navItems = [
        { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
        { name: 'New Deal', href: '/deals/new', icon: PlusCircle },
        { name: 'Settings', href: '/settings', icon: Settings },
    ]

    // Fetch recent deals for sidebar (shares cache with dashboard)
    const { data: deals = [] } = useQuery({
        queryKey: ['deals'],
        queryFn: () => api.get('/api/v1/deals'),
        staleTime: 30_000,
    })

    const recentDeals = [...deals]
        .sort((a: any, b: any) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())

    return (
        <div className="flex h-screen overflow-hidden" style={{ background: '#F4F2ED' }}>
            {/* Mobile Menu Toggle */}
            <button
                className="md:hidden fixed top-4 right-4 z-50 p-2 rounded-lg border"
                style={{
                    background: '#FFFFFF',
                    borderColor: '#E5E2DC',
                    color: '#1A1A1A',
                }}
                onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            >
                {isMobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>

            {/* Sidebar */}
            <aside
                className={`fixed md:static inset-y-0 left-0 z-40 w-64 flex flex-col overflow-hidden transition-transform duration-300 shrink-0 ${
                    isMobileMenuOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
                }`}
                style={{
                    background: '#FFFFFF',
                    borderRight: '1px solid #E5E2DC',
                    maxHeight: '100vh',
                }}
            >
                {/* Logo */}
                <div
                    className="p-6 border-b relative"
                    style={{ borderColor: '#E5E2DC' }}
                >
                    <div className="relative">
                        <h1
                            className="font-display text-2xl tracking-wide"
                            style={{
                                color: '#c8a960',
                            }}
                        >
                            DealLens
                        </h1>
                    </div>
                </div>

                {/* Navigation */}
                <nav className="py-6 px-3 flex flex-col gap-1">
                    {navItems.map((item) => {
                        const isActive = pathname === item.href || (item.href === '/deals/new' ? pathname === '/deals/new' : pathname.startsWith(`${item.href}/`))
                        return (
                            <Link
                                key={item.name}
                                href={item.href}
                                onClick={() => setIsMobileMenuOpen(false)}
                                className="flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-150 relative"
                                style={{
                                    background: isActive ? 'rgba(200,169,96,0.06)' : 'transparent',
                                    color: isActive ? '#1A1A1A' : '#6B6B6B',
                                }}
                                onMouseEnter={(e) => {
                                    if (!isActive) {
                                        ;(e.currentTarget as HTMLElement).style.background = 'rgba(0,0,0,0.02)'
                                        ;(e.currentTarget as HTMLElement).style.color = '#1A1A1A'
                                    }
                                }}
                                onMouseLeave={(e) => {
                                    if (!isActive) {
                                        ;(e.currentTarget as HTMLElement).style.background = 'transparent'
                                        ;(e.currentTarget as HTMLElement).style.color = '#6B6B6B'
                                    }
                                }}
                            >
                                {/* Animated active indicator */}
                                {isActive && (
                                    <motion.div
                                        layoutId="sidebar-indicator"
                                        className="absolute left-0 top-0 bottom-0 w-[3px] rounded-r-full"
                                        style={{ background: '#c8a960' }}
                                        transition={{ type: 'spring', stiffness: 380, damping: 30 }}
                                    />
                                )}

                                <item.icon
                                    size={18}
                                    className="transition-colors duration-150"
                                    style={{
                                        color: isActive ? '#c8a960' : undefined,
                                    }}
                                />
                                <span className="font-medium text-sm">{item.name}</span>
                            </Link>
                        )
                    })}
                </nav>

                {/* Market Rates */}
                <MarketRates />

                {/* Recents — scrollable list between nav and user section */}
                <div className="px-3 pb-2 flex flex-col" style={{ flex: '1 1 0', minHeight: 0 }}>
                    <div className="flex items-center gap-2 px-3 mb-2 flex-shrink-0">
                        <span
                            className="text-[10px] font-body uppercase tracking-[0.15em] font-semibold"
                            style={{ color: '#999999' }}
                        >
                            Recent Calculations
                        </span>
                        <div
                            className="flex-1 h-px"
                            style={{ background: '#E5E2DC' }}
                        />
                    </div>
                    {recentDeals.length > 0 ? (
                        <div className="flex flex-col gap-0.5 overflow-y-auto" style={{ flex: '1 1 0', minHeight: 0 }}>
                            {recentDeals.map((deal: any) => {
                                const isActive = pathname === `/deals/${deal.id}/results` || pathname === `/deals/${deal.id}`
                                const isStarred = starredIds.has(deal.id)
                                const isRenaming = renamingId === deal.id
                                const isMenuOpen = menuOpenId === deal.id

                                return (
                                    <div key={deal.id} className="relative group/deal">
                                        {isRenaming ? (
                                            <div className="flex items-center gap-1.5 px-3 py-1.5">
                                                <input
                                                    autoFocus
                                                    value={renameValue}
                                                    onChange={(e) => setRenameValue(e.target.value)}
                                                    onKeyDown={(e) => {
                                                        if (e.key === 'Enter') handleRenameSubmit(deal.id)
                                                        if (e.key === 'Escape') setRenamingId(null)
                                                    }}
                                                    onBlur={() => handleRenameSubmit(deal.id)}
                                                    className="w-full bg-transparent text-[13px] font-body outline-none rounded px-1.5 py-0.5 border"
                                                    style={{
                                                        color: '#1A1A1A',
                                                        borderColor: `${GOLD}0.4)`,
                                                    }}
                                                />
                                            </div>
                                        ) : (
                                            <Link
                                                href={`/deals/${deal.id}/results`}
                                                onClick={() => setIsMobileMenuOpen(false)}
                                                className="flex items-center gap-2.5 px-3 py-2 rounded-lg transition-all duration-150"
                                                style={{
                                                    background: isActive ? 'rgba(200,169,96,0.06)' : 'transparent',
                                                    color: isActive ? '#c8a960' : '#6B6B6B',
                                                }}
                                                onMouseEnter={(e) => {
                                                    if (!isActive) {
                                                        ;(e.currentTarget as HTMLElement).style.background = 'rgba(0,0,0,0.02)'
                                                        ;(e.currentTarget as HTMLElement).style.color = '#1A1A1A'
                                                    }
                                                }}
                                                onMouseLeave={(e) => {
                                                    if (!isActive) {
                                                        ;(e.currentTarget as HTMLElement).style.background = 'transparent'
                                                        ;(e.currentTarget as HTMLElement).style.color = '#6B6B6B'
                                                    }
                                                }}
                                            >
                                                {isStarred ? (
                                                    <Star size={14} className="shrink-0" style={{ color: '#c8a960', fill: '#c8a960' }} />
                                                ) : (
                                                    <Building2
                                                        size={14}
                                                        className="shrink-0 transition-colors duration-150"
                                                        style={{ color: isActive ? '#c8a960' : '#8A8A8A' }}
                                                    />
                                                )}
                                                <span className="flex flex-col flex-1 min-w-0">
                                                    <span className="text-[13px] font-body truncate">{deal.name}</span>
                                                    <span className="text-[10px] font-mono" style={{ color: '#AAAAAA' }}>
                                                        {new Date(deal.updated_at).toLocaleDateString('en-US', { month: 'numeric', day: 'numeric', year: '2-digit' })}
                                                    </span>
                                                </span>
                                            </Link>
                                        )}

                                        {/* 3-dot menu trigger */}
                                        {!isRenaming && (
                                            <button
                                                onClick={(e) => {
                                                    e.preventDefault()
                                                    e.stopPropagation()
                                                    setMenuOpenId(isMenuOpen ? null : deal.id)
                                                }}
                                                className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded opacity-0 group-hover/deal:opacity-100 transition-opacity duration-150"
                                                style={{ color: '#8A8A8A' }}
                                                onMouseEnter={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#1A1A1A' }}
                                                onMouseLeave={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#8A8A8A' }}
                                            >
                                                <MoreHorizontal size={14} />
                                            </button>
                                        )}

                                        {/* Dropdown menu */}
                                        <AnimatePresence>
                                            {isMenuOpen && (
                                                <motion.div
                                                    ref={menuRef}
                                                    initial={{ opacity: 0, scale: 0.95, y: -4 }}
                                                    animate={{ opacity: 1, scale: 1, y: 0 }}
                                                    exit={{ opacity: 0, scale: 0.95, y: -4 }}
                                                    transition={{ duration: 0.12 }}
                                                    className="absolute right-1 top-full z-50 mt-1 w-40 rounded-lg border overflow-hidden"
                                                    style={{
                                                        background: '#FFFFFF',
                                                        borderColor: '#E5E2DC',
                                                        boxShadow: '0 8px 24px rgba(0,0,0,0.1)',
                                                    }}
                                                >
                                                    <button
                                                        onClick={() => handleStar(deal.id)}
                                                        className="flex items-center gap-2.5 w-full px-3 py-2 text-[13px] font-body transition-colors duration-100"
                                                        style={{ color: '#6B6B6B' }}
                                                        onMouseEnter={(e) => { ;(e.currentTarget as HTMLElement).style.background = '#F8F7F4' }}
                                                        onMouseLeave={(e) => { ;(e.currentTarget as HTMLElement).style.background = 'transparent' }}
                                                    >
                                                        <Star size={14} style={isStarred ? { color: '#c8a960', fill: '#c8a960' } : {}} />
                                                        {isStarred ? 'Unstar' : 'Star'}
                                                    </button>
                                                    <button
                                                        onClick={() => handleRenameStart(deal)}
                                                        className="flex items-center gap-2.5 w-full px-3 py-2 text-[13px] font-body transition-colors duration-100"
                                                        style={{ color: '#6B6B6B' }}
                                                        onMouseEnter={(e) => { ;(e.currentTarget as HTMLElement).style.background = '#F8F7F4' }}
                                                        onMouseLeave={(e) => { ;(e.currentTarget as HTMLElement).style.background = 'transparent' }}
                                                    >
                                                        <Pencil size={14} />
                                                        Rename
                                                    </button>
                                                    <div className="h-px mx-2" style={{ background: '#E5E2DC' }} />
                                                    <button
                                                        onClick={() => handleDelete(deal.id)}
                                                        className="flex items-center gap-2.5 w-full px-3 py-2 text-[13px] font-body transition-colors duration-100"
                                                        style={{ color: '#C62828' }}
                                                        onMouseEnter={(e) => { ;(e.currentTarget as HTMLElement).style.background = 'rgba(198,40,40,0.05)' }}
                                                        onMouseLeave={(e) => { ;(e.currentTarget as HTMLElement).style.background = 'transparent' }}
                                                    >
                                                        <Trash2 size={14} />
                                                        Delete
                                                    </button>
                                                </motion.div>
                                            )}
                                        </AnimatePresence>
                                    </div>
                                )
                            })}
                        </div>
                    ) : (
                        <p
                            className="px-3 text-[12px] font-body italic"
                            style={{ color: '#999999' }}
                        >
                            No deals yet
                        </p>
                    )}
                </div>

                {/* User section */}
                <div
                    className="p-4 flex flex-col gap-3 border-t"
                    style={{ borderColor: '#E5E2DC' }}
                >
                    <div className="flex items-center gap-3">
                        {/* Avatar */}
                        <div
                            className="w-8 h-8 rounded-full flex items-center justify-center text-[11px] font-semibold uppercase shrink-0"
                            style={{
                                background: `linear-gradient(135deg, ${GOLD}0.15), ${GOLD}0.05))`,
                                color: '#c8a960',
                                border: `1px solid ${GOLD}0.2)`,
                            }}
                        >
                            {user?.email?.charAt(0) || '?'}
                        </div>
                        <div
                            className="truncate text-xs font-mono min-w-0"
                            style={{ color: '#6B6B6B' }}
                        >
                            {user?.email || 'Loading...'}
                        </div>
                    </div>
                    <button
                        onClick={handleLogout}
                        className="flex items-center gap-2 text-xs transition-colors duration-150 ml-11"
                        style={{ color: '#999999' }}
                        onMouseEnter={(e) => {
                            ;(e.currentTarget as HTMLElement).style.color = '#C62828'
                        }}
                        onMouseLeave={(e) => {
                            ;(e.currentTarget as HTMLElement).style.color = '#999999'
                        }}
                    >
                        <LogOut size={13} />
                        <span>Sign Out</span>
                    </button>
                </div>
            </aside>

            {/* Main Content */}
            <main className="flex-1 overflow-y-auto flex flex-col">
                <div className="p-8 max-w-7xl mx-auto flex-1">
                    {children}
                </div>

                {/* Footer */}
                <footer className="px-8 py-4 text-center border-t" style={{ borderColor: '#E5E2DC' }}>
                    <div className="flex items-center justify-center gap-3 text-xs font-body" style={{ color: '#8A8A8A' }}>
                        <Link
                            href="/terms"
                            className="transition-colors duration-150 hover:underline"
                            style={{ color: '#8A8A8A' }}
                            onMouseEnter={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#c8a960' }}
                            onMouseLeave={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#8A8A8A' }}
                        >
                            Terms of Service
                        </Link>
                        <span style={{ color: '#D5D2CC' }}>|</span>
                        <Link
                            href="/privacy"
                            className="transition-colors duration-150 hover:underline"
                            style={{ color: '#8A8A8A' }}
                            onMouseEnter={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#c8a960' }}
                            onMouseLeave={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#8A8A8A' }}
                        >
                            Privacy Policy
                        </Link>
                    </div>
                </footer>
            </main>

            {/* Mobile overlay */}
            <AnimatePresence>
                {isMobileMenuOpen && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 0.2 }}
                        className="fixed inset-0 z-30 md:hidden"
                        style={{
                            background: 'rgba(0,0,0,0.2)',
                        }}
                        onClick={() => setIsMobileMenuOpen(false)}
                    />
                )}
            </AnimatePresence>
        </div>
    )
}
