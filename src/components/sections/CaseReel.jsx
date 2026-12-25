import { useEffect, useRef, useState } from 'react'
import {
  FiArrowRight,
  FiArrowUpRight,
  FiBarChart2,
  FiBox,
  FiCheckCircle,
  FiChevronLeft,
  FiChevronRight,
  FiClock,
  FiCode,
  FiCpu,
  FiCreditCard,
  FiEdit3,
  FiFileText,
  FiFilter,
  FiFlag,
  FiGithub,
  FiMaximize2,
  FiPlay,
  FiPlusCircle,
  FiRepeat,
  FiSave,
  FiSearch,
  FiSend,
  FiServer,
  FiTarget,
  FiX,
  FiYoutube,
  FiZap,
} from 'react-icons/fi'
import { gsap, ScrollTrigger, useGSAP } from '../../lib/gsap'
import { caseStudies } from '../../data/projects'
import { useCoveredBy } from '../../hooks/useCoveredBy'
import { useInViewport } from '../../hooks/useInViewport'
import { useReducedMotion } from '../../hooks/useMediaQuery'
import { useStudio } from '../../lib/store'
import BrowserChrome, { Shot } from '../ui/BrowserChrome'
import { worlds } from '../../three/world/worlds'

const COUNT = caseStudies.length

// Each slide's colour theme, as RGB triplets so CSS can add alpha.
const THEMES = {
  crimson: { '--accent': '222 48 74', '--accent-edge': '125 20 36', '--accent-ink': '#fff' },
  sun: { '--accent': '255 209 102', '--accent-edge': '158 110 24', '--accent-ink': '#0b1020' },
  sky: { '--accent': '124 196 255', '--accent-edge': '38 96 158', '--accent-ink': '#0b1020' },
  mint: { '--accent': '94 224 168', '--accent-edge': '30 122 84', '--accent-ink': '#0b1020' },
}

// Icons for each step of a project's flow, the last one being the output.
const FLOW_ICONS = {
  'job-hunt-copilot': [FiSearch, FiFilter, FiCpu, FiTarget, FiBarChart2, FiSend],
  wrapedreality: [FiYoutube, FiFileText, FiCpu, FiSearch, FiClock],
  daybook: [FiEdit3, FiCpu, FiSave, FiPlusCircle, FiCreditCard],
  coderoute: [FiBox, FiCheckCircle, FiCode, FiRepeat, FiFlag],
}

// Seconds each flow step stays lit before handing over to the next.
const STEP_TIME = 0.7

// Desktop windows tall enough to hold a slide: the section pins and the page
// scroll drives the carousel. Kept in sync with the .reel CSS media query.
const PINNED_QUERY = '(min-width: 1024px) and (min-height: 720px) and (prefers-reduced-motion: no-preference)'

// Moves on to the next slide in the scroll direction. One that has just been
// reached stays put: the page stops on whole pixels, so it can rest slightly
// past the slide, which must not count as scrolling on.
const snapToSlide = (progress, { direction }) => {
  const pos = progress * (COUNT - 1)
  const nearest = Math.round(pos)
  const slide = Math.abs(pos - nearest) < 0.03 ? nearest : direction > 0 ? Math.ceil(pos) : Math.floor(pos)
  return slide / (COUNT - 1)
}

