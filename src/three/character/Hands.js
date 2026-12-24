import * as THREE from 'three'
import { HOME_ROW } from '../world/keyCodes'
import { reach, setWorldRotation, share, twistOf } from './limbs'

// Touch-typing. Every fingertip has its own place on the real keyboard: it
// rests on the home row, sets off early for its next key, lands on the cap in
// the moment the letter appears, rides it down and comes back. The hand only
// drifts along as far as the fingers need it to, and the joints follow from
// where the tips are.

// Height of a cap's dished top above the board, by row (scripts/studio/desk.py).
const TOP = [0.0259, 0.0255, 0.025, 0.0246, 0.0249, 0.0252]
const TRAVEL = 0.0032
const SET_OFF = 0.26 // seconds before the key is due
const DROP = 0.055 // the last part of that is the stroke itself
const REACH = { x: 0.005, far: 0.004, near: 0.007 } // how far a tip strays before the hand comes along
const FASTEST = 27 // radians per second a joint can turn
const TIP_BEND = 0.58 // the last joint bends along with the middle one

// A relaxed, curved hand over the home row: sideways (positive towards the
// thumb), first and middle joint. The longer a finger, the more it bends. These
// angles and the turn of the hand below are the best fit for his bones.
const CURL = { 1: [0.16, 0.58, 0.79], 2: [-0.01, 0.4, 1.25], 3: [0.07, 0.46, 1.045], 4: [-0.155, 0.67, 0.565] }
// Ball of each fingertip: along the last bone, towards the palm, radius.
const BALL = {
  0: [0.018, 0.0011, 0.0082],
  1: [0.0139, -0.002, 0.007],
  2: [0.0142, -0.0022, 0.0076],
  3: [0.0128, -0.0016, 0.007],
  4: [0.0115, -0.0016, 0.0057],
}
const FINGERS = [0, 1, 2, 3, 4]
const X = new THREE.Vector3(1, 0, 0)
const Y = new THREE.Vector3(0, 1, 0)
const Z = new THREE.Vector3(0, 0, 1)
const { clamp, smoothstep } = THREE.MathUtils

// What is left of a distance once the fingers have covered their share.
const beyond = (d, below, above) => (d < 0 ? Math.min(0, d + below) : Math.max(0, d - above))

const q = new THREE.Quaternion()
const turn = new THREE.Quaternion()
const goal = new THREE.Vector3()
const v = new THREE.Vector3()
const probe = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()]

// One finger: where its ball is, in the hand's own space, for three angles
// (sideways, first joint, middle joint), and back.
class Finger {
  constructor(joints, number, inward) {
    this.joints = joints
    this.number = number
    this.thumb = number === 0
    this.base = joints.map((joint) => joint.quaternion.clone())
    this.root = joints[0].position.clone()
    this.bones = [joints[1].position.x, joints[2].position.x]
    ;[this.length, this.pad, this.radius] = BALL[number]
    // Outer fingers lean towards the middle one as they bend.
    const e = new THREE.Matrix4().makeRotationFromQuaternion(this.base[0]).elements
    this.lean = this.thumb ? 0 : Math.atan2(e[6], e[5]) * 0.6
    this.rest = this.thumb ? [0.15 * inward, 0.19, 0.02] : [CURL[number][0] * inward, ...CURL[number].slice(1)]
    this.angles = [...this.rest]
    this.shown = [...this.rest]
    this.limits = this.thumb
      ? [
          [-0.7, 0.7],
          [-0.7, 0.7],
          [-0.35, 0.8],
        ]
      : [
          [-0.45, 0.45],
          [-0.4, 1.3],
          [0.08, 1.7],
        ]
    this.at = new THREE.Vector3() // the ball now, in the room
    this.from = new THREE.Vector3()
    this.home = new THREE.Vector3()
    this.stroke = null
    this.press = 0
  }

