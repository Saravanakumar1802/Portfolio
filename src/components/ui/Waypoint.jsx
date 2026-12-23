import { useRef } from 'react'
import { gsap, useGSAP } from '../../lib/gsap'
import { useLiveWorld } from '../../hooks/useLiveWorld'
import { STOPS } from '../../data/trip'

// The ride between two sections: a clear stretch of page while the camera
// flies on, with a caption naming the part of the computer ahead.
export default function Waypoint({ to, className = 'h-[95svh]' }) {
  const root = useRef(null)
  const live = useLiveWorld()

  useGSAP(
    () => {
      if (!live) return
      gsap
        .timeline({
          defaults: { ease: 'none' },
          scrollTrigger: { trigger: root.current, start: 'top 62%', end: 'bottom 78%', scrub: 0.4 },
        })
        .fromTo('.waypoint-caption', { autoAlpha: 0, y: 26 }, { autoAlpha: 1, y: 0, duration: 0.25 }, 0)
        .to('.waypoint-caption', { autoAlpha: 0, y: -26, duration: 0.25 }, 0.75)
    },
    { scope: root, dependencies: [live], revertOnUpdate: true },
  )

  if (!live) return null
  const { part, line } = STOPS[to]
  return (
    <div ref={root} className={`pointer-events-none overflow-x-clip ${className}`}>
      <div className="sticky top-[58svh]">
        <div className="section-shell">
          <div className="waypoint-caption scene-caption on-scene invisible max-w-md">
            <p className="display text-4xl text-ink sm:text-5xl">{part}</p>
            <p className="mt-3 text-pretty text-lg leading-relaxed text-ink/80">{line}</p>
          </div>
        </div>
      </div>
    </div>
  )
}
