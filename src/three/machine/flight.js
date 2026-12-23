import * as THREE from 'three'
import { Path } from '../camera/path'

// The camera's route over the motherboard. Places are explained in
// lib/journey.js; each station frames the part its section is about.

const cpu = [-0.6, 0.3, -0.8]
const LANDSCAPE = [
  // Out of the display port, low along the traces, past the memory towers …
  [0.78, [5.0, 0.3, -4.46], [3.0, 0.24, -4.62], { fov: 48 }],
  [0.85, [3.55, 0.3, -4.68], [1.4, 0.24, -4.6], { fov: 48 }],
  [0.92, [2.15, 0.62, -4.75], [0.1, 0.35, -3.2], { fov: 44 }],
  [1.0, [1.25, 1.55, -4.25], [-0.45, 0.3, -1.0], { fov: 40 }],
  // … and around the processor as the board wakes up.
  [1.45, [1.95, 2.35, -1.6], cpu, { fov: 38 }],
  // About: the processor.
  [2.0, [1.05, 1.62, 1.75], [-0.5, 0.25, -0.8], { light: 0.6 }],
  [2.5, [0.35, 1.8, 2.2], [-0.6, 0.2, -0.75], { light: 0.6 }],
  [2.72, [1.4, 2.6, 0.2], [2.4, 0.9, -1.2]],
  [2.88, [2.35, 2.2, -3.6], [2.75, 0.8, -1.4]],
  // Experience: between the memory modules, one per branch of work.
  [3.0, [2.75, 1.0, -4.95], [2.75, 0.72, 0.4], { shift: -0.2, light: 0.8, shade: 0.72 }],
  [3.5, [2.75, 0.88, -1.9], [2.75, 0.62, 3.4], { shift: -0.2, light: 0.8, shade: 0.72 }],
  [3.7, [2.75, 1.0, 1.35], [2.3, 0.35, 3.6]],
  // Work: the graphics processor.
  [4.0, [4.35, 1.35, 3.5], [1.6, 0.05, 3.25], { shift: -0.16, light: 0.8, shade: 0.75 }],
  [4.1, [3.95, 1.34, 4.6], [1.62, 0.05, 3.22], { light: 0.55, shade: 0.3 }],
  [4.25, [2.6, 1.3, 5.7], [1.65, 0.05, 3.2], { light: 0.5 }],
  [4.5, [-0.35, 1.3, 4.9], [1.6, 0.05, 3.2], { light: 0.55 }],
  [4.76, [-2.4, 2.1, 5.7], [-3.1, 0, 3.0]],
  // Toolkit: one chip per skill, kept clear of the text on the left.
  [5.0, [-3.8, 5.9, 7.5], [-3.8, 0, 3.05], { shift: -0.24, shade: 0.7 }],
  [5.5, [-3.7, 5.8, 7.4], [-3.8, 0, 3.05], { shift: -0.24, shade: 0.7 }],
  [5.76, [-4.2, 1.8, 1.6], [-5.0, 0.4, -2.4]],
  // Contact: the optical link that leaves the machine.
  [6.0, [-3.75, 1.15, -2.0], [-5.75, 0.5, -4.7], { light: 0.78, shade: 0.55 }],
  [6.5, [-4.55, 1.0, -2.75], [-7.4, 0.9, -6.4], { light: 0.78, shade: 0.55 }],
]

// Narrow screens see less to the sides and carry text across the full width.
const PORTRAIT = LANDSCAPE.map(([place, position, target, options = {}]) => {
  const { fov = 36, light = 1, shade = 0 } = options
  // The whole bank of chips in the top half, the text below it.
  if (place === 5 || place === 5.5)
    return [place, [-3.85, 8.9, 9.1], [-3.85, 0, 4.75], { fov: 50, light: 0.95, shade: 0.7 }]
  return [place, position, target, { fov: fov + 18, light: light * (1 - shade * 0.6) }]
})

const { damp, degToRad, radToDeg } = THREE.MathUtils
// Windows narrower than this see more above and below, never less to the sides.
const ROOMY = 1.6

export class Flight {
  constructor() {
    this.camera = new THREE.PerspectiveCamera(36, 1, 0.04, 60)
    this.wide = new Path(LANDSCAPE)
    this.tall = new Path(PORTRAIT)
    this.target = new THREE.Vector3()
    this.sway = new THREE.Vector2()
    this.ray = new THREE.Raycaster()
    this.scratch = new THREE.Vector3()
    this.light = 1
    // Darkness of the left side and of the lower half.
    this.shade = new THREE.Vector2()
  }

  // `rush` is the speed of a flight between sections: the view widens and the
  // camera leans into it.
  update(dt, place, aspect, pointer, time, rush = 0) {
    const { camera, target, sway } = this
    const tall = aspect < 1
    const v = (tall ? this.tall : this.wide).sample(place)
    sway.x = damp(sway.x, pointer.x, 3, dt)
    sway.y = damp(sway.y, pointer.y, 3, dt)
    camera.position.set(v[0], v[1], v[2])
    target.set(v[3], v[4], v[5])
    const reach = camera.position.distanceTo(target)
    camera.lookAt(target)
    // Pointer parallax and a hint of drift, so the shot never freezes.
    camera.translateX((sway.x * 0.045 + Math.sin(time * 0.31) * 0.006) * reach)
    camera.translateY((sway.y * 0.028 + Math.sin(time * 0.23 + 1) * 0.005) * reach)
    camera.lookAt(target)
    camera.rotateZ(rush * 0.16)
    const speed = Math.abs(rush)
    camera.fov =
      (tall || aspect >= ROOMY ? v[6] : radToDeg(2 * Math.atan((Math.tan(degToRad(v[6] / 2)) * ROOMY) / aspect))) +
      speed * 26
    camera.aspect = aspect
    camera.filmOffset = v[7] * camera.getFilmWidth()
    camera.updateProjectionMatrix()
    camera.updateMatrixWorld()
    this.light = v[8] + (1.1 - v[8]) * speed
    this.shade.set(tall ? 0 : v[9], tall ? v[9] : 0).multiplyScalar(1 - speed)
  }

  // Where a point on the screen (-1 … 1) lands on the board.
  onBoard(pointer, out) {
    this.ray.setFromCamera(pointer, this.camera)
    const { origin, direction } = this.ray.ray
    const t = -origin.y / direction.y
    if (!(t > 0)) return null
    out.x = origin.x + direction.x * t
    out.z = origin.z + direction.z * t
    return Math.abs(out.x) < 6.4 && Math.abs(out.z) < 5.2 ? out : null
  }

  // The opposite: where a point of the board appears, in pixels.
  onScreen(x, y, z, width, height) {
    const p = this.scratch.set(x, y, z).project(this.camera)
    return { x: (p.x / 2 + 0.5) * width, y: (0.5 - p.y / 2) * height }
  }
}