  // Rotation of joint `i` for a set of angles.
  bend(i, angles, out) {
    const [side, first, middle] = angles
    if (this.thumb) {
      out.copy(this.base[i])
      if (i === 0) out.multiply(turn.setFromAxisAngle(Y, side))
      return out.multiply(turn.setFromAxisAngle(Z, i === 0 ? first : middle))
    }
    if (i > 0) return out.setFromAxisAngle(Z, i === 1 ? middle : middle * TIP_BEND)
    return out
      .setFromAxisAngle(Y, side)
      .multiply(turn.setFromAxisAngle(X, this.lean))
      .multiply(turn.setFromAxisAngle(Z, first))
  }

  ball(angles, out) {
    out.set(this.length, this.pad, 0).applyQuaternion(this.bend(2, angles, q))
    out.x += this.bones[1]
    out.applyQuaternion(this.bend(1, angles, q))
    out.x += this.bones[0]
    return out.applyQuaternion(this.bend(0, angles, q)).add(this.root)
  }

  // Angles that bring the ball to `target`. They start from the last frame's,
  // so one or two damped Newton steps usually do.
  solve(target) {
    const a = this.angles
    const H = 1e-3
    const [p0, ...cols] = probe
    for (let n = 0; n < 6; n++) {
      this.ball(a, p0)
      if (p0.distanceToSquared(target) < 1e-8) return
      cols.forEach((col, i) => {
        a[i] += H
        this.ball(a, col).sub(p0).divideScalar(H)
        a[i] -= H
      })
      const [c0, c1, c2] = cols
      const ex = target.x - p0.x
      const ey = target.y - p0.y
      const ez = target.z - p0.z
      // Least squares, lightly tied to the relaxed hand: (JᵀJ + d) x = Jᵀe
      const d = this.thumb ? 6e-5 : 4e-6
      const pull = this.thumb ? 1.5e-6 : 0
      const m00 = c0.dot(c0) + d
      const m11 = c1.dot(c1) + d
      const m22 = c2.dot(c2) + d
      const m01 = c0.dot(c1)
      const m02 = c0.dot(c2)
      const m12 = c1.dot(c2)
      const b = cols.map((c, i) => c.x * ex + c.y * ey + c.z * ez + (this.rest[i] - a[i]) * pull)
      const k0 = m11 * m22 - m12 * m12
      const k1 = m02 * m12 - m01 * m22
      const k2 = m01 * m12 - m02 * m11
      const det = m00 * k0 + m01 * k1 + m02 * k2
      const step = [
        (k0 * b[0] + k1 * b[1] + k2 * b[2]) / det,
        (k1 * b[0] + (m00 * m22 - m02 * m02) * b[1] + (m01 * m02 - m00 * m12) * b[2]) / det,
        (k2 * b[0] + (m01 * m02 - m00 * m12) * b[1] + (m00 * m11 - m01 * m01) * b[2]) / det,
      ]
      step.forEach((s, i) => (a[i] = clamp(a[i] + clamp(s, -0.5, 0.5), ...this.limits[i])))
    }
  }

  // `soon`: 1 while the finger strikes, when it has to be exact. Otherwise the
  // joints ease into place.
  pose(weight, dt, soon) {
    const k = 1 - (1 - soon) * Math.exp(-dt * 26)
    this.angles.forEach(
      (angle, i) => (this.shown[i] += clamp((angle - this.shown[i]) * k, -FASTEST * dt, FASTEST * dt)),
    )
    this.joints.forEach((joint, i) => joint.quaternion.slerp(this.bend(i, this.shown, q), weight))
  }
}

