import { useMemo } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { MONITOR_AT, placeAt } from '../../lib/journey'
import { gsap } from '../../lib/gsap'
import { frame, useStudio } from '../../lib/store'
import { fly } from '../../lib/travel'
import { SHOTS } from '../layout'
import { worlds } from '../world/worlds'
import { Path } from './path'

const { damp, smoothstep, smootherstep, lerp } = THREE.MathUtils
const INTRO_SECONDS = 3.2
const introEase = gsap.parseEase('power2.inOut')
const vector = (a) => new THREE.Vector3(...a)
const { atan, tan } = Math
const DEGREE = Math.PI / 180

// Width by height of the loader's photos, one for upright windows (see
// index.html and FRAMES in ../dev/photograph.js).
const PHOTO = { tall: 828 / 1792, wide: 2576 / 1080, limit: 4 / 5 }

// Past his left shoulder and into the monitor, until single pixels fill the
// view. It ends inside a word on the seventh line, whichever file is open.
// The first key is replaced by wherever the camera stands.
const DIVE = new Path([
  [0, [0, 0, 0], [0, 0, 0]],
  [0.2, [0.16, 1.5, 0.62], [0.66, 1.1, -1.3]],
  [0.3, [0.31, 1.34, -0.42], [0.76, 1.08, -1.38]],
  [0.37, [0.5, 1.2, -0.92], [0.7, 1.1, -1.38]],
  [0.43, [0.67, 1.128, -1.16], [0.69, 1.12, -1.38]],
  [0.48, [0.69, 1.123, -1.33], [0.69, 1.123, -1.4]],
  [MONITOR_AT, [0.69, 1.123, -1.352], [0.69, 1.123, -1.42]],
])

// Dev-only: ?cam=x,y,z,tx,ty,tz or window.__cam pins the camera, window.__place
// the position on the trip, and window.__still the opening shot.
if (import.meta.env.DEV) {
  window.__cam = new URLSearchParams(window.location.search).get('cam')?.split(',').map(Number) ?? null
}

// Follows the scroll position with a little inertia, so a notched mouse wheel
// still moves the camera like a dolly.
export function Trip({ reducedMotion }) {
  useFrame((_, delta) => {
    if (fly()) {
      frame.busy = true
      frame.heroProgress = Math.min(1, frame.place)
      return
    }
    let target = reducedMotion ? 0 : placeAt(frame.scroll)
    if (import.meta.env.DEV && window.__place !== undefined) target = window.__place
    const gap = Math.abs(target - frame.place)
    if (frame.jump || gap > 1.7) {
      frame.place = target
      // Arriving from outside it is a plain cut; otherwise light covers it.
      frame.jumped = frame.jump ? 'nav' : 'far'
      frame.jump = false
    } else frame.place = damp(frame.place, target, 5.2, delta)
    frame.busy = gap > 0.0015
    frame.heroProgress = Math.min(1, frame.place)
  }, -1)
  return null
}

