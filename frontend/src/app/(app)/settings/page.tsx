'use client'

import { useState, useRef, useEffect } from 'react'
import { motion } from 'framer-motion'
import { fadeInUp, GOLD } from '@/lib/motion'
import { GoldDivider } from '@/components/ui/GoldDivider'
import { GlassInput } from '@/components/ui/GlassInput'
import { GoldButton } from '@/components/ui/GoldButton'
import { Upload, Building2, Loader2 } from 'lucide-react'
import { api } from '@/lib/api'
import { toast } from 'sonner'

interface ProfileData {
    company_name: string
    logo_url: string
    phone: string
    email: string
    website: string
    address: string
    tagline: string
}

const EMPTY_PROFILE: ProfileData = {
    company_name: '',
    logo_url: '',
    phone: '',
    email: '',
    website: '',
    address: '',
    tagline: '',
}

export default function SettingsPage() {
    const [profile, setProfile] = useState<ProfileData>(EMPTY_PROFILE)
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)
    const [uploading, setUploading] = useState(false)
    const fileRef = useRef<HTMLInputElement>(null)

    useEffect(() => {
        api.get('/api/v1/profile')
            .then((data) => {
                if (data) {
                    setProfile({
                        company_name: data.company_name || '',
                        logo_url: data.logo_url || '',
                        phone: data.phone || '',
                        email: data.email || '',
                        website: data.website || '',
                        address: data.address || '',
                        tagline: data.tagline || '',
                    })
                }
            })
            .catch(() => {})
            .finally(() => setLoading(false))
    }, [])

    function update(field: keyof ProfileData, value: string) {
        setProfile((prev) => ({ ...prev, [field]: value }))
    }

    async function handleLogoUpload(file: File) {
        if (!file.type.startsWith('image/')) {
            toast.error('Please upload an image file')
            return
        }
        setUploading(true)
        try {
            const res = await api.uploadFile('/api/v1/profile/logo', file)
            update('logo_url', res.logo_url)
            toast.success('Logo uploaded')
        } catch (err: any) {
            toast.error(err.message || 'Upload failed')
        } finally {
            setUploading(false)
        }
    }

    async function handleSave() {
        setSaving(true)
        try {
            await api.put('/api/v1/profile', profile)
            toast.success('Profile saved')
        } catch (err: any) {
            toast.error(err.message || 'Failed to save')
        } finally {
            setSaving(false)
        }
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center py-20">
                <Loader2 className="w-6 h-6 animate-spin" style={{ color: GOLD }} />
            </div>
        )
    }

    return (
        <motion.div
            variants={fadeInUp('restrained')}
            initial="hidden"
            animate="visible"
            className="flex flex-col gap-8 pb-12 max-w-2xl"
        >
            {/* HEADER */}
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
                    Company Profile
                </h1>
                <GoldDivider width="60px" delay={0.3} className="mt-3 !mx-0" />
                <p className="text-sm font-body mt-3" style={{ color: 'rgba(255,255,255,0.4)' }}>
                    This information appears on your exported PDF proformas.
                </p>
            </div>

            {/* LOGO UPLOAD */}
            <div
                className="rounded-2xl border p-6"
                style={{
                    background: 'rgba(255,255,255,0.02)',
                    borderColor: 'rgba(255,255,255,0.06)',
                    backdropFilter: 'blur(12px)',
                }}
            >
                <h2 className="font-display text-lg mb-4" style={{ color: 'rgba(255,255,255,0.85)' }}>
                    Company Logo
                </h2>
                <div className="flex items-center gap-6">
                    <div
                        className="w-24 h-24 rounded-xl border flex items-center justify-center overflow-hidden flex-shrink-0"
                        style={{
                            borderColor: 'rgba(255,255,255,0.08)',
                            background: 'rgba(255,255,255,0.03)',
                        }}
                    >
                        {profile.logo_url ? (
                            <img
                                src={profile.logo_url}
                                alt="Company logo"
                                className="w-full h-full object-contain"
                            />
                        ) : (
                            <Building2 size={32} style={{ color: 'rgba(255,255,255,0.15)' }} />
                        )}
                    </div>
                    <div className="flex flex-col gap-2">
                        <input
                            ref={fileRef}
                            type="file"
                            accept="image/*"
                            className="hidden"
                            onChange={(e) => {
                                const f = e.target.files?.[0]
                                if (f) handleLogoUpload(f)
                            }}
                        />
                        <button
                            onClick={() => fileRef.current?.click()}
                            disabled={uploading}
                            className="flex items-center gap-2 text-sm px-4 py-2 rounded-lg border transition-all duration-200"
                            style={{
                                color: uploading ? 'rgba(255,255,255,0.3)' : 'rgba(255,255,255,0.85)',
                                background: 'rgba(255,255,255,0.04)',
                                borderColor: 'rgba(255,255,255,0.08)',
                                cursor: uploading ? 'wait' : 'pointer',
                            }}
                            onMouseEnter={(e) => {
                                if (!uploading) (e.currentTarget as HTMLElement).style.borderColor = `${GOLD}0.3)`
                            }}
                            onMouseLeave={(e) => {
                                (e.currentTarget as HTMLElement).style.borderColor = 'rgba(255,255,255,0.08)'
                            }}
                        >
                            {uploading ? <Loader2 size={14} className="animate-spin" /> : <Upload size={14} />}
                            {uploading ? 'Uploading...' : 'Upload Logo'}
                        </button>
                        <p className="text-[11px] font-body" style={{ color: 'rgba(255,255,255,0.3)' }}>
                            PNG, JPG, or SVG. Recommended 200x200px.
                        </p>
                    </div>
                </div>
            </div>

            {/* FORM FIELDS */}
            <div
                className="rounded-2xl border p-6"
                style={{
                    background: 'rgba(255,255,255,0.02)',
                    borderColor: 'rgba(255,255,255,0.06)',
                    backdropFilter: 'blur(12px)',
                }}
            >
                <h2 className="font-display text-lg mb-6" style={{ color: 'rgba(255,255,255,0.85)' }}>
                    Company Details
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-5">
                    <div className="md:col-span-2">
                        <GlassInput
                            label="Company Name"
                            value={profile.company_name}
                            onChange={(e) => update('company_name', e.target.value)}
                            placeholder="e.g. Apex Capital Group"
                        />
                    </div>
                    <GlassInput
                        label="Phone"
                        type="tel"
                        value={profile.phone}
                        onChange={(e) => update('phone', e.target.value)}
                        placeholder="(555) 123-4567"
                    />
                    <GlassInput
                        label="Email"
                        type="email"
                        value={profile.email}
                        onChange={(e) => update('email', e.target.value)}
                        placeholder="info@company.com"
                    />
                    <GlassInput
                        label="Website"
                        value={profile.website}
                        onChange={(e) => update('website', e.target.value)}
                        placeholder="https://company.com"
                    />
                    <GlassInput
                        label="Address"
                        value={profile.address}
                        onChange={(e) => update('address', e.target.value)}
                        placeholder="500 Park Ave, Suite 200, New York, NY 10022"
                    />
                    <div className="md:col-span-2">
                        <GlassInput
                            label="Tagline"
                            value={profile.tagline}
                            onChange={(e) => update('tagline', e.target.value)}
                            placeholder="Real Estate Investment & Development"
                        />
                    </div>
                </div>
            </div>

            {/* SAVE */}
            <div className="flex justify-end">
                <GoldButton onClick={handleSave} disabled={saving}>
                    {saving ? (
                        <>
                            <Loader2 size={14} className="animate-spin" />
                            Saving...
                        </>
                    ) : (
                        'Save Profile'
                    )}
                </GoldButton>
            </div>
        </motion.div>
    )
}
