import { SECTION_IDS } from '../data/sections'
import { frame } from './store'

// Choosing a section flies there instead of scrolling. Components call
// navigateTo(id); SectionTransition performs the move.
let handler = null

export function setNavigationHandler(fn) {
  handler = fn
  return () => {
    if (handler === fn) handler = null
  }
}

// `origin` is the element that was used, if any: the flight starts from it.
export function navigateTo(id, origin) {
  if (handler) handler(id, origin)
  else document.getElementById(id)?.scrollIntoView()
}

// Where the page has to be scrolled to for a section.
export function topOf(id) {
  const target = document.getElementById(id)
  return id === SECTION_IDS[0] || !target ? 0 : Math.max(0, target.getBoundingClientRect().top + window.scrollY)
}

// Instantly places a section at the top of the viewport and moves focus to it
// for keyboard and screen-reader users.
export function jumpTo(id) {
  const target = document.getElementById(id)
  if (!target) return
  const top = topOf(id)
  // The camera cuts there too instead of flying past everything in between.
  Object.assign(frame, { jump: true, scroll: top })
  window.scrollTo({ top, behavior: 'instant' })
  target.setAttribute('tabindex', '-1')
  target.focus({ preventScroll: true })
  history.replaceState(null, '', `#${id}`)
}

// Runs a change that makes the page longer or shorter while the visitor is
// reading, and keeps the section in view where it was.
export function holdPlace(change) {
  const sections = SECTION_IDS.map((id) => document.getElementById(id)).filter(Boolean)
  const top = (section) => section.getBoundingClientRect().top
  const held = sections.findLast((section) => top(section) < window.innerHeight / 2) ?? sections[0]
  const before = top(held)
  change()
  const y = held === sections[0] ? 0 : window.scrollY + top(held) - before
  frame.scroll = y
  window.scrollTo({ top: y, behavior: 'instant' })
}

// The page is built too late for the browser to find the place where a visitor
// left it, or the section a link points to, so both are done here.
const PLACE = 'place'

export function rememberPlace() {
  history.scrollRestoration = 'manual'
  const save = () => {
    try {
      if (document.visibilityState === 'hidden') sessionStorage.setItem(PLACE, Math.round(window.scrollY))
    } catch {
      // Storage may be blocked; a reload then starts at the top.
    }
  }
  // Phones drop background tabs without another word, so this is the moment.
  document.addEventListener('visibilitychange', save)
}

// Called once the page can be seen: back to the old place after a reload, right
// at the section after following a link to it, otherwise the studio.
export function arrive() {
  const id = window.location.hash.slice(1)
  let place = 0
  try {
    if (performance.getEntriesByType('navigation')[0].type !== 'navigate') place = Number(sessionStorage.getItem(PLACE))
  } catch {
    // Blocked, as above.
  }
  if (place > 0) {
    Object.assign(frame, { jump: true, scroll: place })
    window.scrollTo({ top: place, behavior: 'instant' })
  } else if (id !== SECTION_IDS[0] && SECTION_IDS.includes(id)) jumpTo(id)
}
