'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Trash2, Pencil, X, Check } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { GoldButton } from '@/components/ui/GoldButton'
import { api } from '@/lib/api'
import { staggerContainer } from '@/lib/motion'
import { toast } from 'sonner'

function formatNoteDate(iso: string): string {
    const d = new Date(iso)
    return `${d.getMonth() + 1}/${d.getDate()}/${String(d.getFullYear()).slice(-2)}`
}

function formatNoteTime(iso: string): string {
    const d = new Date(iso)
    return d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
}

interface NotesTabProps {
    dealId: string
    onCountChange?: (n: number) => void
}

export default function NotesTab({ dealId, onCountChange }: NotesTabProps) {
    const qc = useQueryClient()
    const [content, setContent] = useState('')
    const [isSaving, setIsSaving] = useState(false)
    const [editingId, setEditingId] = useState<string | null>(null)
    const [editContent, setEditContent] = useState('')

    const { data: notes = [], isLoading } = useQuery({
        queryKey: ['dealNotes', dealId],
        queryFn: () => api.get(`/api/v1/deals/${dealId}/notes`),
    })

    // Update count whenever notes changes
    if (onCountChange && notes.length !== undefined) {
        queueMicrotask(() => onCountChange(notes.length))
    }

    const deleteMutation = useMutation({
        mutationFn: (noteId: string) => api.delete(`/api/v1/deals/${dealId}/notes/${noteId}`),
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['dealNotes', dealId] })
            toast.success('Note deleted')
        },
        onError: () => toast.error('Failed to delete note'),
    })

    const handleSave = async () => {
        if (!content.trim()) return
        setIsSaving(true)
        try {
            await api.post(`/api/v1/deals/${dealId}/notes`, { content: content.trim() })
            setContent('')
            qc.invalidateQueries({ queryKey: ['dealNotes', dealId] })
            toast.success('Note saved')
        } catch (err: any) {
            toast.error(err.message || 'Failed to save note')
        } finally {
            setIsSaving(false)
        }
    }

    const handleEditSave = async (noteId: string) => {
        if (!editContent.trim()) return
        try {
            await api.put(`/api/v1/deals/${dealId}/notes/${noteId}`, { content: editContent.trim() })
            setEditingId(null)
            setEditContent('')
            qc.invalidateQueries({ queryKey: ['dealNotes', dealId] })
            toast.success('Note updated')
        } catch (err: any) {
            toast.error(err.message || 'Failed to update note')
        }
    }

    const startEdit = (note: any) => {
        setEditingId(note.id)
        setEditContent(note.content)
    }

    const cancelEdit = () => {
        setEditingId(null)
        setEditContent('')
    }

    return (
        <motion.div
            variants={staggerContainer(0.05)}
            initial="hidden"
            animate="visible"
            className="space-y-6 mt-6"
        >
            {/* Header */}
            <h3 className="text-lg font-display" style={{ color: '#1A1A1A' }}>
                Deal notes
            </h3>

            {/* Input area */}
            <div
                className="rounded-2xl border p-5"
                style={{ background: '#FFFFFF', borderColor: '#E8E0C8' }}
            >
                <textarea
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    onKeyDown={(e) => {
                        if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) handleSave()
                    }}
                    placeholder="Add a note..."
                    rows={3}
                    className="w-full resize-none text-sm font-body outline-none bg-transparent placeholder:text-[#AAAAAA]"
                    style={{ color: '#1A1A1A' }}
                />
                <div className="flex justify-end mt-3">
                    <GoldButton
                        size="sm"
                        loading={isSaving}
                        disabled={!content.trim()}
                        onClick={handleSave}
                    >
                        Save note
                    </GoldButton>
                </div>
            </div>

            {/* Notes timeline */}
            {isLoading ? (
                <div className="space-y-4">
                    {[1, 2].map((i) => (
                        <div
                            key={i}
                            className="h-20 rounded-xl animate-pulse"
                            style={{ background: '#F8F7F4' }}
                        />
                    ))}
                </div>
            ) : notes.length === 0 ? (
                <div className="py-8 text-center">
                    <p className="text-sm font-body" style={{ color: '#8A8A8A' }}>
                        No notes yet. Start documenting your deal journey.
                    </p>
                </div>
            ) : (
                <div className="space-y-0">
                    <AnimatePresence>
                        {notes.map((note: any, idx: number) => (
                            <motion.div
                                key={note.id}
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, height: 0 }}
                                transition={{ duration: 0.2 }}
                                className="flex gap-5"
                            >
                                {/* Left: timestamp */}
                                <div className="shrink-0 pt-1 w-20 text-right">
                                    <p className="text-[12px] font-body font-medium leading-tight" style={{ color: '#6B6B6B' }}>
                                        {formatNoteDate(note.created_at)}
                                    </p>
                                    <p className="text-[11px] font-mono leading-tight" style={{ color: '#C8A960' }}>
                                        {formatNoteTime(note.created_at)}
                                    </p>
                                </div>

                                {/* Timeline dot + line */}
                                <div className="flex flex-col items-center pt-2">
                                    <div
                                        className="w-2.5 h-2.5 rounded-full shrink-0"
                                        style={{ background: '#C8A960' }}
                                    />
                                    {idx < notes.length - 1 && (
                                        <div className="flex-1 w-px mt-1" style={{ background: '#E8E0C8' }} />
                                    )}
                                </div>

                                {/* Right: note content */}
                                <div
                                    className="flex-1 rounded-xl border px-5 py-4 mb-4"
                                    style={{
                                        background: '#FFFFFF',
                                        borderColor: '#E8E0C8',
                                        boxShadow: '0 1px 3px rgba(0,0,0,0.03)',
                                    }}
                                >
                                    {editingId === note.id ? (
                                        /* Edit mode */
                                        <div>
                                            <textarea
                                                value={editContent}
                                                onChange={(e) => setEditContent(e.target.value)}
                                                onKeyDown={(e) => {
                                                    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) handleEditSave(note.id)
                                                    if (e.key === 'Escape') cancelEdit()
                                                }}
                                                rows={3}
                                                autoFocus
                                                className="w-full resize-none text-sm font-body outline-none bg-transparent"
                                                style={{ color: '#1A1A1A' }}
                                            />
                                            <div className="flex items-center gap-2 mt-2">
                                                <button
                                                    onClick={() => handleEditSave(note.id)}
                                                    className="flex items-center gap-1 text-[11px] font-body px-2 py-1 rounded-md transition-colors"
                                                    style={{ color: '#2E7D32', background: 'rgba(46,125,50,0.08)' }}
                                                >
                                                    <Check size={11} />
                                                    Save
                                                </button>
                                                <button
                                                    onClick={cancelEdit}
                                                    className="flex items-center gap-1 text-[11px] font-body px-2 py-1 rounded-md transition-colors"
                                                    style={{ color: '#8A8A8A' }}
                                                >
                                                    <X size={11} />
                                                    Cancel
                                                </button>
                                            </div>
                                        </div>
                                    ) : (
                                        /* View mode */
                                        <div>
                                            <p className="text-sm font-body whitespace-pre-wrap leading-relaxed" style={{ color: '#1A1A1A' }}>
                                                {note.content}
                                            </p>
                                            <div className="flex items-center gap-3 mt-3">
                                                <button
                                                    onClick={() => startEdit(note)}
                                                    className="flex items-center gap-1 text-[11px] font-body transition-colors"
                                                    style={{ color: '#C8A960' }}
                                                >
                                                    <Pencil size={11} />
                                                    Edit
                                                </button>
                                                <button
                                                    onClick={() => deleteMutation.mutate(note.id)}
                                                    className="flex items-center gap-1 text-[11px] font-body transition-colors"
                                                    style={{ color: '#C62828' }}
                                                >
                                                    <Trash2 size={11} />
                                                    Delete
                                                </button>
                                            </div>
                                        </div>
                                    )}
                                </div>
                            </motion.div>
                        ))}
                    </AnimatePresence>
                </div>
            )}
        </motion.div>
    )
}
