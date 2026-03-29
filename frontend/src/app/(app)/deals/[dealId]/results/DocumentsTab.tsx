'use client'

import { useRef, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Upload, Trash2, Eye } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { GoldButton } from '@/components/ui/GoldButton'
import { api } from '@/lib/api'
import { fadeInUp, staggerContainer } from '@/lib/motion'
import { toast } from 'sonner'

const FILE_TYPE_BADGES: Record<string, { label: string; bg: string; color: string }> = {
    'application/pdf': { label: 'OM', bg: '#C8296018', color: '#C82960' },
    'application/msword': { label: 'DOC', bg: '#1565C018', color: '#1565C0' },
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': { label: 'DOCX', bg: '#1565C018', color: '#1565C0' },
    'application/vnd.ms-excel': { label: 'XLS', bg: '#2E7D3218', color: '#2E7D32' },
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': { label: 'XLSX', bg: '#2E7D3218', color: '#2E7D32' },
    'image/jpeg': { label: 'JPG', bg: '#6B6B6B18', color: '#6B6B6B' },
    'image/png': { label: 'PNG', bg: '#6B6B6B18', color: '#6B6B6B' },
}

function formatFileSize(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function formatDocDate(iso: string): string {
    const d = new Date(iso)
    return `${d.getMonth() + 1}/${d.getDate()}/${String(d.getFullYear()).slice(-2)}`
}

function getDocTypeLabel(filename: string, mimeType: string): string {
    const badge = FILE_TYPE_BADGES[mimeType]
    if (badge) {
        // For PDFs, try to infer the type from filename
        if (mimeType === 'application/pdf') {
            const lower = filename.toLowerCase()
            if (lower.includes('om') || lower.includes('offering') || lower.includes('memorandum')) return 'OM'
            if (lower.includes('appraisal') || lower.includes('apr')) return 'APR'
            if (lower.includes('term') && lower.includes('sheet')) return 'TSH'
            if (lower.includes('inspect')) return 'INS'
            if (lower.includes('survey')) return 'SRV'
            if (lower.includes('title')) return 'TTL'
            if (lower.includes('environment') || lower.includes('phase')) return 'ENV'
            return 'PDF'
        }
        return badge.label
    }
    return 'FILE'
}

function getDocTypeBadgeStyle(mimeType: string): { bg: string; color: string } {
    return FILE_TYPE_BADGES[mimeType] || { bg: '#99999918', color: '#999999' }
}

interface DocumentsTabProps {
    dealId: string
    onCountChange?: (n: number) => void
}

export default function DocumentsTab({ dealId, onCountChange }: DocumentsTabProps) {
    const qc = useQueryClient()
    const fileInputRef = useRef<HTMLInputElement>(null)
    const [isUploading, setIsUploading] = useState(false)

    const { data: docs = [], isLoading } = useQuery({
        queryKey: ['dealDocuments', dealId],
        queryFn: () => api.get(`/api/v1/deals/${dealId}/documents`),
    })

    // Update count whenever docs changes
    if (onCountChange && docs.length !== undefined) {
        // Use a microtask to avoid updating parent during render
        queueMicrotask(() => onCountChange(docs.length))
    }

    const deleteMutation = useMutation({
        mutationFn: (docId: string) => api.delete(`/api/v1/deals/${dealId}/documents/${docId}`),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['dealDocuments', dealId] })
            toast.success('Document deleted')
        },
        onError: () => toast.error('Failed to delete document'),
    })

    const handleView = async (docId: string) => {
        try {
            const res = await api.get(`/api/v1/deals/${dealId}/documents/${docId}/url`)
            window.open(res.url, '_blank')
        } catch {
            toast.error('Could not open document')
        }
    }

    const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return
        e.target.value = ''

        if (file.size > 25 * 1024 * 1024) {
            toast.error('File exceeds 25MB limit')
            return
        }

        setIsUploading(true)
        try {
            await api.uploadFile(`/api/v1/deals/${dealId}/documents`, file)
            qc.invalidateQueries({ queryKey: ['dealDocuments', dealId] })
            toast.success(`${file.name} uploaded`)
        } catch (err: any) {
            toast.error(err.message || 'Upload failed')
        } finally {
            setIsUploading(false)
        }
    }

    return (
        <motion.div
            variants={staggerContainer(0.05)}
            initial="hidden"
            animate="visible"
            className="space-y-4 mt-6"
        >
            {/* Header row */}
            <div className="flex items-center justify-between">
                <h3 className="text-lg font-display" style={{ color: '#1A1A1A' }}>
                    Deal documents
                </h3>
                <GoldButton
                    size="sm"
                    loading={isUploading}
                    onClick={() => fileInputRef.current?.click()}
                >
                    <Upload size={14} />
                    Upload document
                </GoldButton>
                <input
                    ref={fileInputRef}
                    type="file"
                    accept=".pdf,.doc,.docx,.xls,.xlsx,.jpg,.jpeg,.png"
                    className="hidden"
                    onChange={handleFileChange}
                />
            </div>

            {/* Document list */}
            <div
                className="rounded-2xl border overflow-hidden"
                style={{ background: '#FFFFFF', borderColor: '#E8E0C8' }}
            >
                {isLoading ? (
                    <div className="p-6 space-y-3">
                        {[1, 2, 3].map((i) => (
                            <div
                                key={i}
                                className="h-16 rounded-xl animate-pulse"
                                style={{ background: '#F8F7F4' }}
                            />
                        ))}
                    </div>
                ) : docs.length === 0 ? (
                    <div className="p-12 text-center">
                        <p className="text-sm font-body" style={{ color: '#8A8A8A' }}>
                            No documents yet. Upload OMs, appraisals, term sheets, and more.
                        </p>
                    </div>
                ) : (
                    <div className="divide-y" style={{ borderColor: '#F0EDE6' }}>
                        <AnimatePresence>
                            {docs.map((doc: any) => {
                                const badgeLabel = getDocTypeLabel(doc.filename, doc.file_type)
                                const badgeStyle = getDocTypeBadgeStyle(doc.file_type)
                                return (
                                    <motion.div
                                        key={doc.id}
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        exit={{ opacity: 0, height: 0 }}
                                        transition={{ duration: 0.2 }}
                                        className="flex items-center gap-4 px-6 py-4"
                                    >
                                        {/* Type badge */}
                                        <span
                                            className="text-[11px] font-mono font-bold px-2.5 py-1.5 rounded-lg shrink-0"
                                            style={{ background: badgeStyle.bg, color: badgeStyle.color }}
                                        >
                                            {badgeLabel}
                                        </span>

                                        {/* File info */}
                                        <div className="flex-1 min-w-0">
                                            <p className="text-sm font-body font-medium truncate" style={{ color: '#1A1A1A' }}>
                                                {doc.filename}
                                            </p>
                                            <p className="text-[11px] font-body" style={{ color: '#8A8A8A' }}>
                                                {formatFileSize(doc.file_size)} · Uploaded {formatDocDate(doc.uploaded_at)}
                                            </p>
                                        </div>

                                        {/* Actions */}
                                        <div className="flex items-center gap-2 shrink-0">
                                            <button
                                                onClick={() => handleView(doc.id)}
                                                className="text-sm font-body transition-colors duration-150 hover:opacity-70"
                                                style={{ color: '#C8A960' }}
                                            >
                                                View
                                            </button>
                                            <button
                                                onClick={() => deleteMutation.mutate(doc.id)}
                                                className="text-sm font-body transition-colors duration-150 hover:opacity-70"
                                                style={{ color: '#C62828' }}
                                            >
                                                Delete
                                            </button>
                                        </div>
                                    </motion.div>
                                )
                            })}
                        </AnimatePresence>
                    </div>
                )}
            </div>

            {/* Accepted types note */}
            <p className="text-[11px] font-body text-center" style={{ color: '#AAAAAA' }}>
                Accepted: PDF, DOC, DOCX, XLS, XLSX, JPG, PNG. Max 25 MB per file.
            </p>
        </motion.div>
    )
}
