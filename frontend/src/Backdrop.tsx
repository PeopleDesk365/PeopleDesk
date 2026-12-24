import { useEffect, useRef, type CSSProperties } from 'react'

// Full-screen snowfall behind every page. Flakes near the cursor get pushed aside and
// drift back to their path once it moves on.
const FLAKE_COUNT = 150
const PUSH_RADIUS = 120 // px around the cursor that pushes flakes away
const PUSH_STRENGTH = 0.6
// Pull back toward the path. Kept weak so the push wins near the cursor: flakes clear a
// ~90px gap around it and drift back over about a second once it moves on.
const SPRING = 0.002
const DAMPING = 0.9

// No Astryx part draws on a canvas, so it is styled directly, with theme tokens only:
// the page's black behind, and the primary text color (read back below) for the flakes.
const canvasStyle: CSSProperties = {
  position: 'fixed',
  inset: 0,
  width: '100%',
  height: '100%',
  zIndex: -1,
  pointerEvents: 'none',
  backgroundColor: 'var(--color-background-body)',
  color: 'var(--color-text-primary)',
}

type Flake = {
  x: number // position on its falling path
  y: number
  dx: number // offset from the path, from cursor pushes
  dy: number
  vx: number // velocity of that offset
  vy: number
  radius: number
  speed: number
  sway: number
  alpha: number
}

export default function Backdrop() {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current!
    const context = canvas.getContext('2d')!
    const color = getComputedStyle(canvas).color
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let width = 0
    let height = 0
    let pointer: { x: number; y: number } | null = null
    let frame = 0
    let last = performance.now()

    const resize = () => {
      const ratio = window.devicePixelRatio || 1
      width = window.innerWidth
      height = window.innerHeight
      canvas.width = width * ratio
      canvas.height = height * ratio
      context.setTransform(ratio, 0, 0, ratio, 0, 0)
    }

    const newFlake = (y: number): Flake => {
      const radius = 0.6 + Math.random() * 1.8
      return {
        x: Math.random() * width,
        y,
        dx: 0,
        dy: 0,
        vx: 0,
        vy: 0,
        radius,
        speed: 0.15 + radius * 0.25, // bigger flakes read as closer, so they fall faster
        sway: Math.random() * Math.PI * 2,
        alpha: 0.3 + Math.random() * 0.6,
      }
    }

    const draw = () => {
      context.clearRect(0, 0, width, height)
      context.fillStyle = color
      for (const flake of flakes) {
        context.globalAlpha = flake.alpha
        context.beginPath()
        context.arc(flake.x + flake.dx, flake.y + flake.dy, flake.radius, 0, Math.PI * 2)
        context.fill()
      }
    }

    const step = (now: number) => {
      // Motion is scaled by elapsed time (1 = one 60 fps frame), capped so a tab that was
      // hidden (the browser pauses animation frames there) doesn't jump on return.
      const t = Math.min((now - last) / 16.7, 3)
      const damping = DAMPING ** t
      last = now
      for (const flake of flakes) {
        flake.y += flake.speed * t
        flake.x += Math.sin(now / 1500 + flake.sway) * 0.2 * t
        if (pointer) {
          const ox = flake.x + flake.dx - pointer.x
          const oy = flake.y + flake.dy - pointer.y
          const distance = Math.hypot(ox, oy)
          if (distance > 0 && distance < PUSH_RADIUS) {
            const force = (1 - distance / PUSH_RADIUS) * PUSH_STRENGTH * t
            flake.vx += (ox / distance) * force
            flake.vy += (oy / distance) * force
          }
        }
        flake.vx = (flake.vx - flake.dx * SPRING * t) * damping
        flake.vy = (flake.vy - flake.dy * SPRING * t) * damping
        flake.dx += flake.vx * t
        flake.dy += flake.vy * t
        if (flake.y - flake.radius > height) Object.assign(flake, newFlake(-flake.radius))
      }
    }

    const loop = (now: number) => {
      step(now)
      draw()
      frame = requestAnimationFrame(loop)
    }

    resize()
    const flakes = Array.from({ length: FLAKE_COUNT }, () => newFlake(Math.random() * height))

    const onPointerMove = (event: PointerEvent) => {
      pointer = { x: event.clientX, y: event.clientY }
    }
    const onPointerOut = (event: PointerEvent) => {
      if (!event.relatedTarget) pointer = null // left the window
    }
    const onResize = () => {
      resize()
      if (reduceMotion) draw()
    }

    window.addEventListener('pointermove', onPointerMove)
    window.addEventListener('pointerout', onPointerOut)
    window.addEventListener('resize', onResize)
    // Reduced motion: the same flakes, standing still.
    if (reduceMotion) draw()
    else frame = requestAnimationFrame(loop)

    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('pointermove', onPointerMove)
      window.removeEventListener('pointerout', onPointerOut)
      window.removeEventListener('resize', onResize)
    }
  }, [])

  return <canvas ref={canvasRef} style={canvasStyle} aria-hidden="true" />
}
