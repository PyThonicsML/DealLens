'use client'

import { useState, useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { fadeInUp, GOLD } from '@/lib/motion'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { GlassInput } from '@/components/ui/GlassInput'
import { GoldButton } from '@/components/ui/GoldButton'
import { Upload, Building2, Loader2 } from 'lucide-react'
import { api } from '@/lib/api'
import { toast } from 'sonner'

export default function SettingsPage() {
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)
    const [uploading, setUploading] = useState(false)
    const fileInputRef = useRef<HTMLInputElement>(null)

    const [companyName, setCompanyName] = useState('')
    const [phone, setPhone] = useState('')
    const [email, setEmail] = useState('')
    const [website, setWebsite] = useState('')
    const [tagline, setTagline] = useState('')
    const [logoUrl, setLogoUrl] = useState<string | null>(null)

    useEffect(() => {
        api.get('/api/v1/profile')
            .then((profile: any) => {
                if (profile) {
                    setCompanyName(profile.company_name || '')
                    setPhone(profile.phone || '')
                    setEmail(profile.email || '')
                    setWebsite(profile.website || '')
                    setTagline(profile.tagline || '')
                    setLogoUrl(profile.logo_url || null)
                }
            })
            .catch(() => {
                // No profile yet — that's fine
            })
            .finally(() => setLoading(false))
    }, [])

    const handleSave = async () => {
        setSaving(true)
        try {
            await api.put('/api/v1/profile', {
                company_name: companyName || null,
                phone: phone || null,
                email: email || null,
                website: website || null,
                tagline: tagline || null,
            })
            toast.success('Profile saved!')
        } catch {
            toast.error('Failed to save profile')
        } finally {
            setSaving(false)
        }
    }

    const handleLogoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return
        setUploading(true)
        try {
            const result = await api.uploadFile('/api/v1/profile/logo', file)
            setLogoUrl(result.logo_url)
            toast.success('Logo uploaded!')
        } catch {
            toast.error('Failed to upload logo')
        } finally {
            setUploading(false)
        }
    }

    return (
        <motion.div
            variants={fadeInUp('restrained')}
            initial="hidden"
            animate="visible"
            className="flex flex-col gap-8 pb-12 max-w-3xl"
        >
            <div>
                <p
                    className="text-[11px] uppercase tracking-[0.2em] font-body mb-2"
                    style={{ color: 'rgba(255,255,255,0.3)' }}
                >
                    Account
                </p>
                <h1
                    className="font-display text-4xl tracking-wide"
                    style={{
                        color: '#c8a960',
                        textShadow: `0 0 40px ${GOLD}0.15)`,
                    }}
                >
                    Settings
                </h1>
                <GoldDivider width="60px" delay={0.3} className="mt-3 !mx-0" />
            </div>

            {loading ? (
                <div className="flex items-center justify-center py-20">
                    <Loader2 size={24} className="animate-spin" style={{ color: '#c8a960' }} />
                </div>
            ) : (
                <>
                    {/* Company Logo */}
                    <div
                        className="p-6 rounded-2xl border"
                        style={{
                            background: 'rgba(255,255,255,0.02)',
                            borderColor: 'rgba(255,255,255,0.06)',
                            backdropFilter: 'blur(12px)',
                        }}
                    >
                        <h2 className="font-display text-lg mb-4" style={{ color: 'rgba(255,255,255,0.92)' }}>
                            Company Logo
                        </h2>
                        <p className="text-xs font-body mb-4" style={{ color: 'rgba(255,255,255,0.4)' }}>
                            This logo appears on your PDF exports. PNG, JPG, or WebP. Max 2MB.
                        </p>
                        <div className="flex items-center gap-6">
                            <div
                                className="w-24 h-24 rounded-xl border-2 border-dashed flex items-center justify-center overflow-hidden"
                                style={{ borderColor: logoUrl ? 'rgba(200,169,96,0.3)' : 'rgba(255,255,255,0.1)' }}
                            >
                                {logoUrl ? (
                                    <img src={logoUrl} alt="Company logo" className="w-full h-full object-contain" />
                                ) : (
                                    <Building2 size={32} style={{ color: 'rgba(255,255,255,0.15)' }} />
                                )}
                            </div>
                            <div>
                                <input
                                    ref={fileInputRef}
                                    type="file"
                                    accept="image/png,image/jpeg,image/webp"
                                    className="hidden"
                                    onChange={handleLogoUpload}
                                />
                                <GoldButton
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => fileInputRef.current?.click()}
                                    disabled={uploading}
                                >
                                    {uploading ? (
                                        <><Loader2 size={14} className="animate-spin" /> Uploading...</>
                                    ) : (
                                        <><Upload size={14} /> Upload Logo</>
                                    )}
                                </GoldButton>
                            </div>
                        </div>
                    </div>

                    {/* Company Info */}
                    <div
                        className="p-6 rounded-2xl border"
                        style={{
                            background: 'rgba(255,255,255,0.02)',
                            borderColor: 'rgba(255,255,255,0.06)',
                            backdropFilter: 'blur(12px)',
                        }}
                    >
                        <h2 className="font-display text-lg mb-4" style={{ color: 'rgba(255,255,255,0.92)' }}>
                            Company Profile
                        </h2>
                        <p className="text-xs font-body mb-6" style={{ color: 'rgba(255,255,255,0.4)' }}>
                            This information appears on your PDF proforma exports.
                        </p>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div className="md:col-span-2">
                                <GlassInput
                                    label="Company Name"
                                    value={companyName}
                                    onChange={(e: any) => setCompanyName(e.target.value)}
                                />
                            </div>
                            <GlassInput
                                label="Phone"
                                value={phone}
                                onChange={(e: any) => setPhone(e.target.value)}
                            />
                            <GlassInput
                                label="Email"
                                value={email}
                                onChange={(e: any) => setEmail(e.target.value)}
                            />
                            <GlassInput
                                label="Website"
                                value={website}
                                onChange={(e: any) => setWebsite(e.target.value)}
                            />
                            <GlassInput
                                label="Tagline (optional)"
                                value={tagline}
                                onChange={(e: any) => setTagline(e.target.value)}
                            />
                        </div>
                        <div className="mt-6 flex justify-end">
                            <GoldButton onClick={handleSave} disabled={saving} loading={saving}>
                                {saving ? 'Saving...' : 'Save Profile'}
                            </GoldButton>
                        </div>
                    </div>
                </>
            )}
        </motion.div>
    )
}
