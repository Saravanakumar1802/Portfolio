import { useSyncExternalStore } from 'react'

// A minimal external store shared by the DOM and the 3D scene, so the
// canvas can read/write state without re-rendering the React tree.
function createStore(initial) {
  let state = initial
  const listeners = new Set()

  return {
    get: () => state,
    set(partial) {
      const next = typeof partial === 'function' ? partial(state) : partial
      state = { ...state, ...next }
      listeners.forEach((listener) => listener())
    },
    subscribe(listener) {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
  }
}

// The visitor's choice from an earlier visit; with sound unless they said no.
export const SOUND_KEY = 'studio-sound'
const savedSound = () => {
  try {
    return localStorage.getItem(SOUND_KEY) !== 'off'
  } catch {
    return true
  }
}

export const studio = createStore({
  // The 3D world can run; set to false if the browser refuses a context.
  webgl: 'WebGL2RenderingContext' in window,
  // 0 → 1 while the 3D chunk downloads and shaders compile, and the steps that
  // are done: engine, room, character, ready (see lib/sceneLoader.js).
  loadProgress: 0,
  milestones: {},
  // The loader has finished and revealed the page.
  revealed: false,
  // The canvas compiled and rendered its first frames.
  sceneReady: false,
  // The character model has loaded (the loader waits for it).
  avatarReady: false,
  // Character story: 'waiting' | 'enter' | 'greet' | 'toChair' | 'work' | 'break'
  phase: 'waiting',
  // Something covers the whole page (a dialog), so the canvas can rest.
  covered: false,
  // Ongoing motion paused by the visitor (mirrored in frame.calm).
  calm: false,
  // Text shown in the character's speech bubble ('' hides it).
  speech: '',
  // Sound is wanted, and the browser lets it play (see lib/sound.js).
  sound: savedSound(),
  audible: false,
  lampOn: true,
  // Incremented to ask the director to replay / skip the intro.
  replayToken: 0,
  skipToken: 0,
})

// Values written every frame live outside React state entirely.
export const frame = {
  // Scroll position in pixels, and where that puts the visitor on the trip
  // (see lib/journey.js), eased. `heroProgress` is the part inside the hero.
  scroll: 0,
  place: 0,
  heroProgress: 0,
  world: 'studio',
  pointer: { x: 0, y: 0 },
  // The pointer is a mouse, which can hover.
  hovering: false,
  // When the visitor last scrolled or moved the pointer.
  touched: 0,
  // The camera is still catching up with the scroll position.
  busy: false,
  // Set by in-page navigation: go there at once instead of flying.
  jump: false,
  jumped: false,
  // A flight to another section (see lib/travel.js) and its speed, negative
  // on the way back out.
  travel: null,
  rush: 0,
  // The line he is saying and how far he has got (see character/Voice.js).
  line: null,
  spoken: 0,
  // The visitor has heard his voice.
  heard: false,
  // Light washing over the picture (0 … 1), fading by itself.
  flash: 0,
  calm: false,
}

export function setCalm(calm) {
  frame.calm = calm
  frame.touched = performance.now()
  document.documentElement.toggleAttribute('data-calm', calm)
  studio.set({ calm })
}

export function useStudio(selector) {
  return useSyncExternalStore(studio.subscribe, () => selector(studio.get()))
}
