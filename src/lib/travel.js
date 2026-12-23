import { placeAt } from './journey'
import { frame } from './store'

// Choosing a section flies there: the same camera, on the same route as when
// scrolling, in little more than a second. The page itself jumps while it is
// out of sight (see components/layout/SectionTransition.jsx).

// How much of a flight each stretch of the route takes: [place, so far].
const LEGS = [
  [0, 0],
  [0.5, 1.1], // out of the room, into the monitor
  [0.78, 1.8], // the cable
  [1, 2.1],
  [2, 2.9],
  [3, 3.7],
  [4, 4.5],
  [5, 5.3],
  [6, 6.1],
  [7, 6.9],
]

const convert = (value, from, to) => {
  const i = Math.max(
    1,
    Math.min(
      LEGS.length - 1,
      LEGS.findIndex((leg) => leg[from] >= value),
    ),
  )
  const [a, b] = [LEGS[i - 1], LEGS[i]]
  return a[to] + ((b[to] - a[to]) * (value - a[from])) / (b[from] - a[from])
}

// Slow at both ends, with most of the speed in the middle.
const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2)

// Starts a flight to the place that belongs to a scroll position. Returns how
// long it takes, in seconds, and whether it goes deeper in or back out.
export function depart(scroll) {
  const from = convert(frame.place, 0, 1)
  const to = convert(placeAt(scroll), 0, 1)
  const seconds = Math.min(1.5, 0.95 + Math.abs(to - from) * 0.1)
  const direction = to < from ? -1 : 1
  frame.travel = { from, scroll, start: performance.now(), seconds, direction }
  return { seconds, direction }
}

// Moves frame.place along; false once there is no flight.
export function fly() {
  const { travel } = frame
  if (!travel) return false
  const t = (performance.now() - travel.start) / 1000 / travel.seconds
  frame.touched = performance.now()
  frame.jump = false
  if (t >= 1) {
    Object.assign(frame, { place: placeAt(frame.scroll), travel: null, rush: 0 })
    return true
  }
  const to = convert(placeAt(travel.scroll), 0, 1)
  frame.place = convert(travel.from + (to - travel.from) * ease(t), 1, 0)
  // How fast it is right now: 0 at both ends, 1 halfway.
  frame.rush = travel.direction * Math.sin(Math.PI * t) ** 1.5
  return true
}
