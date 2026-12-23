import { studio } from './store'

const FONTS = ['700 64px "Syne Variable"', '500 16px "Onest Variable"', '500 16px "Martian Mono Variable"']

const advance = (value) => (s) => ({ loadProgress: Math.max(s.loadProgress, value) })
export const progress = (value) => studio.set(advance(value))

// A finished step of loading. The loader switches on one light for each and
// shows the note beside it; the mark appears in performance traces.
export function milestone(name, value, note = '') {
  performance.mark(`studio:${name}`)
  studio.set((s) => ({ ...advance(value)(s), milestones: { ...s.milestones, [name]: note } }))
}

let pending

// Loads the code of the 3D world, and the fonts it paints onto its screens.
export function loadScene() {
  pending ??= (async () => {
    progress(0.05)
    const [module] = await Promise.all([
      import('../three/World'),
      Promise.race([
        Promise.all(FONTS.map((font) => document.fonts.load(font))),
        new Promise((resolve) => setTimeout(resolve, 2500)),
      ]),
    ])
    return module
  })()
  return pending
}
