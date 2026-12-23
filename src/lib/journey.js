// Where the visitor is on the trip, worked out from the scroll position:
//   0 … 1            the hero: studio → monitor → cable → motherboard
//   1 … 2            gliding on to the processor
//   n + 2 … n + 2.5  station n, while its section is on screen
//   in between       travelling to the next station
// The camera, the electricity and the light all follow this one number.
export const STATIONS = ['about', 'experience', 'work', 'skills', 'contact']

// How far through the hero each world takes over.
export const MONITOR_AT = 0.5
export const BOARD_AT = 0.78

let marks = [
  [0, 0],
  [1, 0],
]

// Section positions only change when the layout does, so they are measured on
// resize instead of on every scroll event.
export function survey() {
  const view = window.innerHeight
  const hero = document.getElementById('home')
  if (!hero) return
  const next = [
    [0, 0],
    [Math.max(1, hero.offsetHeight - view), 1],
  ]
  STATIONS.forEach((id, i) => {
    const node = document.getElementById(id)
    if (!node) return
    const { top, bottom } = node.getBoundingClientRect()
    const floor = next.at(-1)[0] + 1
    const arrive = Math.max(floor, top + window.scrollY - view * 0.35)
    next.push([arrive, i + 2], [Math.max(arrive + 1, bottom + window.scrollY - view * 0.65), i + 2.5])
  })
  marks = next
}

export function placeAt(scroll) {
  let i = 1
  while (i < marks.length - 1 && scroll > marks[i][0]) i++
  const [x0, a] = marks[i - 1]
  const [x1, b] = marks[i]
  return a + (b - a) * Math.min(1, Math.max(0, (scroll - x0) / (x1 - x0)))
}

export function watchLayout() {
  survey()
  const observer = new ResizeObserver(survey)
  observer.observe(document.body)
  window.addEventListener('resize', survey)
  return () => {
    observer.disconnect()
    window.removeEventListener('resize', survey)
  }
}