const SCROLL_KEYS = ['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' ']

const pad = (n) => String(n).padStart(2, '0')

// The muted preview loop plays only while its slide is showing and on screen.
function LoopPreview({ project, active, onOpen }) {
  const video = useRef(null)
  const reducedMotion = useReducedMotion()
  const paused = useStudio((s) => s.calm)
  const inside = useStudio((s) => s.revealed)
  const inView = useInViewport(video, { margin: '100px' })

  useEffect(() => {
    const el = video.current
    if (inView && active && !reducedMotion && !paused) el.play().catch(() => {})
    else el.pause()
  }, [inView, active, reducedMotion, paused])

  return (
    <div className="group relative aspect-video overflow-hidden bg-midnight">
      <video
        ref={video}
        className="h-full w-full object-cover object-top"
        // Not before the 3D world has arrived: a poster cannot load lazily.
        poster={inside ? project.image.lg : undefined}
        muted
        loop
        playsInline
        preload="none"
        aria-hidden="true"
      >
        <source src={project.preview} type="video/mp4" />
      </video>
      <div className="reel-shade" />
      <span className="glass absolute left-4 top-4 inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium text-ink">
        <span className="relative flex h-2 w-2">
          <span className="reel-accent-bg absolute inline-flex h-full w-full animate-ping rounded-full opacity-70" />
          <span className="reel-accent-bg relative inline-flex h-2 w-2 rounded-full" />
        </span>
        Live preview
      </span>
      <button
        type="button"
        onClick={onOpen}
        aria-haspopup="dialog"
        className="absolute bottom-4 left-4 inline-flex items-center gap-3 rounded-full bg-ink py-1.5 pl-1.5 pr-4 text-sm font-semibold text-midnight shadow-[0_18px_40px_-12px_rgb(0_0_0/0.8)] transition hover:scale-[1.04]"
      >
        <span className="reel-accent-bg reel-accent-ink grid h-9 w-9 place-items-center rounded-full">
          <FiPlay aria-hidden="true" className="translate-x-px" />
        </span>
        <span>
          <span className="hidden sm:inline">Watch the full</span>
          <span className="sm:hidden">Full</span> demo · {project.videoLength}
        </span>
      </button>
    </div>
  )
}

// Stands in for the preview loop until a project has its demo video.
function StillPreview({ project }) {
  return (
    <div className="relative aspect-video overflow-hidden bg-midnight">
      <Shot
        image={project.image}
        alt={`${project.title} screenshot`}
        sizes="(min-width: 1024px) 50vw, 100vw"
        className="h-full w-full object-cover object-top"
      />
    </div>
  )
}

// The project's pipeline in a row, ending in what you get back. A light runs
// along the track and each step lights up as it passes.
function Flow({ project }) {
  const icons = FLOW_ICONS[project.id] ?? []
  const steps = [...project.flow.steps, project.flow.output].map((name, i) => ({ name, Icon: icons[i] ?? FiZap }))
  return (
    <div
      className="pipeline relative rounded-2xl border border-line bg-midnight/50 px-3 pb-3 pt-3.5 sm:px-4"
      style={{ '--step': `${STEP_TIME}s`, '--cycle': `${STEP_TIME * steps.length}s` }}
    >
      <p className="mb-3.5 flex items-center gap-2 px-1 text-xs font-medium text-muted">
        <FiZap aria-hidden="true" className="reel-accent" />
        {project.flow.label}
      </p>
      <ol className="relative flex justify-between gap-1">
        <span aria-hidden="true" className="pipeline-track absolute left-[8%] right-[8%] top-[1.2rem] h-px bg-line">
          <span className="pipeline-beam" />
        </span>
        {steps.map(({ name, Icon }, i) => {
          const last = i === steps.length - 1
          return (
            <li
              key={name}
              className="relative flex min-w-0 flex-1 flex-col items-center gap-2 text-center"
              style={{ '--i': i }}
            >
              <span
                className={`pipeline-node grid h-10 w-10 place-items-center rounded-xl border text-base ${
                  last ? 'pipeline-node--out reel-out' : 'border-line bg-raised text-ink'
                }`}
              >
                <Icon aria-hidden="true" />
              </span>
              <span
                className={`text-[0.68rem] leading-tight sm:text-xs ${last ? 'font-semibold text-ink' : 'text-muted'}`}
              >
                {name}
              </span>
            </li>
          )
        })}
      </ol>
    </div>
  )
}

// One dialog for a project's full demo (index 0) and its screenshots (1…n).
function Viewer({ dialogRef, view, setView }) {
  const video = useRef(null)
  const project = view?.project
  const index = view?.index ?? null
  const shots = project?.gallery.length ?? 0
  const item = project && index > 0 ? project.gallery[index - 1] : null
  useCoveredBy(Boolean(project))
  const step = (by) => setView((v) => ({ ...v, index: ((v.index - 1 + by + shots) % shots) + 1 }))

  useEffect(() => {
    if (index === 0) video.current?.play().catch(() => {})
  }, [index, project])

  return (
    <dialog
      ref={dialogRef}
      onClose={() => {
        video.current?.pause()
        setView(null)
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current) dialogRef.current.close()
      }}
      onKeyDown={(event) => {
        if (!item) return
        if (event.key === 'ArrowRight') step(1)
        if (event.key === 'ArrowLeft') step(-1)
      }}
      aria-label={item ? item.caption : project ? `${project.title} demo video` : 'Project viewer'}
      className="quicklook m-auto w-[min(72rem,calc(100%-2rem))] max-h-[calc(100svh-2rem)] overflow-visible bg-transparent p-0 text-ink"
      style={project ? THEMES[project.accent] : undefined}
    >
      {project && (
        <BrowserChrome url={project.demo ?? project.title}>
          {index === 0 ? (
            <video
              key={project.id}
              ref={video}
              className="aspect-video w-full bg-black"
              src={project.video}
              poster={project.image.lg}
              controls
              playsInline
              preload="metadata"
            />
          ) : (
            <figure>
              <Shot
                image={item.image}
                alt={item.caption}
                sizes="(min-width: 1152px) 72rem, 100vw"
                eager
                className="aspect-video w-full bg-midnight object-contain"
              />
              <figcaption className="flex items-center justify-between gap-4 border-t border-line px-5 py-3.5 text-sm text-muted">
                <span className="min-w-0 truncate">{item.caption}</span>
                <span className="flex shrink-0 items-center gap-2">
                  <span className="font-mono text-xs">
                    {index} / {shots}
                  </span>
                  <button
                    type="button"
                    onClick={() => step(-1)}
                    className="reel-hover-accent grid h-9 w-9 place-items-center rounded-full bg-raised text-ink transition"
                    aria-label="Previous screenshot"
                  >
                    <FiChevronLeft aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    onClick={() => step(1)}
                    className="reel-hover-accent grid h-9 w-9 place-items-center rounded-full bg-raised text-ink transition"
                    aria-label="Next screenshot"
                  >
                    <FiChevronRight aria-hidden="true" />
                  </button>
                </span>
              </figcaption>
            </figure>
          )}
        </BrowserChrome>
      )}
      <button
        type="button"
        onClick={() => dialogRef.current?.close()}
        className="absolute -right-2 -top-2 grid h-10 w-10 place-items-center rounded-full bg-ink text-midnight shadow-xl transition hover:scale-110 sm:-right-4 sm:-top-4"
        aria-label="Close"
      >
        <FiX aria-hidden="true" />
      </button>
    </dialog>
  )
}

