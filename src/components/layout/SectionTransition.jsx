import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { gsap, ScrollTrigger } from '../../lib/gsap'
import { jumpTo, navigateTo, setNavigationHandler, topOf } from '../../lib/navigation'
import { frame } from '../../lib/store'
import { depart } from '../../lib/travel'
import { SECTIONS } from '../../data/sections'
import { useLiveWorld } from '../../hooks/useLiveWorld'
import { useReducedMotion } from '../../hooks/useMediaQuery'

// The name is drawn several times over, one behind the other: at speed the
// copies string out behind it, and close up again as it slows down.
const ECHOES = [3, 2, 1, 0]

// Seconds into the flight. A new section takes the browser a moment to paint;
// that falls between the signal's arrival and the name.
const JUMP = 0.2
const NAME = 0.32

// Not quite 0: a browser does not paint what cannot be seen.
const UNSEEN = 0.002

const page = () => [document.getElementById('main'), document.querySelector('footer')].filter(Boolean)

// Sections that can be seen now, with the point of each that lies in the middle
// of the window. A pinned one must keep still: scaling would unpin it.
function visible() {
  const middle = window.innerHeight / 2
  return SECTIONS.map(({ id }) => document.getElementById(id))
    .filter((node) => {
      const { top, bottom } = node?.getBoundingClientRect() ?? {}
      return bottom > 0 && top < window.innerHeight && !node.querySelector('.pin-spacer')
    })
    .map((node) => ({ node, origin: `50% ${middle - node.getBoundingClientRect().top}px` }))
}

