import { useCallback, useEffect, useRef, useState } from 'react'
import { FiChevronLeft, FiChevronRight } from 'react-icons/fi'
import { ScrollTrigger, useGSAP } from '../../lib/gsap'
import { skillCategories, skills } from '../../data/skills'
import { useInViewport } from '../../hooks/useInViewport'
import { useLiveWorld } from '../../hooks/useLiveWorld'
import { useFinePointer } from '../../hooks/useMediaQuery'
import { chipAt, worlds } from '../../three/world/worlds'
import SectionTitle from '../ui/SectionTitle'

const COUNT = skills.length

// With the board behind it, the text goes where the camera leaves room (see
// three/machine/flight.js): beside the chips, or below them in an upright window.
const LAYOUT = {
  live: {
    section: 'wide:flex wide:min-h-svh wide:items-center wide:py-28 low:pt-20',
    columns: 'wide:grid-cols-[1fr_1.25fr]',
    text: 'wide:max-w-[28rem]',
  },
  flat: {
    section: 'lg:flex lg:min-h-svh lg:items-center lg:py-28',
    columns: 'lg:grid-cols-[1fr_1.25fr]',
    text: 'lg:max-w-[28rem]',
  },
}

// Physical keyboard: a letter presses the next skill that starts with it.
function useTypeToPress(enabled, press) {
  useEffect(() => {
    if (!enabled) return undefined
    const cursor = {}
    const onKey = (event) => {
      if (event.metaKey || event.ctrlKey || event.altKey || event.repeat) return
      const tag = event.target?.tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA' || event.target?.isContentEditable) return
      const letter = event.key?.toLowerCase()
      if (!letter || letter.length !== 1) return
      const matches = skills.flatMap((s, i) => (s.name.toLowerCase().startsWith(letter) ? [i] : []))
      if (!matches.length) return
      cursor[letter] = ((cursor[letter] ?? -1) + 1) % matches.length
      press(matches[cursor[letter]])
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [enabled, press])
}

function InfoCard({ index, live, onStep }) {
  const mouse = useFinePointer()
  const skill = skills[index]
  const category = skill && skillCategories[skill.category]
  const arrow =
    'grid h-11 w-11 place-items-center rounded-full border border-line text-ink transition hover:border-white/30 hover:bg-raised'
  return (
    <div className="glass flex min-h-[9rem] items-end justify-between gap-4 rounded-2xl p-5">
      <div className="self-start" aria-live="polite">
        {skill ? (
          <>
            <p className="flex items-center gap-2 text-sm" style={{ color: category.color }}>
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: category.color }} />
              {category.label}
            </p>
            <p className="display mt-2 text-3xl text-ink">{skill.name}</p>
            <p className="mt-2 text-ink/75">{skill.note}</p>
          </>
        ) : (
          <>
            <p className="display text-2xl text-ink">
              {!live ? 'Pick a skill.' : mouse ? 'Hover or press a chip.' : 'Tap a chip.'}
            </p>
            <p className="mt-2 text-ink/75">
              {mouse ? 'Typing R, N, M or A works too.' : 'Each one is wired to the processor.'}
            </p>
          </>
        )}
      </div>
      <div className="flex gap-2">
        <button type="button" className={arrow} aria-label="Previous skill" onClick={() => onStep(-1)}>
          <FiChevronLeft aria-hidden="true" />
        </button>
        <button type="button" className={arrow} aria-label="Next skill" onClick={() => onStep(1)}>
          <FiChevronRight aria-hidden="true" />
        </button>
      </div>
    </div>
  )
}

