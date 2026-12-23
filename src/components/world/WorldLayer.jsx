import { Suspense, lazy, useEffect, useRef } from 'react'
import { watchLayout } from '../../lib/journey'
import { loadScene } from '../../lib/sceneLoader'
import { frame, studio, useStudio } from '../../lib/store'
import { useInViewport } from '../../hooks/useInViewport'
import { ScrollTrigger } from '../../lib/gsap'
import { touchBoard } from '../../three/world/worlds'
import Safely from './Safely'

const World = lazy(loadScene)

// Everything on the page that is not a window onto the scene.
const SOLID =
  'a, button, input, textarea, label, dialog, footer, .glass, .os-window, .sticky-note, .tilt-card, .launch-tile, .reel-panel, .chat-window'

const toView = (event) => ({
  x: (event.clientX / window.innerWidth) * 2 - 1,
  y: 1 - (event.clientY / window.innerHeight) * 2,
})

// One canvas for the whole page, fixed behind the content: the studio at the
// top, the inside of the computer further down. Visitors who prefer reduced
// motion get the studio as a still picture at the top of the page instead.
export default function WorldLayer({ reducedMotion }) {
  const layer = useRef(null)
  const webgl = useStudio((s) => s.webgl)
  // Out of view it stops drawing. Merely touching the edge, as after a jump to
  // the section below, does not count.
  const inView = useInViewport(layer, { margin: '-2px' })
  const covered = useStudio((s) => s.covered)

  useEffect(() => {
    if (webgl) return
    studio.set({ sceneReady: true, loadProgress: 1 })
    // Without the ride the page is much shorter.
    ScrollTrigger.refresh()
  }, [webgl])

  useEffect(() => {
    const onScroll = () => {
      frame.scroll = window.scrollY
      frame.touched = performance.now()
    }
    const onMove = (event) => {
      Object.assign(frame.pointer, toView(event))
      frame.hovering = event.pointerType === 'mouse' && !event.target.closest?.(SOLID)
      frame.touched = performance.now()
    }
    const onClick = (event) => {
      frame.touched = performance.now()
      if (!event.target.closest(SOLID)) touchBoard(toView(event))
    }
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('pointermove', onMove, { passive: true })
    window.addEventListener('click', onClick)
    const unwatch = watchLayout()
    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('click', onClick)
      unwatch()
    }
  }, [])

  if (!webgl) return null
  return (
    <div
      ref={layer}
      aria-hidden="true"
      className={reducedMotion ? 'absolute inset-x-0 top-0 z-0 h-svh' : 'fixed inset-x-0 top-0 z-0 h-lvh'}
    >
      <Safely onFail={() => studio.set({ webgl: false })}>
        <Suspense fallback={null}>
          <World active={inView && !covered} reducedMotion={reducedMotion} />
        </Suspense>
      </Safely>
    </div>
  )
}