function Slide({ project, index, active, hidden, slideRef, onOpen }) {
  const titleId = `reel-title-${project.id}`
  return (
    <div
      ref={slideRef}
      role="group"
      aria-roledescription="slide"
      aria-label={`${index + 1} of ${COUNT}: ${project.title}`}
      inert={hidden}
      className="reel-slide"
      style={THEMES[project.accent]}
    >
      <span aria-hidden="true" className="reel-glow" />
      <span aria-hidden="true" className="reel-num display">
        {pad(index + 1)}
      </span>

      <div className="relative grid grid-cols-1 items-center gap-7 lg:grid-cols-[minmax(0,1.32fr)_minmax(0,1fr)] lg:gap-10">
        <div className="reel-media">
          <BrowserChrome url={project.demo ?? project.title}>
            {project.preview ? (
              <LoopPreview project={project} active={active} onOpen={() => onOpen(project, 0)} />
            ) : (
              <StillPreview project={project} />
            )}
          </BrowserChrome>
          <ul
            className="reel-thumbs mt-3 grid gap-2.5 sm:mt-4 sm:gap-3"
            style={{ gridTemplateColumns: `repeat(${project.gallery.length}, minmax(0, 1fr))` }}
            aria-label={`${project.title} screenshots`}
          >
            {project.gallery.map((frame, i) => (
              <li key={frame.caption}>
                <button
                  type="button"
                  onClick={() => onOpen(project, i + 1)}
                  aria-haspopup="dialog"
                  aria-label={frame.caption}
                  title={frame.caption}
                  className="reel-thumb group relative block w-full overflow-hidden rounded-lg border border-line bg-surface sm:rounded-xl"
                >
                  <Shot
                    image={frame.image}
                    alt=""
                    sizes="(min-width: 1024px) 12vw, 25vw"
                    className="aspect-video w-full object-cover object-top transition duration-700 group-hover:scale-110"
                  />
                  <span className="absolute inset-0 grid place-items-center bg-midnight/55 opacity-0 transition group-hover:opacity-100 group-focus-visible:opacity-100">
                    <FiMaximize2 aria-hidden="true" className="text-ink" />
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>

        <div className="reel-copy">
          <p className="flex flex-wrap items-center gap-3 text-sm text-muted">
            <span className="reel-badge inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold">
              <FiZap aria-hidden="true" /> {project.badge}
            </span>
            {project.kind}
          </p>
          <h3 id={titleId} className="display mt-4 text-[clamp(2.1rem,4vw,3.4rem)] text-ink">
            {project.title}
          </h3>
          <p className="reel-desc mt-4 text-pretty leading-relaxed text-muted">{project.description}</p>
          <div className="mt-6">
            <Flow project={project} />
          </div>
          <ul className="reel-stack mt-5 flex flex-wrap gap-2" aria-label="Stack">
            {project.stack.map((tech) => (
              <li key={tech} className="chip">
                {tech}
              </li>
            ))}
          </ul>
          <div className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-3">
            {project.demo ? (
              <a href={project.demo} target="_blank" rel="noreferrer" className="keycap keycap--accent">
                Live app <FiArrowUpRight aria-hidden="true" />
              </a>
            ) : (
              <span className="chip">Live app coming soon</span>
            )}
            {project.repo && (
              <a href={project.repo} target="_blank" rel="noreferrer" className="keycap keycap--ghost">
                <FiGithub aria-hidden="true" /> {project.serverRepo ? 'Client' : 'Code'}
              </a>
            )}
            {project.serverRepo && (
              <a href={project.serverRepo} target="_blank" rel="noreferrer" className="keycap keycap--ghost">
                <FiServer aria-hidden="true" /> Server
              </a>
            )}
          </div>
          <p className="reel-note mt-4 text-sm text-mint">{project.note}</p>
        </div>
      </div>
    </div>
  )
}

// The newest projects as a carousel of case studies. On tall desktop windows
// the section pins and scrolling the page flips through the slides; elsewhere
// it is a native swipe carousel. Either way the slides share one set of depth
// effects driven by a single position value (0 … COUNT - 1).
export default function CaseReel() {
  const root = useRef(null)
  const stage = useRef(null)
  const track = useRef(null)
  const slides = useRef([])
  const fills = useRef([])
  const trigger = useRef(null)
  const dialog = useRef(null)
  const [active, setActive] = useState(0)
  // The slide a click asked for, until the carousel gets there or the visitor
  // scrolls on their own.
  const wanted = useRef(null)
  const position = useRef(0)
  const [pinned, setPinned] = useState(false)
  const [view, setView] = useState(null)
  const [status, setStatus] = useState('')
  const settled = useRef(0)

  useGSAP(
    () => {
      const parts = slides.current.map((slide) => ({
        slide,
        media: slide.querySelector('.reel-media'),
        copy: slide.querySelector('.reel-copy'),
        num: slide.querySelector('.reel-num'),
        glow: slide.querySelector('.reel-glow'),
      }))

      let current = 0
      const sync = (pos) => {
        const nearest = Math.round(pos)
        position.current = pos
        if (wanted.current !== null && Math.abs(pos - wanted.current) < 0.01) wanted.current = null
        if (nearest !== current) {
          current = nearest
          setActive(nearest)
          worlds.machine?.fire('gpu')
        }
        fills.current.forEach((fill, i) => {
          if (fill) fill.style.transform = `scaleX(${Math.max(0, 1 - Math.abs(i - pos))})`
        })
      }

      // Every slide reacts to its distance from centre: the window swings in
      // on a hinge, the copy trails behind it and the big numeral drifts the
      // other way, so the two layers pass each other with depth. The styles are
      // written directly: this runs on every scroll frame, and each gsap.set()
      // from a callback would be kept by the GSAP context until the page closes.
      const fade = (node, opacity) => {
        node.style.opacity = opacity
        node.style.visibility = opacity > 0 ? 'inherit' : 'hidden'
      }
      const render = (pos, moveSlides) => {
        parts.forEach(({ slide, media, copy, num, glow }, i) => {
          const d = i - pos
          const a = Math.min(Math.abs(d), 1)
          if (moveSlides) slide.style.transform = `translate(${-pos * 100}%)`
          media.style.transformOrigin = d > 0 ? '0% 50%' : '100% 50%'
          media.style.transform = `translate(${d * 12}%) perspective(1600px) rotateY(${-d * 24}deg) scale(${1 - a * 0.14})`
          copy.style.transform = `translate(${d * 38}%)`
          fade(copy, Math.max(0, 1 - a * 1.35))
          num.style.transform = `translate(${-d * 30}%)`
          fade(num, 1 - a)
          glow.style.opacity = 1 - a
        })
        sync(pos)
      }

      const clear = () => {
        parts.forEach((part) => {
          Object.values(part).forEach(({ style }) => {
            style.transform = style.transformOrigin = style.opacity = style.visibility = ''
          })
        })
      }

      const mm = gsap.matchMedia()

      mm.add(PINNED_QUERY, () => {
        setPinned(true)
        const proxy = { pos: 0 }
        render(0, true)
        const tween = gsap.to(proxy, {
          pos: COUNT - 1,
          ease: 'none',
          onUpdate: () => render(proxy.pos, true),
          scrollTrigger: {
            trigger: stage.current,
            pin: true,
            start: 'top top',
            end: () => `+=${window.innerHeight * 1.15 * (COUNT - 1)}`,
            scrub: 0.8,
            anticipatePin: 1,
            invalidateOnRefresh: true,
            onToggle: ({ isActive }) => {
              if (!isActive) wanted.current = null
            },
            snap: {
              // When a stuttering frame looks like the end of the scroll, a
              // snap must not stop the way to the slide that was asked for.
              snapTo: (progress, self) =>
                wanted.current === null ? snapToSlide(progress, self) : wanted.current / (COUNT - 1),
              // Snap from where the page is, not from where its speed would carry it.
              inertia: false,
              duration: { min: 0.35, max: 0.9 },
              delay: 0.08,
              ease: 'power2.inOut',
            },
          },
        })
        trigger.current = tween.scrollTrigger
        return () => {
          trigger.current = null
          setPinned(false)
          clear()
        }
      })

      // Native swipe carousel: effects follow the track's own scroll.
      mm.add(
        'not all and (min-width: 1024px) and (min-height: 720px) and (prefers-reduced-motion: no-preference)',
        () => {
          const el = track.current
          const motion = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
          let frame = 0
          const onScroll = () => {
            cancelAnimationFrame(frame)
            frame = requestAnimationFrame(() => {
              const pos = el.scrollLeft / Math.max(1, el.clientWidth)
              if (motion) render(pos, false)
              else sync(pos)
            })
          }
          onScroll()
          el.addEventListener('scroll', onScroll, { passive: true })
          return () => {
            cancelAnimationFrame(frame)
            el.removeEventListener('scroll', onScroll)
            clear()
          }
        },
      )

      mm.add('(prefers-reduced-motion: no-preference)', () => {
        gsap.from('.reel-panel', {
          opacity: 0,
          y: 70,
          scale: 0.96,
          duration: 1.2,
          ease: 'expo.out',
          scrollTrigger: { trigger: root.current, start: 'top 80%', once: true },
        })
      })

      ScrollTrigger.refresh()
    },
    { scope: root },
  )

  useEffect(() => {
    const release = (event) => {
      if (event.type === 'keydown' && !SCROLL_KEYS.includes(event.key)) return
      wanted.current = null
    }
    const events = ['wheel', 'touchmove', 'keydown']
    events.forEach((name) => window.addEventListener(name, release, { capture: true, passive: true }))
    return () => events.forEach((name) => window.removeEventListener(name, release, { capture: true }))
  }, [])

  // Announce the slide once the carousel has come to rest on it.
  useEffect(() => {
    if (active === settled.current) return undefined
    const timer = setTimeout(() => {
      settled.current = active
      setStatus(`Slide ${active + 1} of ${COUNT}: ${caseStudies[active].title}`)
    }, 600)
    return () => clearTimeout(timer)
  }, [active])

  // From the slide on its way in, so that two quick clicks move two slides.
  const step = (by) => go((wanted.current ?? active) + by)

  const go = (index) => {
    const target = Math.max(0, Math.min(COUNT - 1, index))
    const smooth = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const st = trigger.current
    wanted.current = Math.abs(target - position.current) < 0.01 ? null : target
    if (st) {
      const top = st.start + ((st.end - st.start) * target) / (COUNT - 1)
      window.scrollTo({ top, behavior: smooth ? 'smooth' : 'instant' })
    } else {
      const el = track.current
      el.scrollTo({ left: target * el.clientWidth, behavior: smooth ? 'smooth' : 'instant' })
    }
  }

  const open = (project, index) => {
    setView({ project, index })
    dialog.current?.showModal()
  }

  return (
    <section
      ref={root}
      aria-roledescription="carousel"
      aria-label="Featured case studies"
      className="reel relative mt-16"
    >
      <div ref={stage} className="reel-stage">
        <div
          className="reel-panel relative overflow-clip rounded-[2rem] border border-line"
          style={THEMES[caseStudies[active].accent]}
        >
          <div className="relative z-10 flex items-center justify-between gap-4 px-4 pt-4 sm:px-6 sm:pt-5 lg:px-8">
            <p className="flex items-center gap-3 text-sm text-muted">
              <span className="font-mono text-ink">
                <span key={active} className="reel-count inline-block">
                  {pad(active + 1)}
                </span>
                <span className="text-muted"> / {pad(COUNT)}</span>
              </span>
              <span className="hidden sm:inline">Featured case studies</span>
            </p>
            <div className="flex items-center gap-3">
              <span
                className="reel-hint hidden items-center gap-2 text-xs text-muted sm:inline-flex"
                aria-hidden="true"
              >
                {pinned ? 'Scroll to flip' : 'Swipe to flip'}
                <FiArrowRight className="reel-hint-arrow" />
              </span>
              <button
                type="button"
                onClick={() => step(-1)}
                disabled={active === 0}
                className="reel-arrow"
                aria-label="Previous case study"
              >
                <FiChevronLeft aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => step(1)}
                disabled={active === COUNT - 1}
                className="reel-arrow"
                aria-label="Next case study"
              >
                <FiChevronRight aria-hidden="true" />
              </button>
            </div>
          </div>

          <div
            ref={track}
            className="reel-track"
            tabIndex={0}
            role="group"
            aria-label="Case studies"
            onKeyDown={(event) => {
              if (event.target !== track.current) return
              if (event.key === 'ArrowRight') {
                event.preventDefault()
                step(1)
              } else if (event.key === 'ArrowLeft') {
                event.preventDefault()
                step(-1)
              }
            }}
          >
            {caseStudies.map((project, i) => (
              <Slide
                key={project.id}
                project={project}
                index={i}
                active={i === active}
                hidden={pinned && i !== active}
                slideRef={(el) => {
                  slides.current[i] = el
                }}
                onOpen={open}
              />
            ))}
          </div>

          <nav
            aria-label="Choose a case study"
            className="relative z-10 grid gap-3 px-4 pb-4 sm:gap-4 sm:px-6 sm:pb-5 lg:px-8"
            style={{ gridTemplateColumns: `repeat(${COUNT}, minmax(0, 1fr))` }}
          >
            {caseStudies.map((project, i) => (
              <button
                key={project.id}
                type="button"
                onClick={() => go(i)}
                aria-current={i === active ? 'true' : undefined}
                className="reel-marker group text-left"
                style={THEMES[project.accent]}
              >
                <span className="flex items-baseline justify-between gap-3">
                  <span className="truncate text-sm font-semibold text-muted transition group-hover:text-ink group-aria-[current=true]:text-ink">
                    {project.title}
                  </span>
                  <span className="hidden shrink-0 text-xs text-muted sm:inline">{project.kind}</span>
                </span>
                <span className="mt-2 block h-[3px] overflow-hidden rounded-full bg-white/10">
                  <span
                    ref={(el) => {
                      fills.current[i] = el
                    }}
                    className="reel-fill block h-full origin-left rounded-full"
                    style={{ transform: `scaleX(${i === 0 ? 1 : 0})` }}
                  />
                </span>
              </button>
            ))}
          </nav>
        </div>
      </div>

      <p className="sr-only" role="status" aria-live="polite">
        {status}
      </p>

      <Viewer dialogRef={dialog} view={view} setView={setView} />
    </section>
  )
}
