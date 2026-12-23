import * as THREE from 'three'
import { HOME_ROW } from '../world/keyCodes'
import { reach, setWorldRotation } from './limbs'

// Touch-typing. Both arms reach for the real keyboard with inverse kinematics;
// each stroke carries the hand to its key and flexes the finger that hits it.

const CURL = { 1: [0.5, 0.62, 0.35], 2: [0.56, 0.66, 0.36], 3: [0.54, 0.64, 0.34], 4: [0.46, 0.55, 0.3] }
const TIP = 0.021 // last joint to fingertip
const HOVER = 0.007
const Z = new THREE.Vector3(0, 0, 1)

export class Hands {
  constructor(avatar, keys, board) {
    this.bones = avatar.bones
    this.board = board
    this.keys = Object.fromEntries(keys.map((key, index) => [key.label, { ...key, index }]))
    this.time = 0
    this.sides = {}
    const v = new THREE.Vector3()
    ;['L', 'R'].forEach((side) => {
      const inward = side === 'L' ? 1 : -1 // seen from behind him, facing the desk
      const x = new THREE.Vector3(inward * 0.2, -0.13, -1).normalize()
      const y = new THREE.Vector3(inward * -0.06, -1, 0.13)
      y.addScaledVector(x, -y.dot(x)).normalize()
      const z = new THREE.Vector3().crossVectors(x, y)
      const rotation = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z))
      const fingers = {}
      const centre = new THREE.Vector3()
      ;[1, 2, 3, 4].forEach((f) => {
        const joints = [`${side}_Finger${f}`, `${side}_Finger${f}1`, `${side}_Finger${f}2`].map(
          (name) => this.bones[name],
        )
        const base = joints[0].quaternion.clone()
        fingers[f] = { joints, base, press: 0, held: 0 }
      })
      const thumb = [`${side}_Finger0`, `${side}_Finger01`, `${side}_Finger02`].map((name) => this.bones[name])
      fingers[0] = { joints: thumb, base: thumb.map((bone) => bone.quaternion.clone()), press: 0, held: 0 }
      this.sides[side] = {
        inward,
        rotation,
        fingers,
        arm: [`${side}_UpperArm`, `${side}_Forearm`, `${side}_Hand`].map((name) => this.bones[name]),
        offset: new THREE.Vector3(),
        speed: new THREE.Vector3(),
        goal: new THREE.Vector3(),
        wrist: centre,
        pole: new THREE.Vector3(inward * -0.8, -0.75, 0.35).normalize(),
      }
      // Fingertip positions with the hand in typing pose decide where the
      // wrist must be for the fingers to rest on the home row.
      const m = new THREE.Matrix4()
      let sum = 0
      ;[1, 2, 3, 4].forEach((f) => {
        const { joints } = fingers[f]
        m.identity()
        joints.forEach((joint, i) => {
          const r = new THREE.Quaternion().setFromAxisAngle(Z, CURL[f][i])
          m.multiply(new THREE.Matrix4().compose(joint.position, r, new THREE.Vector3(1, 1, 1)))
        })
        v.set(TIP, 0, 0).applyMatrix4(m).applyQuaternion(rotation)
        fingers[f].tip = v.clone()
        const home = this.at(HOME_ROW[side][f], new THREE.Vector3())
        centre.add(home.sub(v))
        sum++
      })
      centre.divideScalar(sum)
      centre.y += HOVER
    })
    this.q = new THREE.Quaternion()
    this.v = new THREE.Vector3()
  }

  // World position of the middle of a key's top.
  at(label, out) {
    const key = this.keys[label] ?? this.keys.Space ?? Object.values(this.keys)[0]
    return out.set(key.x, 0.0135, key.z).applyMatrix4(this.board)
  }

  strike({ label, hand, finger }) {
    const side = this.sides[hand]
    side.fingers[finger].held = 0.07
    return this.keys[label]?.index ?? -1
  }

  // Head for the coming key while the previous one is still springing back.
  prepare(next) {
    ;['L', 'R'].forEach((name) => {
      const side = this.sides[name]
      if (next && next.hand === name && next.in < 0.16 && next.finger > 0) {
        this.at(next.label, side.goal).sub(side.wrist).sub(side.fingers[next.finger].tip)
        side.goal.y = 0
      } else if (!next || next.in > 0.3) side.goal.multiplyScalar(0.9)
    })
  }

  update(dt, weight, time) {
    ;['L', 'R'].forEach((name) => {
      const side = this.sides[name]
      // Critically damped travel between keys.
      const n = Math.max(1, Math.ceil(dt / 0.006))
      for (let i = 0; i < n; i++) {
        const h = dt / n
        side.speed.addScaledVector(this.v.subVectors(side.goal, side.offset), 900 * h).multiplyScalar(Math.exp(-60 * h))
        side.offset.addScaledVector(side.speed, h)
      }
      Object.values(side.fingers).forEach((finger) => {
        finger.held = Math.max(0, finger.held - dt)
        finger.press += ((finger.held > 0 ? 1 : 0) - finger.press) * Math.min(1, dt * (finger.held > 0 ? 48 : 22))
      })
      if (weight <= 0.001) return
      const [upper, lower, hand] = side.arm
      const press = Math.max(...Object.values(side.fingers).map((f) => f.press))
      this.target ??= new THREE.Vector3()
      this.target.copy(side.wrist).add(side.offset)
      this.target.y += Math.abs(side.speed.x) * 0.012 - press * 0.0025 + Math.sin(time * 1.3 + side.inward) * 0.0008
      reach(upper, lower, hand, this.target, side.pole, weight)
      setWorldRotation(hand, side.rotation, weight)
      ;[1, 2, 3, 4].forEach((f) => {
        const { joints, press: down } = side.fingers[f]
        const drift = Math.sin(time * 0.9 + f * 1.7 + side.inward) * 0.025
        joints.forEach((joint, i) => {
          this.q.setFromAxisAngle(Z, CURL[f][i] + (i === 0 ? down * 0.2 - 0.05 + drift : down * 0.05))
          joint.quaternion.slerp(this.q, weight)
        })
      })
      const thumb = side.fingers[0]
      thumb.joints.forEach((joint, i) => {
        this.q.copy(thumb.base[i])
        joint.quaternion.slerp(this.q, weight * 0.8)
      })
      hand.updateWorldMatrix(false, true)
    })
  }
}
