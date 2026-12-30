import { useRef } from 'react'
import { FiArrowDownRight, FiMousePointer, FiRotateCcw, FiSkipForward } from 'react-icons/fi'
import { gsap, useGSAP } from '../../lib/gsap'
import { studio, useStudio } from '../../lib/store'
import { useReducedMotion } from '../../hooks/useMediaQuery'
import { site } from '../../data/site'
import { DIVE } from '../../data/trip'
import deskTall from '../../assets/loader/tall-desk.webp'
import deskWide from '../../assets/loader/wide-desk.webp'
import { worlds } from '../../three/world/worlds'
import MotionToggle from '../ui/MotionToggle'
import RoleTicker from '../ui/RoleTicker'
import SoundToggle from '../ui/SoundToggle'

const ROUND_BUTTON = 'glass grid h-10 w-10 place-items-center rounded-full text-ink transition hover:bg-raised'

// A photo of the studio for browsers without WebGL.
function Photo() {
  return (
    <picture>
      <source media="(max-aspect-ratio: 4/5)" srcSet={deskTall} />
      <img src={deskWide} alt="" className="absolute inset-0 h-full w-full object-cover" />
    </picture>
  )
}

export default function Hero() {
  const section = useRef(null)
  const reducedMotion = useReducedMotion()
  const webgl = useStudio((s) => s.webgl)
  const revealed = useStudio((s) => s.revealed)
  const phase = useStudio((s) => s.phase)
  const dive = webgl && !reducedMotion
  // From then on the name is a sign in the room (see three/world/Sign.js).
  const signed = useStudio((s) => s.sceneReady) && dive

  // Scroll flies the camera into the computer (see three/camera); here the
  // introduction clears the way and captions name what is passing.
  useGSAP(
    () => {
      if (!dive) return
      const timeline = gsap
        .timeline({
          defaults: { ease: 'none' },
          scrollTrigger: { trigger: section.current, start: 'top top', end: 'bottom bottom', scrub: 0.4 },
        })
        .to('.hero-copy', { autoAlpha: 0, y: -90, duration: 0.09 }, 0)
        .to('.hero-hud, .hero-scrim', { autoAlpha: 0, duration: 0.07 }, 0)
      gsap.utils.toArray('.dive-caption').forEach((caption, i) => {
        const { from, to } = DIVE[i]
        timeline
          .fromTo(caption, { autoAlpha: 0, y: 26 }, { autoAlpha: 1, y: 0, duration: 0.035 }, from)
          .to(caption, { autoAlpha: 0, y: -26, duration: 0.03 }, to - 0.03)
      })
      timeline.set({}, {}, 1)
    },
    { scope: section, dependencies: [dive], revertOnUpdate: true },
  )

  // Entrance once the loader hands over.
  useGSAP(
    () => {
      if (!revealed || reducedMotion) return
      gsap
        .timeline({ delay: 0.5 })
        .from('.hero-letter', { yPercent: 110, duration: 1, stagger: 0.035, ease: 'expo.out' })
        .from('.hero-reveal', { autoAlpha: 0, y: 24, duration: 0.8, stagger: 0.08 }, '-=0.7')
        .from('.hero-hud > *', { autoAlpha: 0, y: 12, duration: 0.6, stagger: 0.08 }, '-=0.5')
    },
    { scope: section, dependencies: [revealed, reducedMotion] },
  )

  const words = site.displayName.split(' ')
  // Letters of the sign swing when the pointer brushes them, and go out for a
  // moment when they are pressed.
  const letterOf = (event) => Number(event.target.closest('[data-letter]')?.dataset.letter ?? NaN)
  const brush = (event) => worlds.sign?.touch(letterOf(event), event.movementX / 14)
  const press = (event) => worlds.sign?.touch(letterOf(event), 0, true)

  return (
    <section
      id="home"
      ref={section}
      aria-label="Introduction"
      data-signed={signed || undefined}
      className={`pointer-events-none relative ${dive ? 'h-[460svh]' : 'h-svh'}`}
    >
      <div className="sticky top-0 h-svh overflow-clip [container:hero/size]">
        {!webgl && <Photo />}

        <div className="hero-scrim" />

        <div className="hero-copy absolute inset-x-0 bottom-22 px-5 sm:bottom-28 sm:px-8 wide:bottom-auto wide:left-[max(2rem,calc((100vw-1240px)/2))] wide:right-auto wide:top-1/2 wide:max-w-[min(34rem,52vw)] wide:-translate-y-1/2 wide:px-0">
          <p className="hero-reveal glass inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-sm text-ink low:py-1 low:text-xs short:py-1 short:text-xs tiny:hidden">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-mint opacity-60" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-mint" />
            </span>
            Open to new projects
          </p>
          <h1
            aria-label={site.displayName}
            onPointerOver={brush}
            onPointerDown={press}
            className="hero-name display mt-5 text-[clamp(3rem,7.4vw,6.4rem)] low:mt-3 low:text-[clamp(2rem,12svh,4rem)] short:mt-3 short:text-[2.6rem]"
          >
            {words.map((word, w) => (
              <span key={word} aria-hidden="true" className="block overflow-hidden whitespace-nowrap pb-[0.06em]">
                {Array.from(word).map((letter, i) => (
                  <span
                    key={i}
                    data-letter={i + (w ? words[0].length : 0)}
                    className={`hero-letter inline-block ${w === 1 ? 'text-crimson' : ''}`}
                  >
                    {letter}
                  </span>
                ))}
              </span>
            ))}
          </h1>
          <div className="hero-reveal mt-4 text-xl font-medium text-ink sm:text-2xl low:mt-2 low:text-lg short:mt-2 short:text-lg">
            <RoleTicker roles={site.roles} />
          </div>
          <p className="hero-reveal mt-4 max-w-md text-pretty text-base leading-relaxed text-muted sm:text-lg short:mt-3 short:text-[0.9rem] short:leading-normal tight:hidden">
            {site.tagline}
          </p>
          <div className="hero-reveal mt-7 flex flex-wrap items-center gap-4 low:mt-4 low:gap-3 low:[&_a]:px-4 low:[&_a]:py-2.5 short:mt-5 short:gap-3 short:[&_a]:px-4.5">
            <a href="#work" className="keycap keycap--crimson pointer-events-auto">
              See my work <FiArrowDownRight aria-hidden="true" />
            </a>
            <a href="#contact" className="keycap keycap--ghost pointer-events-auto">
              Say hello
            </a>
            <span className="hidden text-sm text-muted sm:inline low:hidden">
              <strong className="font-semibold text-ink">{site.experienceYears}</strong> yrs shipping
            </span>
          </div>
        </div>

        <div className="hero-hud absolute inset-x-0 bottom-5 flex items-end justify-between gap-4 px-5 text-sm text-muted sm:px-8">
          {webgl && (
            <p className="hidden items-center gap-2 min-[56rem]:wide:flex low:hidden!">
              <FiMousePointer aria-hidden="true" className="text-sky" />
              Click Saravana, the guitar, the PS5, the lamp, the duck…
            </p>
          )}
          <p className="flex items-center gap-3 only:mx-auto sm:mx-auto sm:flex-col sm:gap-2 md:mx-0 md:only:mx-auto wide:mx-0 wide:only:mx-auto low:flex-row low:gap-3">
            <span className="relative h-9 w-5 rounded-full border border-muted/60">
              <span className="absolute left-1/2 top-1.5 h-2 w-0.5 -translate-x-1/2 animate-bounce rounded-full bg-ink" />
            </span>
            {dive ? 'Scroll into the computer' : 'Scroll'}
          </p>
          {webgl && !dive && (
            <div className="pointer-events-auto absolute bottom-0 right-5 sm:right-8 wide:static">
              <SoundToggle className={ROUND_BUTTON} />
            </div>
          )}
          {dive && (
            <div className="pointer-events-auto absolute bottom-0 right-5 flex gap-2 whitespace-nowrap sm:right-8 wide:static">
              <SoundToggle className={ROUND_BUTTON} />
              <MotionToggle className={ROUND_BUTTON} />
              <button
                type="button"
                className="glass hidden items-center gap-2 rounded-full px-3.5 py-2 text-ink transition hover:bg-raised md:inline-flex wide:inline-flex"
                onClick={() => studio.set((s) => ({ replayToken: s.replayToken + 1 }))}
              >
                <FiRotateCcw aria-hidden="true" /> Replay
              </button>
              {phase !== 'work' && phase !== 'break' && (
                <button
                  type="button"
                  className="glass hidden items-center gap-2 rounded-full px-3.5 py-2 text-ink transition hover:bg-raised md:inline-flex wide:inline-flex"
                  onClick={() => studio.set((s) => ({ skipToken: s.skipToken + 1 }))}
                >
                  <FiSkipForward aria-hidden="true" /> Skip intro
                </button>
              )}
            </div>
          )}
        </div>

        {dive &&
          DIVE.map(({ title, line }) => (
            <div key={title} className="absolute inset-x-0 bottom-[12svh]">
              <div className="section-shell">
                <div className="dive-caption scene-caption on-scene invisible max-w-md">
                  <p className="display text-4xl text-ink sm:text-5xl">{title}</p>
                  <p className="mt-3 text-pretty text-lg leading-relaxed text-ink/80">{line}</p>
                </div>
              </div>
            </div>
          ))}
      </div>
    </section>
  )
}