export class Hands {
  constructor(avatar, keys, board) {
    this.bones = avatar.bones
    this.board = board
    this.keys = keys
    this.target = new THREE.Vector3()
    this.sides = {}
    ;['L', 'R'].forEach((name) => {
      const inward = name === 'L' ? 1 : -1 // seen from behind him, facing the desk
      const x = new THREE.Vector3(inward * 0.2, 0.11, -0.975).normalize()
      const y = new THREE.Vector3(0, -0.99, -0.11)
      y.addScaledVector(x, -y.dot(x)).normalize()
      const z = new THREE.Vector3().crossVectors(x, y)
      const rotation = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z))
      const fingers = FINGERS.map(
        (f) =>
          new Finger(
            ['', '1', '2'].map((joint) => this.bones[`${name}_Finger${f}${joint}`]),
            f,
            inward,
          ),
      )
      // The relaxed hand over the home row decides where the wrist is.
      const wrist = new THREE.Vector3()
      fingers.slice(1).forEach((finger) => {
        this.above({ label: HOME_ROW[name][finger.number], hand: name }, finger, finger.home)
        wrist.add(finger.home).sub(finger.ball(finger.rest, v).applyQuaternion(rotation))
      })
      wrist.divideScalar(4)
      // The thumb hangs over the space bar wherever that hand puts it.
      const [thumb] = fingers
      thumb.ball(thumb.rest, v).applyQuaternion(rotation).add(wrist)
      this.above({ label: 'Space', hand: name }, thumb, thumb.home)
      const bar = thumb.home.x
      thumb.home.x = clamp(v.x, bar - 0.05, bar + 0.05)
      fingers.forEach((finger) => finger.at.copy(finger.home))
      this.sides[name] = {
        inward,
        rotation,
        inverse: rotation.clone().invert(),
        fingers,
        twist: twistOf(this.bones[`${name}_Hand`].quaternion),
        arm: [`${name}_UpperArm`, `${name}_Forearm`, `${name}_Hand`].map((bone) => this.bones[bone]),
        wrist,
        bar,
        nudge: new THREE.Vector3(),
        offset: new THREE.Vector3(),
        speed: new THREE.Vector3(),
        goal: new THREE.Vector3(),
        pole: new THREE.Vector3(inward * -0.8, -0.75, 0.35).normalize(),
      }
    })
  }

  // Shift, Ctrl and Alt are there twice: each hand takes its own.
  index({ label, hand }) {
    const first = this.keys.findIndex((key) => key.label === label)
    if (hand === 'L' || label === 'Space') return first
    return this.keys.findLastIndex((key) => key.label === label)
  }

  // Where the ball of a finger is when it touches the middle of a key.
  above(code, finger, out) {
    const key = this.keys[this.index(code)] ?? this.keys[this.index({ label: 'Space' })]
    const { x } = key
    out.set(x, TOP[key.row], key.z + (finger.thumb ? -0.002 : 0.001)).applyMatrix4(this.board)
    if (key.label === 'Space' && finger.home.y) out.x = finger.home.x
    out.y += finger.radius
    return out
  }

  // Moves one fingertip on by a frame.
  travel(finger, side, dt, time, typist) {
    const clock = typist?.clock ?? 0
    if (finger.stroke && (!typist || clock > finger.stroke.at + finger.stroke.hold)) finger.stroke = null
    if (!finger.stroke && typist) {
      const next = typist.plan.find(({ key }) => key.finger === finger.number && this.sides[key.hand] === side)
      if (next && next.at - clock < SET_OFF) {
        finger.stroke = next
        finger.begin = clock
        finger.from.copy(finger.at)
        finger.goal = this.above(next.key, finger, finger.goal ?? new THREE.Vector3())
        // Any part of the space bar will do.
        if (finger.thumb) finger.goal.x = clamp(finger.home.x + side.offset.x, side.bar - 0.05, side.bar + 0.05)
      }
    }
    const { stroke, at, from } = finger
    const down = stroke && clock >= stroke.at
    finger.press += ((down ? 1 : 0) - finger.press) * Math.min(1, dt * (down ? 60 : 26))
    if (stroke) {
      const left = Math.max(0, stroke.at - clock)
      const far = Math.hypot(finger.goal.x - from.x, finger.goal.z - from.z)
      const lift = (finger.thumb ? 0.006 : 0.0085) + far * 0.12
      const s = smoothstep(clock, finger.begin, Math.max(finger.begin + 0.01, stroke.at - 0.02))
      at.lerpVectors(from, finger.goal, s)
      // Up while travelling, then straight down onto the cap.
      const rise = smoothstep(clock, finger.begin, Math.max(finger.begin + 0.01, stroke.at - DROP))
      at.y += lift * rise * Math.min(1, left / DROP) ** 1.4
      if (down) at.y = finger.goal.y - TRAVEL * finger.press
      return
    }
    // At rest: on its home key, or as near to it as the hand allows, and
    // clear of the caps while the hand is somewhere else.
    goal.copy(finger.home)
    const { offset, nudge } = side
    goal.x += beyond(offset.x + nudge.x, REACH.x, REACH.x)
    goal.z += beyond(offset.z + nudge.z, REACH.near, REACH.far)
    const away = Math.min(1, Math.hypot(goal.x - finger.home.x, goal.z - finger.home.z) / 0.008)
    goal.y += 0.0007 + away * 0.0055 + (1 + Math.sin(time * 0.9 + finger.number * 1.7 + side.inward)) * 0.0005
    at.lerp(goal, 1 - Math.exp(-dt * 17))
  }

  // How far the hand goes along with the keys it is about to strike: between
  // them if they follow closely, and in time within reach of the next one.
  lean(side, typist) {
    side.goal.set(0, 0, 0)
    if (!typist) return
    let sum = 0
    side.fingers.forEach(({ stroke, thumb, goal: key, home }) => {
      if (!stroke) return
      const wait = stroke.at - typist.clock
      const weight = wait > 0 ? 1 / (0.03 + wait) ** 2 : 1 / (0.03 - wait * 1.5) ** 2
      if (!thumb) {
        const dx = key.x - home.x
        const dz = key.z - home.z
        v.set(
          beyond(dx, REACH.x, REACH.x) || dx * 0.4,
          // the hand sinks as the fingers stretch away from it
          (key.y - home.y) * 0.8 - Math.max(0, -dz) * 0.4,
          beyond(dz, REACH.far, REACH.near) || dz * 0.4,
        )
        side.goal.addScaledVector(v, weight)
      }
      sum += weight
    })
    if (sum) side.goal.divideScalar(sum)
  }

  update(dt, weight, time, typist) {
    ;['L', 'R'].forEach((name) => {
      const side = this.sides[name]
      side.fingers.forEach((finger) => this.travel(finger, side, dt, time, typist))
      this.lean(side, typist)
      // Critically damped, so the hand glides between keys.
      const n = Math.max(1, Math.ceil(dt / 0.006))
      for (let i = 0; i < n; i++) {
        const h = dt / n
        side.speed.addScaledVector(v.subVectors(side.goal, side.offset), 1600 * h).multiplyScalar(Math.exp(-80 * h))
        side.offset.addScaledVector(side.speed, h)
      }
      if (weight <= 0.001) return
      const [upper, lower, hand] = side.arm
      const press = Math.max(...side.fingers.map((finger) => finger.press))
      this.target.copy(side.wrist).add(side.offset).add(side.nudge)
      this.target.y += Math.abs(side.speed.x) * 0.008 - press * 0.0012 + Math.sin(time * 1.3 + side.inward) * 0.0008
      reach(upper, lower, hand, this.target, side.pole, weight)
      share(lower, side.twist, side.rotation, weight * 0.7)
      setWorldRotation(hand, side.rotation, weight)
      const settled = weight > 0.98
      if (settled) this.target.setFromMatrixPosition(hand.matrixWorld)
      side.fingers.forEach((finger) => {
        finger.solve(v.subVectors(finger.at, this.target).applyQuaternion(side.inverse))
        const { stroke } = finger
        finger.pose(weight, dt, stroke ? smoothstep(typist.clock, stroke.at - 0.09, stroke.at - 0.02) : 0)
      })
      hand.updateWorldMatrix(false, true)
      // Whatever the finger about to strike cannot reach, the hand makes up.
      let first = null
      side.fingers.forEach((finger) => {
        const { stroke } = finger
        if (stroke && stroke.at - typist.clock < 0.1 && (!first || stroke.at > first.stroke.at)) first = finger
      })
      if (first && settled) {
        first.ball(first.angles, v).applyQuaternion(side.rotation).add(this.target)
        side.nudge.addScaledVector(goal.subVectors(first.at, v).clampLength(0, 0.012), 1 - Math.exp(-dt * 40))
      } else side.nudge.multiplyScalar(Math.exp(-dt * 12))
    })
  }
}
