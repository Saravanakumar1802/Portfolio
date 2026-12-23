import { frame } from '../../lib/store'

// The live worlds, for code outside the canvas tree (camera, render loop, page
// sections) that reads or nudges them. `feet` are the character's shoes,
// `answer(lines)` makes him say one of them, `focus` holds the lens settings
// of the render pipeline, `sign` is the illuminated name in the hero.
export const worlds = {
  studio: null,
  machine: null,
  tunnel: null,
  flight: null,
  feet: null,
  answer: null,
  pipeline: null,
  focus: null,
  sign: null,
}

const listeners = new Set()

// Runs `fn` with the motherboard world, now or as soon as it has loaded.
export function withMachine(fn) {
  if (worlds.machine) {
    fn(worlds.machine)
    return () => {}
  }
  listeners.add(fn)
  return () => listeners.delete(fn)
}

export function setMachine(machine) {
  worlds.machine = machine
  if (!machine) return
  listeners.forEach((fn) => fn(machine))
  listeners.clear()
}

const onStage = () => frame.world === 'machine' && worlds.machine && worlds.flight

// The skill chip under a point on the screen (-1 … 1 both ways), or -1.
export function chipAt(pointer) {
  if (!onStage()) return -1
  const { flight, machine } = worlds
  flight.ray.setFromCamera(pointer, flight.camera)
  return machine.pick(flight.ray.ray)
}

// Sparks where the visitor taps the bare board.
export function touchBoard(pointer) {
  const spot = onStage() && worlds.flight.onBoard(pointer, {})
  if (spot) worlds.machine.touch(spot.x, spot.z)
}
