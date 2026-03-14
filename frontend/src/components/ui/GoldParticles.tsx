'use client'

import { useEffect, useRef } from 'react'

interface Particle {
  x: number
  y: number
  size: number
  speed: number
  opacity: number
  drift: number
  phase: number
}

export function GoldParticles({ count = 40, className = '' }: { count?: number; className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const particlesRef = useRef<Particle[]>([])
  const animRef = useRef<number>(0)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const resize = () => {
      const rect = canvas.parentElement?.getBoundingClientRect()
      if (!rect) return
      canvas.width = rect.width * window.devicePixelRatio
      canvas.height = rect.height * window.devicePixelRatio
      canvas.style.width = `${rect.width}px`
      canvas.style.height = `${rect.height}px`
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio)
    }

    resize()

    // Initialize particles
    const rect = canvas.parentElement?.getBoundingClientRect()
    const w = rect?.width ?? 1200
    const h = rect?.height ?? 800

    particlesRef.current = Array.from({ length: count }, () => ({
      x: Math.random() * w,
      y: Math.random() * h,
      size: Math.random() * 2 + 0.5,
      speed: Math.random() * 0.3 + 0.1,
      opacity: Math.random() * 0.5 + 0.1,
      drift: (Math.random() - 0.5) * 0.3,
      phase: Math.random() * Math.PI * 2,
    }))

    let time = 0

    function animate() {
      if (!ctx || !canvas) return
      const cw = canvas.width / window.devicePixelRatio
      const ch = canvas.height / window.devicePixelRatio

      ctx.clearRect(0, 0, cw, ch)
      time += 0.01

      for (const p of particlesRef.current) {
        p.y -= p.speed
        p.x += p.drift + Math.sin(time + p.phase) * 0.15

        // Wrap around
        if (p.y < -10) {
          p.y = ch + 10
          p.x = Math.random() * cw
        }
        if (p.x < -10) p.x = cw + 10
        if (p.x > cw + 10) p.x = -10

        // Pulsing opacity
        const pulse = Math.sin(time * 2 + p.phase) * 0.15
        const alpha = Math.max(0, p.opacity + pulse)

        ctx.beginPath()
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2)
        ctx.fillStyle = `rgba(200, 169, 96, ${alpha})`
        ctx.fill()

        // Glow for larger particles
        if (p.size > 1.2) {
          ctx.beginPath()
          ctx.arc(p.x, p.y, p.size * 3, 0, Math.PI * 2)
          ctx.fillStyle = `rgba(200, 169, 96, ${alpha * 0.15})`
          ctx.fill()
        }
      }

      animRef.current = requestAnimationFrame(animate)
    }

    animate()

    window.addEventListener('resize', resize)
    return () => {
      window.removeEventListener('resize', resize)
      cancelAnimationFrame(animRef.current)
    }
  }, [count])

  return (
    <canvas
      ref={canvasRef}
      className={`absolute inset-0 pointer-events-none ${className}`}
      style={{ zIndex: 1 }}
    />
  )
}
