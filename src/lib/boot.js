import { arrive, rememberPlace } from './navigation'
import { studio } from './store'

// The loader. index.html shows a photo of the studio with the lights out before
// any script has arrived, and a plate of light switches that already work. Here
// every finished step of loading flips one of them. With all lights on, the
// photo gives way to the live scene, which starts from that same picture.

const STEPS = [
  // milestone (see sceneLoader.js), what goes on until it is reached
  ['engine', 'Starting the 3D engine'],
  ['room', 'Bringing in the furniture'],
  ['character', 'Calling Saravana'],
  ['ready', 'Wiring the lights'],
]
const GAP = 230 // ms between two lights, so that each of them can be seen
const HOLD = 420 // with all lights on
const FADE = 900
const PATIENCE = 5000 // then offer to go in without waiting
const LIMIT = 15000 // then go in anyway

export function openStudio() {
  const boot = document.getElementById('boot')
  const page = document.getElementById('root')
  if (!boot) return
  const label = boot.querySelector('.state label')
  const percent = boot.querySelector('.state span')
  const bar = boot.querySelector('progress')
  const facts = boot.querySelector('.facts')
  const skip = boot.querySelector('.skip')
  page.inert = true
  rememberPlace()

  let next = 0
  let last = -Infinity
  let timer = 0
  let inside = false

  const leave = () => {
    boot.dataset.state = 'open'
    const fade = boot.animate({ opacity: [1, 0] }, { duration: FADE, easing: 'ease-in-out', fill: 'forwards' })
    fade.onfinish = () => boot.remove()
  }

  // `early`: the visitor goes in while the scene is still on its way.
  const enter = (early) => {
    if (inside) return
    inside = true
    timers.forEach(clearTimeout)
    page.inert = false
    document.body.classList.remove('is-loading')
    arrive()
    if (early) boot.dataset.state = 'early'
    else leave()
    studio.set({ revealed: true })
  }

  const update = () => {
    const { loadProgress, milestones, sceneReady } = studio.get()
    if (sceneReady && inside) {
      unsubscribe()
      if (boot.dataset.state === 'early') leave()
      return
    }
    const value = Math.max(2, Math.round((sceneReady ? 1 : loadProgress) * 100))
    bar.value = value
    percent.textContent = `${value}%`
    // The lights follow one by one, however quickly the steps come in.
    clearTimeout(timer)
    if (next === STEPS.length || !(sceneReady || STEPS[next][0] in milestones)) return
    const wait = last + GAP - performance.now()
    if (wait > 0) {
      timer = setTimeout(update, wait)
      return
    }
    last = performance.now()
    const [name] = STEPS[next]
    document.getElementById(`light-${name}`).checked = true
    if (milestones[name]) facts.append(facts.textContent && ' · ', milestones[name])
    next += 1
    label.textContent = STEPS[next]?.[1] ?? 'Come on in'
    if (next === STEPS.length) setTimeout(enter, HOLD)
    else update()
  }

  skip.addEventListener('click', () => enter(true))
  const timers = [
    setTimeout(() => {
      skip.hidden = false
    }, PATIENCE),
    setTimeout(() => enter(true), LIMIT),
  ]
  const unsubscribe = studio.subscribe(update)
  update()
}