// Every in-page navigation is a flight. A signal leaves the button that was
// used, what is on screen rushes past, the camera races along the board (or
// back out of the monitor into the room), the destination's name flies through
// and the section opens up where it lands. Going back up, all of it reverses.
export default function SectionTransition() {
  const root = useRef(null)
  const busy = useRef(false)
  const queued = useRef(null)
  const reducedMotion = useReducedMotion()
  const live = useLiveWorld()
  const [section, setSection] = useState(SECTIONS[0])
  // A pending run: set on click, played once React has rendered its title.
  const [run, setRun] = useState(null)

  useEffect(() => {
    const go = (id, origin) => {
      const next = SECTIONS.find((s) => s.id === id)
      if (reducedMotion || !next || !document.getElementById(id) || !root.current) {
        jumpTo(id)
        return
      }
      // Another choice in mid-flight is taken up on arrival.
      if (busy.current) {
        queued.current = id
        return
      }
      busy.current = true
      const box = origin?.getBoundingClientRect()
      const from = box?.width
        ? { x: box.left + box.width / 2, y: box.top + box.height / 2 }
        : { x: window.innerWidth / 2, y: window.innerHeight }
      setSection(next)
      setRun({ id, from })
    }
    return setNavigationHandler(go)
  }, [reducedMotion])

  // The title is keyed per section, so the timeline must be built after it
  // exists in the DOM.
  useLayoutEffect(() => {
    if (!run) return
    const { id, from } = run
    const target = document.getElementById(id)
    const scroll = topOf(id)
    // Paused motion stays paused: then the page only fades across.
    const flying = live && !frame.calm
    const { seconds, direction } = flying
      ? depart(scroll)
      : { seconds: frame.calm ? 0.3 : 1.15, direction: scroll < window.scrollY ? -1 : 1 }
    const ahead = direction > 0
    const q = gsap.utils.selector(root)
    const [copies, meta, spark] = [q('.flight-copy'), q('.flight-meta'), q('.flight-spark')]
    const middle = { x: window.innerWidth / 2, y: window.innerHeight / 2 }
    const angle = (Math.atan2(middle.y - from.y, middle.x - from.x) * 180) / Math.PI
    const land = seconds - 0.18

    const timeline = gsap.timeline({
      onComplete: () => {
        busy.current = false
        setRun(null)
        const next = queued.current
        queued.current = null
        if (next && next !== id) navigateTo(next)
      },
    })
    timeline
      .set(root.current, { visibility: 'visible' })
      .to(page(), { opacity: UNSEEN, duration: JUMP, ease: 'power1.in' }, 0)
      .add(() => {
        jumpTo(id)
        ScrollTrigger.update()
        // Painted now, in its final size, instead of all at once on arrival.
        target.style.willChange = 'transform'
      }, JUMP)

    if (!frame.calm) {
      visible().forEach(({ node, origin }) => {
        if (node === target) return
        timeline
          .set(node, { transformOrigin: origin }, 0)
          .to(node, { scale: ahead ? 1.14 : 0.9, duration: JUMP, ease: 'power2.in' }, 0)
          .set(node, { clearProps: 'transform,transformOrigin' }, JUMP + 0.02)
      })
      timeline
        .fromTo(
          spark,
          { x: from.x, y: from.y, rotation: angle, scaleX: 0.3, scaleY: 1, opacity: 1 },
          { x: middle.x, y: middle.y, scaleX: 5, scaleY: 0.4, duration: JUMP, ease: 'power2.in' },
          0,
        )
        .to(spark, { opacity: 0, duration: 0.12 }, JUMP)
        .fromTo(
          copies,
          { scale: ahead ? 0.06 : 4.2, opacity: 0 },
          { scale: 1, duration: 0.55, stagger: { each: 0.045, from: 'end' }, ease: 'expo.out' },
          NAME,
        )
        .to(
          copies,
          { opacity: (i) => [0.14, 0.26, 0.5, 1][i], duration: 0.2, stagger: { each: 0.045, from: 'end' } },
          NAME,
        )
        .fromTo(meta, { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.35, ease: 'power2.out' }, NAME + 0.18)
        .to(meta, { opacity: 0, duration: 0.18 }, land - 0.12)
        .to(
          copies,
          { scale: ahead ? 4.2 : 0.06, duration: 0.42, stagger: { each: 0.035, from: 'end' }, ease: 'power3.in' },
          land - 0.2,
        )
        .to(copies, { opacity: 0, duration: 0.2, stagger: { each: 0.035, from: 'end' }, ease: 'power1.in' }, land)
      if (!live)
        timeline
          .fromTo(q('.flight-dark'), { opacity: 0 }, { opacity: 1, duration: JUMP }, 0)
          .to(q('.flight-dark'), { opacity: 0, duration: 0.45 }, land + 0.1)
    }

    timeline.to(page(), { opacity: 1, duration: 0.5, ease: 'power2.out', clearProps: 'opacity' }, land + 0.08)
    // It opens up from where the flight came.
    if (!frame.calm && id !== SECTIONS[0].id)
      timeline.fromTo(
        target,
        { scale: ahead ? 0.9 : 1.1, transformOrigin: `50% ${middle.y}px` },
        {
          scale: 1,
          duration: 0.85,
          ease: 'expo.out',
          clearProps: 'transform,transformOrigin,willChange',
          // Not before the jump, which measures where the section is.
          immediateRender: false,
        },
        land + 0.08,
      )
    else timeline.set(target, { clearProps: 'willChange' }, land + 0.1)
    timeline.set(root.current, { visibility: 'hidden' }, land + 0.6)
    // eslint-disable-next-line react-hooks/exhaustive-deps -- one flight per click
  }, [run])

  // Every in-page link flies.
  useEffect(() => {
    const onClick = (event) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey) return
      const link = event.target.closest?.('a[href^="#"]')
      const id = link?.getAttribute('href').slice(1)
      if (!id || id === 'main' || !SECTIONS.some((s) => s.id === id)) return
      event.preventDefault()
      navigateTo(id, link)
    }
    document.addEventListener('click', onClick)
    return () => document.removeEventListener('click', onClick)
  }, [])

  return (
    <div ref={root} className="pointer-events-none invisible fixed inset-0 z-[45] overflow-clip" aria-hidden="true">
      {!live && <div className="flight-dark absolute inset-0 bg-midnight" />}
      <span className="flight-spark" />
      <div
        key={section.id}
        className="absolute inset-0 grid place-content-center justify-items-center gap-6 text-center"
      >
        <p className="display grid text-[clamp(2.7rem,12.5vw,11.5rem)] leading-none [&>*]:[grid-area:1/1]">
          {ECHOES.map((echo) => (
            <span key={echo} className="flight-copy" data-echo={echo || undefined}>
              {section.label}
            </span>
          ))}
        </p>
        <p className="flight-meta flex items-center gap-3 font-mono text-sm text-ink sm:text-base">
          <span className="text-crimson">
            {String(SECTIONS.indexOf(section) + 1).padStart(2, '0')}/{String(SECTIONS.length).padStart(2, '0')}
          </span>
          {section.tagline}
        </p>
      </div>
    </div>
  )
}
