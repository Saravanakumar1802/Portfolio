import { SOUND_KEY, studio } from './store'

// Everything one can hear, his voice and the guitar, goes through one output
// with one switch. Browsers keep it shut until the visitor clicks, taps or
// presses a key, so the loader asks how they want to come in (see boot.js).

const Context = window.AudioContext ?? window.webkitAudioContext
let context
let output

const remember = (on) => {
  try {
    localStorage.setItem(SOUND_KEY, on ? 'on' : 'off')
  } catch {
    // Private windows may refuse; then it lasts for this visit.
  }
}

// `context` and the `output` to connect to, made on first use; null without
// Web Audio.
export function sound() {
  if (!context && Context) {
    context = new Context({ latencyHint: 'interactive' })
    output = context.createGain()
    output.gain.value = studio.get().sound ? 1 : 0
    output.connect(context.destination)
    const report = () => studio.set({ audible: context.state === 'running' })
    context.addEventListener('statechange', report)
    report()
  }
  return context ? { context, output } : null
}

// What is playing now would really be heard.
export const audible = () => context?.state === 'running' && studio.get().sound

// Works only while the browser sees a click, tap or key press.
export async function unlock() {
  const own = sound()
  if (!own || own.context.state === 'running') return
  await own.context.resume().catch(() => {})
}

// Whether sound would play without another click: the visitor touched the page
// already, or the browser trusts it from earlier visits.
export async function mayPlay() {
  if (!Context) return false
  if (navigator.userActivation?.hasBeenActive) {
    await unlock()
    return audible()
  }
  if (navigator.getAutoplayPolicy?.('audiocontext') === 'disallowed') return false
  const own = sound()
  own.context.resume().catch(() => {})
  await new Promise((resolve) => setTimeout(resolve, 120))
  return audible()
}

export function setSound(on) {
  remember(on)
  studio.set({ sound: on })
  if (on) unlock()
  if (output) output.gain.setTargetAtTime(on ? 1 : 0, context.currentTime, 0.03)
}

// Where the page asks nobody (a slow start, a visit that began in silence), the
// first touch opens the sound.
const gesture = () => {
  if (studio.get().sound && !audible()) unlock()
}
;['pointerup', 'keydown', 'click'].forEach((name) => window.addEventListener(name, gesture, true))

// He does not talk on in a tab nobody sees.
document.addEventListener('visibilitychange', () => {
  if (!context) return
  if (document.hidden) context.suspend().catch(() => {})
  else if (studio.get().sound) context.resume().catch(() => {})
})
