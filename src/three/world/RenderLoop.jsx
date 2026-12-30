import { useEffect, useMemo } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { BOARD_AT, MONITOR_AT } from '../../lib/journey'
import { frame } from '../../lib/store'
import { Quality } from './quality'
import { RenderPipeline } from './RenderPipeline'
import { worlds } from './worlds'

const { smoothstep, damp } = THREE.MathUtils
// The board idles at half rate while nobody scrolls or moves the pointer. A
// picture that stands still, by the visitor's own setting or because they
// paused it, takes next to nothing.
const IDLE_AFTER = 1600
const IDLE_FRAME = 31
const STILL_FRAME = 400
// In the studio only lamps, tubes and screens glow. Lit surfaces, his shirt
// above all, stay below this and keep their outline.
const STUDIO_KNEE = new THREE.Vector2(0.9, 2.2)

// Rises to 1 at `at`, then clears again.
const swell = (x, at, before, after) => (x < at ? smoothstep(x, at - before, at) : 1 - smoothstep(x, at, at + after))

// Takes over rendering (priority 1). One world is drawn at a time; light
// washes over the picture whenever the trip crosses from one to the next.
export default function RenderLoop({ mirror, samples, focus, level = 0, reducedMotion }) {
  const gl = useThree((s) => s.gl)
  const setEvents = useThree((s) => s.setEvents)
  const camera = useThree((s) => s.camera)
  const pipeline = useMemo(() => new RenderPipeline(gl, { samples, focus }), [gl, samples, focus])
  const quality = useMemo(() => new Quality(pipeline, level), [pipeline, level])
  const state = useMemo(
    () => ({ world: 'studio', light: 1, rush: 0, owed: 0, last: 0, turn: 0, cursor: { x: 0, z: 0 }, lane: 0 }),
    [],
  )
  useEffect(() => {
    Object.assign(worlds, { pipeline, focus: focus ? pipeline.look.uFocus.value : null })
    return () => {
      Object.assign(worlds, { pipeline: null, focus: null })
      pipeline.dispose()
    }
  }, [pipeline, focus])
  useEffect(() => {
    if (import.meta.env.DEV)
      Object.assign(window, { __camera: camera, __pipeline: pipeline, __quality: quality, __frame: frame })
  }, [pipeline, quality, camera])

  useFrame(({ scene, camera, clock, size }, delta) => {
    const { studio, machine, tunnel, flight } = worlds
    const { place } = frame
    const still = reducedMotion || frame.calm
    const now = performance.now()
    const { look } = pipeline

    let next = place < MONITOR_AT || !tunnel ? 'studio' : place < BOARD_AT || !machine ? 'tunnel' : 'machine'
    // The board finished loading while the visitor waited in the cable: let
    // the light swell before cutting to it.
    const late =
      next === 'machine' && state.world === 'tunnel' && place > BOARD_AT + 0.03 && !frame.jumped && !frame.travel
    if (late && frame.flash < 0.95) {
      frame.flash = Math.min(1, frame.flash + delta * 3)
      next = 'tunnel'
    }
    if (next !== state.world) {
      // In flight, a burst of light covers the change of worlds.
      if (frame.travel) frame.flash = 0.55
      state.world = frame.world = next
      setEvents({ enabled: next === 'studio' })
      state.last = 0
    }
    if (frame.jumped === 'far') frame.flash = 1
    if (machine) {
      // The signal enters the board as the camera leaves the cable.
      if (place > BOARD_AT) machine.switchOn(true, frame.jumped === 'nav' || Boolean(frame.travel))
      else if (place < BOARD_AT - 0.1) machine.switchOn(false)
    }
    frame.jumped = false

    state.owed += delta
    // A new size empties the canvas, so then there is no waiting.
    const lively = next === 'machine' && machine.lively
    const idle = !frame.busy && !lively && now - frame.touched > IDLE_AFTER && size === state.size
    state.size = size
    if (idle && now - state.last < (still ? STILL_FRAME : next === 'machine' ? IDLE_FRAME : 0)) return
    const dt = Math.min(state.owed, 0.1)
    // Only frames that were due back to back say something about the speed.
    if (state.last && !(idle && (still || next === 'machine'))) quality.sample(now - state.last)
    state.last = now
    state.owed = 0

    // Like lightning: it strikes and is gone.
    if (!late) frame.flash = frame.flash > 0.03 ? frame.flash * Math.exp(-dt * 8) : 0
    const crossing =
      machine || place < 0.65
        ? Math.max(swell(place, MONITOR_AT, 0.014, 0.02), machine ? swell(place, BOARD_AT, 0.024, 0.026) : 0)
        : 0
    // It covers the cut while the visitor is on the move, and clears for
    // whoever stops right there.
    state.rush = still ? Number(frame.busy) : damp(state.rush, frame.busy ? 1 : 0, frame.busy ? 30 : 2.5, dt)
    look.uFlash.value.w = Math.max(frame.travel ? 0 : crossing * crossing * state.rush, frame.flash * frame.flash)

    // A flight between sections: speed blur and streaks of light.
    const speed = Math.abs(frame.rush)
    state.lane += frame.rush * dt * 1.5
    look.uRush.value.set(speed, state.lane)

    const aspect = size.width / size.height
    const passing = still ? 0 : dt
    look.uShade.value.set(0, 0)
    pipeline.knee.set(0, 0)
    if (next === 'studio') {
      state.light = 1
      studio?.rain.update(gl, passing)
      if (mirror && studio) {
        pipeline.resize()
        // Every other frame will do for a blurred reflection: the floor looks
        // it up through the camera it was taken with.
        const resized = mirror.resize(pipeline.size.x, pipeline.size.y)
        if (resized || state.turn++ % 2 === 0) mirror.render(gl, scene, camera)
      }
      pipeline.knee.copy(STUDIO_KNEE)
      look.uBloom.value = 0.09
      look.uSplit.value = speed * 0.12
      look.uVignette.value = 0.55
      look.uLight.value = 1
      pipeline.render(scene, camera, clock.elapsedTime)
      studio?.shareShadow()
    } else if (next === 'tunnel') {
      const progress = machine
        ? (place - MONITOR_AT) / (BOARD_AT - MONITOR_AT)
        : Math.min(0.6, (place - MONITOR_AT) / (BOARD_AT - MONITOR_AT))
      tunnel.update(dt, progress, aspect, frame.pointer, passing)
      look.uFocus.value.w = 0
      look.uBloom.value = 0.085
      look.uSplit.value = 0.05
      look.uVignette.value = 0.35
      look.uLight.value = 1
      pipeline.render(tunnel.scene, tunnel.camera, clock.elapsedTime)
    } else {
      flight.update(dt, place, aspect, frame.pointer, machine.time, frame.rush)
      const cursor = frame.hovering ? flight.onBoard(frame.pointer, state.cursor) : null
      machine.update(dt, { height: pipeline.size.y || 1080, calm: still, cursor })
      state.light = state.last ? damp(state.light, flight.light, 6, dt) : flight.light
      look.uFocus.value.w = 0
      look.uBloom.value = 0.11
      look.uSplit.value = 0.012 + speed * 0.16
      look.uVignette.value = 0.5
      look.uLight.value = state.light
      look.uShade.value.copy(flight.shade)
      pipeline.render(machine.scene, flight.camera, clock.elapsedTime)
    }
  }, 1)
  return null
}