// The toolkit is a bank of real chips on the motherboard behind the page: the
// open side of this section is a window onto it, and hovering or pressing a
// chip lights it up and sends its signal to the processor.
export default function Skills() {
  const root = useRef(null)
  const live = useLiveWorld()
  const layout = live ? LAYOUT.live : LAYOUT.flat
  const visible = useInViewport(root, { margin: '-30% 0px' })
  const [active, setActive] = useState(-1)
  const [group, setGroup] = useState(null)

  const press = useCallback((index) => {
    setActive(index)
    setGroup(null)
    const { machine } = worlds
    if (!machine) return
    machine.group = null
    machine.press(index)
  }, [])
  useTypeToPress(visible, press)

  const choose = (id) => {
    const next = group === id ? null : id
    setGroup(next)
    setActive(-1)
    const { machine } = worlds
    if (!machine) return
    machine.group = next
    machine.active = -1
    if (next) machine.rollCall((skill) => skill.category === next)
  }

  // The chips report for duty, one after another, as the section arrives.
  useGSAP(
    () => {
      if (!live) return
      ScrollTrigger.create({
        trigger: root.current,
        start: 'top 55%',
        once: true,
        onEnter: () => worlds.machine?.rollCall(),
      })
    },
    { scope: root, dependencies: [live], revertOnUpdate: true },
  )

  const hover = (index) => {
    const { machine } = worlds
    root.current.style.cursor = index < 0 ? '' : 'pointer'
    if (!machine || machine.hover === index) return
    machine.hover = index
    if (index >= 0) setActive((machine.active = index))
  }
  const under = (event) =>
    event.target.closest('.glass, button')
      ? -1
      : chipAt({ x: (event.clientX / window.innerWidth) * 2 - 1, y: 1 - (event.clientY / window.innerHeight) * 2 })

  return (
    <section
      id="skills"
      ref={root}
      aria-labelledby="skills-title"
      className={`relative overflow-x-clip pb-28 ${layout.section}`}
      onPointerMove={(event) => live && event.pointerType === 'mouse' && hover(under(event))}
      onPointerLeave={() => live && hover(-1)}
      onClick={(event) => {
        const index = live ? under(event) : -1
        if (index < 0) return
        event.stopPropagation()
        press(index)
      }}
    >
      <div className={`section-shell grid items-center gap-12 ${layout.columns}`}>
        {live && <div aria-hidden="true" className="h-[46svh] wide:hidden" />}
        <div className="low:[&_.title-fade:last-child]:hidden">
          <SectionTitle
            id="skills-title"
            eyebrow="Toolkit"
            title={['My toolkit,', 'wired in.']}
            intro="The languages, frameworks and tools I reach for — from interface design to APIs, data, Python, LLMs and AI agents."
          />
          <div className={`mt-8 space-y-6 ${layout.text}`}>
            <InfoCard
              index={active}
              live={live}
              onStep={(by) => press(active < 0 ? (by > 0 ? 0 : COUNT - 1) : (active + by + COUNT) % COUNT)}
            />
            <ul className="flex flex-wrap gap-2 text-sm" aria-label="Light up a category">
              {Object.entries(skillCategories).map(([id, { label, color }]) => (
                <li key={id}>
                  <button
                    type="button"
                    aria-pressed={group === id}
                    onClick={() => choose(id)}
                    className="glass flex items-center gap-2 rounded-full px-3.5 py-2 text-ink transition hover:border-white/30 aria-pressed:border-[var(--tone)] aria-pressed:shadow-[0_0_22px_-6px_var(--tone)]"
                    style={{ '--tone': color }}
                  >
                    <span className="h-2.5 w-2.5 rounded-full bg-[var(--tone)]" />
                    {label}
                  </button>
                </li>
              ))}
            </ul>
          </div>
          {live && (
            <ul className="sr-only">
              {skills.map((skill) => (
                <li key={skill.id}>
                  {skill.name} — {skillCategories[skill.category].label}: {skill.note}
                </li>
              ))}
            </ul>
          )}
        </div>

        {!live && (
          <ul className="grid grid-cols-2 content-center gap-3 sm:grid-cols-4 lg:grid-cols-5">
            {skills.map((skill, i) => (
              <li key={skill.id}>
                <button
                  type="button"
                  onClick={() => press(i)}
                  aria-pressed={active === i}
                  className="keycap w-full justify-center px-2 text-sm aria-pressed:[--cap:var(--tone)] aria-pressed:[--cap-text:#0b1020]"
                  style={{
                    '--tone': skillCategories[skill.category].color,
                    opacity: group && group !== skill.category ? 0.35 : 1,
                  }}
                >
                  {skill.name}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
