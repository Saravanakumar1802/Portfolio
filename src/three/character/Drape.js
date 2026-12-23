import * as THREE from 'three'

// Moves the shirt. scripts/avatar/cloth.py simulated its folds in a few poses;
// each arm and the torso take on the folds of whichever poses he is close to,
// so cloth creases as an elbow bends or he sits down. Breath and the hem, which
// swings with his hips, are layered on top.

const { damp } = THREE.MathUtils
const CLOSE = 0.42 // how far from a pose its folds reach
const BREATHS = 0.23 // a second
const SPRING = 70
const DRAG = 7

const ARM = (side) => [
  [`${side}_UpperArm`, `${side}_Forearm`],
  [`${side}_Forearm`, `${side}_Hand`],
]
const LIMBS = {
  L: { from: 'Spine2', segments: ARM('L') },
  R: { from: 'Spine2', segments: ARM('R') },
  T: {
    from: 'Pelvis',
    segments: [
      ['L_Thigh', 'L_Calf'],
      ['R_Thigh', 'R_Calf'],
    ],
    together: true,
  },
}

const position = (bone, target) => target.setFromMatrixPosition(bone.matrixWorld)

export class Drape {
  constructor(mesh, bones) {
    const { poses, rest, upright } = mesh.userData.drape
    const slot = mesh.morphTargetDictionary
    this.weights = mesh.morphTargetInfluences
    this.slot = slot
    this.hips = bones.Pelvis
    this.upright = new THREE.Quaternion(...upright)
    this.parts = Object.entries(LIMBS).map(([name, { from, segments, together }]) => ({
      from: bones[from],
      segments: segments.map((pair) => pair.map((bone) => bones[bone])),
      together,
      now: new Float32Array(together ? 3 : 6),
      rest: rest[name],
      poses: poses.map((pose, i) => ({ ...pose, i })).filter(({ part }) => part === name),
    }))
    this.time = 0
    this.at = null
    this.speed = new THREE.Vector3()
    this.swing = new THREE.Vector3()
    this.swinging = new THREE.Vector3()
    this.turn = new THREE.Quaternion()
    this.a = new THREE.Vector3()
    this.b = new THREE.Vector3()
  }

  // Where the limb points, seen from the bone it hangs on.
  look({ from, segments, together, now }) {
    const { a, b, turn } = this
    turn.setFromRotationMatrix(from.matrixWorld).invert()
    now.fill(0)
    segments.forEach(([start, end], i) => {
      position(end, b).sub(position(start, a)).normalize().applyQuaternion(turn)
      const at = together ? 0 : i * 3
      now[at] += b.x
      now[at + 1] += b.y
      now[at + 2] += b.z
    })
    if (!together) return
    const size = Math.hypot(...now)
    now.forEach((value, i) => (now[i] = value / size))
  }

  // `dt` 0 holds everything still but still follows the pose.
  update(dt) {
    const { weights } = this
    this.parts.forEach((part) => {
      this.look(part)
      const near = (pose) => {
        const gap = pose.reduce((sum, value, i) => sum + (value - part.now[i]) ** 2, 0)
        return Math.exp(-gap / (2 * CLOSE * CLOSE))
      }
      let total = near(part.rest) + 1e-6
      const each = part.poses.map(({ at }) => near(at))
      each.forEach((value) => (total += value))
      part.poses.forEach(({ i }, k) => (weights[i] = each[k] / total))
    })
    this.breathe(dt)
    this.sway(dt)
  }

  breathe(dt) {
    this.time += dt
    // In quicker than out, with a short rest after each breath.
    const t = (this.time * BREATHS) % 1
    const air = t < 0.4 ? Math.sin((t / 0.4) * Math.PI * 0.5) ** 2 : Math.cos(((t - 0.4) / 0.6) * Math.PI * 0.5) ** 2
    this.weights[this.slot.breath] = air
  }

  sway(dt) {
    const { a, b, speed, swing, swinging, turn } = this
    position(this.hips, a)
    if (!this.at) this.at = a.clone()
    if (dt > 0) {
      const step = Math.min(dt, 0.05)
      b.subVectors(a, this.at).divideScalar(dt)
      // A cut (skip, replay) is not a movement.
      if (b.length() > 4) b.set(0, 0, 0)
      ;['x', 'z'].forEach((k) => {
        const pace = damp(speed[k], b[k], 12, step)
        const push = (pace - speed[k]) / step
        speed[k] = pace
        // Cloth lags behind the hips and is held back by the air.
        swinging[k] += (-push * 0.9 - pace * 9 - swing[k] * SPRING - swinging[k] * DRAG) * step
        swing[k] = THREE.MathUtils.clamp(swing[k] + swinging[k] * step, -0.5, 0.5)
      })
    }
    this.at.copy(a)
    turn.setFromRotationMatrix(this.hips.matrixWorld).invert()
    b.copy(swing).applyQuaternion(turn).applyQuaternion(this.upright)
    this.weights[this.slot.swingX] = b.x
    this.weights[this.slot.swingZ] = b.z
  }
}
