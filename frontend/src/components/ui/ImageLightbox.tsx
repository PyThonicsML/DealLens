'use client'

import { useState, useEffect, useCallback } from 'react'
import { X, ChevronLeft, ChevronRight } from 'lucide-react'

interface ImageLightboxProps {
    images: string[]
    initialIndex: number
    onClose: () => void
}

export function ImageLightbox({ images, initialIndex, onClose }: ImageLightboxProps) {
    const [currentIndex, setCurrentIndex] = useState(initialIndex)

    const goNext = useCallback(() => {
        setCurrentIndex(prev => (prev + 1) % images.length)
    }, [images.length])

    const goPrev = useCallback(() => {
        setCurrentIndex(prev => (prev - 1 + images.length) % images.length)
    }, [images.length])

    useEffect(() => {
        const handleKey = (e: KeyboardEvent) => {
            if (e.key === 'Escape') onClose()
            if (e.key === 'ArrowRight') goNext()
            if (e.key === 'ArrowLeft') goPrev()
        }
        window.addEventListener('keydown', handleKey)
        return () => window.removeEventListener('keydown', handleKey)
    }, [onClose, goNext, goPrev])

    return (
        <div
            className="fixed inset-0 z-[9999] flex items-center justify-center no-print"
            style={{ background: 'rgba(0,0,0,0.95)' }}
            onClick={onClose}
        >
            {/* Close button */}
            <button
                onClick={onClose}
                className="absolute top-4 right-4 w-10 h-10 rounded-full flex items-center justify-center transition-colors cursor-pointer"
                style={{ background: 'rgba(255,255,255,0.1)', color: '#FFFFFF' }}
            >
                <X size={20} />
            </button>

            {/* Counter */}
            <div
                className="absolute top-4 left-1/2 -translate-x-1/2 px-3 py-1 rounded-full text-xs font-mono"
                style={{ background: 'rgba(255,255,255,0.1)', color: '#FFFFFF' }}
            >
                {currentIndex + 1} / {images.length}
            </div>

            {/* Previous arrow */}
            {images.length > 1 && (
                <button
                    onClick={(e) => { e.stopPropagation(); goPrev() }}
                    className="absolute left-4 w-10 h-10 rounded-full flex items-center justify-center transition-colors cursor-pointer"
                    style={{ background: 'rgba(255,255,255,0.1)', color: '#FFFFFF' }}
                >
                    <ChevronLeft size={24} />
                </button>
            )}

            {/* Image */}
            <img
                src={images[currentIndex]}
                alt={`Property photo ${currentIndex + 1}`}
                className="max-w-[85vw] max-h-[85vh] object-contain rounded-lg"
                onClick={(e) => e.stopPropagation()}
            />

            {/* Next arrow */}
            {images.length > 1 && (
                <button
                    onClick={(e) => { e.stopPropagation(); goNext() }}
                    className="absolute right-4 w-10 h-10 rounded-full flex items-center justify-center transition-colors cursor-pointer"
                    style={{ background: 'rgba(255,255,255,0.1)', color: '#FFFFFF' }}
                >
                    <ChevronRight size={24} />
                </button>
            )}

            {/* Thumbnail strip */}
            {images.length > 1 && (
                <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex gap-2">
                    {images.map((url, idx) => (
                        <button
                            key={idx}
                            onClick={(e) => { e.stopPropagation(); setCurrentIndex(idx) }}
                            className="w-12 h-12 rounded-lg overflow-hidden border-2 transition-all cursor-pointer"
                            style={{
                                borderColor: idx === currentIndex ? '#c8a960' : 'rgba(255,255,255,0.2)',
                                opacity: idx === currentIndex ? 1 : 0.6,
                            }}
                        >
                            <img src={url} alt="" className="w-full h-full object-cover" />
                        </button>
                    ))}
                </div>
            )}
        </div>
    )
}
