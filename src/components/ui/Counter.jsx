import { useRef } from 'react'
import { gsap, useGSAP } from '../../lib/gsap'

// Counts up to `value` the first time it scrolls into view. Screen readers get
// the final number straight away.
export default function Counter({ value, decimals = 0, suffix = '' }) {
  const node = useRef(null)

  useGSAP(
    () => {
      const show = (n) => {
        if (node.current) node.current.textContent = n.toFixed(decimals) + suffix
      }
      const mm = gsap.matchMedia()
      mm.add('(prefers-reduced-motion: reduce)', () => show(value))
      mm.add('(prefers-reduced-motion: no-preference)', () => {
        const state = { n: 0 }
        gsap.to(state, {
          n: value,
          duration: 1.8,
          ease: 'power2.out',
          scrollTrigger: { trigger: node.current, start: 'top 90%', once: true },
          onUpdate: () => show(state.n),
        })
      })
    },
    { dependencies: [value, decimals, suffix] },
  )

  return (
    <>
      <span ref={node} aria-hidden="true">
        {`${(0).toFixed(decimals)}${suffix}`}
      </span>
      <span className="sr-only">{`${value}${suffix}`}</span>
    </>
  )
}