// The studio camera: opening dolly, then it follows the story (wide while he
// walks in, closer while he says hello, over to the desk once he works) until
// the visitor scrolls and it flies into the monitor.
export default function CameraRig({ reducedMotion }) {
  const camera = useThree((s) => s.camera)
  const size = useThree((s) => s.size)
  const revealed = useStudio((s) => s.revealed)
  const phase = useStudio((s) => s.phase)
  const rig = useMemo(() => {
    const shots = Object.fromEntries(
      Object.entries(SHOTS).map(([name, s]) => [name, { position: vector(s.position), target: vector(s.target) }]),
    )
    const start = reducedMotion ? shots.desk : shots.wide
    return {
      shots,
      intro: reducedMotion ? 1 : 0,
      position: start.position.clone(),
      target: start.target.clone(),
      drift: new THREE.Vector3(),
      turn: new THREE.Vector3(),
      sway: new THREE.Vector2(),
      back: new THREE.Vector3(),
      at: new THREE.Vector3(),
      aim: new THREE.Vector3(),
      time: 0,
    }
  }, [reducedMotion])

  useFrame((_, delta) => {
    if (frame.world !== 'studio') return
    const { shots, position, target, at, aim, sway, back } = rig
    const dt = Math.min(delta, 0.05)
    if (!frame.calm) rig.time += dt
    if (import.meta.env.DEV && window.__still) Object.assign(rig, { intro: 0, time: 0 })
    else if (revealed && rig.intro < 1) rig.intro = Math.min(1, rig.intro + dt / INTRO_SECONDS)

    // Each part of the story has its shot; the camera eases over like a
    // slider: speed changes smoothly, so there is never a jolt.
    const shot =
      phase === 'greet' || phase === 'toChair'
        ? shots.greet
        : phase === 'work' || phase === 'break'
          ? shots.desk
          : shots.wide
    const pace = reducedMotion ? 400 : phase === 'greet' ? 1.5 : 1.1
    const follow = (value, velocity, goal) => {
      const n = Math.max(1, Math.ceil(dt / 0.02))
      for (let i = 0; i < n; i++) {
        const h = dt / n
        velocity.x += ((goal.x - value.x) * pace * pace - velocity.x * 2 * pace) * h
        velocity.y += ((goal.y - value.y) * pace * pace - velocity.y * 2 * pace) * h
        velocity.z += ((goal.z - value.z) * pace * pace - velocity.z * 2 * pace) * h
        value.addScaledVector(velocity, h)
      }
    }
    if (reducedMotion) {
      position.copy(shot.position)
      target.copy(shot.target)
    } else {
      follow(position, rig.drift, shot.position)
      follow(target, rig.turn, shot.target)
    }

    const aspect = size.width / size.height
    const progress = reducedMotion ? 0 : Math.min(frame.place, MONITOR_AT)
    at.copy(position)
    aim.copy(target)

    // Opening dolly. It starts on exactly what this window shows of the
    // loader's photo, whatever their shapes, and opens up from there.
    const photo = aspect <= PHOTO.limit ? PHOTO.tall : PHOTO.wide
    const opening = rig.intro < 1 ? introEase(rig.intro) : 1
    if (opening < 1) {
      at.lerpVectors(shots.intro.position, position, opening)
      aim.lerpVectors(shots.intro.target, target, opening)
    }
    const shape = lerp(photo, aspect, opening)
    const crop = lerp(Math.min(1, photo / aspect), 1, opening)

    // Portrait screens: step back so the room fits, and aim lower so it sits
    // in the top half, above the introduction.
    const calm = 1 - smootherstep(progress, 0.02, 0.2)
    const pull = shape < 1.2 ? (1.2 - shape) * 1.9 : 0
    if (pull > 0) {
      back.subVectors(at, aim).normalize()
      at.addScaledVector(back, pull * calm)
      at.z = Math.min(at.z, 6.3)
      // Then he moves down a little, for his speech bubble to clear the top bar.
      aim.y -= pull * lerp(0.62, 0.4, opening) * calm
    }

    if (progress > 0) {
      const first = DIVE.values[0]
      first[0] = at.x
      first[1] = at.y
      first[2] = at.z
      first[3] = aim.x
      first[4] = aim.y
      first[5] = aim.z
      DIVE.slopes[1] = DIVE.slope(1)
      const v = DIVE.sample(progress)
      at.set(v[0], v[1], v[2])
      aim.set(v[3], v[4], v[5])
    }

    sway.x = damp(sway.x, frame.pointer.x, 3, dt)
    sway.y = damp(sway.y, frame.pointer.y, 3, dt)
    const reach = Math.min(1, at.distanceTo(aim) / 4) * (1 - smoothstep(progress, 0.3, 0.42) * 0.9)
    at.x += (sway.x * 0.2 + Math.sin(rig.time * 0.33) * 0.02) * reach
    at.y += (sway.y * 0.09 + Math.sin(rig.time * 0.27 + 1) * 0.012) * reach

    const pinned = import.meta.env.DEV ? window.__cam : null
    if (pinned) {
      at.set(...pinned.slice(0, 3))
      aim.set(...pinned.slice(3, 6))
    }
    camera.position.copy(at)
    camera.lookAt(aim)

    // Close to the glass the lens may almost touch it.
    const near = lerp(0.04, 0.003, smoothstep(progress, 0.42, 0.47))
    // Wide screens: shift the frame right so the introduction has room.
    const beside = lerp(photo > 1 ? Math.min(aspect, 1) : 0, aspect > 1.15 ? 1 : 0, opening)
    const offset = pinned ? 0 : -6 * beside * calm
    const lens = lerp(36, 42, smoothstep(progress, 0.06, 0.24) * (1 - smoothstep(progress, 0.36, 0.46)))
    const fov = (crop < 1 ? (2 * atan(tan((lens / 2) * DEGREE) * crop)) / DEGREE : lens) + Math.abs(frame.rush) * 12
    if (camera.near !== near || Math.abs(camera.filmOffset - offset) > 0.001 || Math.abs(camera.fov - fov) > 0.001) {
      Object.assign(camera, { near, filmOffset: offset, fov })
      camera.updateProjectionMatrix()
    }

    // Focus settles on the screen as the lens passes his shoulder.
    const focus = worlds.focus
    if (focus) {
      focus.x = Math.max(0.05, at.distanceTo(aim))
      focus.y = 0.16
      focus.w = smoothstep(progress, 0.1, 0.2) * (1 - smoothstep(progress, 0.4, 0.45))
    }
  })

  return null
}
