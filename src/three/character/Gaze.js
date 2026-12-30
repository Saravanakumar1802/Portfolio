import * as THREE from 'three'
import { turnBone } from './limbs'

// Looking at things the way people do: the eyes jump first, the head follows
// and settles, and the eyes drift back to centre as it arrives.

const UP = new THREE.Vector3(0, 1, 0)
const clamp = THREE.MathUtils.clamp
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a))
const LIMIT = { yaw: 1.25, up: 0.5, down: 0.45, eyeYaw: 0.5, eyePitch: 0.3 }

export class Gaze {
  constructor(bones) {
    this.bones = bones
    this.head = { yaw: 0, pitch: 0, vy: 0, vp: 0 }
    this.eyes = { yaw: 0, pitch: 0 }
    this.weight = 0
    this.saccade = { yaw: 0, pitch: 0, wait: 1 }
    this.jump = 0 // size of the last quick eye movement, to time blinks
    this.s = {
      eye: new THREE.Vector3(),
      other: new THREE.Vector3(),
      to: new THREE.Vector3(),
      fwd: new THREE.Vector3(),
      side: new THREE.Vector3(),
      q: new THREE.Quaternion(),
      r: new THREE.Quaternion(),
    }
  }

  // target: world point; weight: how much he attends to it; nod: head movement
  // that goes with his words.
  update(dt, target, weight, quickness = 1, nod = 0) {
    const { Head, Neck, Spine2, LEye, REye } = this.bones
    const { eye, other, to, fwd, side, q, r } = this.s
    this.weight = THREE.MathUtils.damp(this.weight, weight, 3.2, dt)
    LEye.getWorldPosition(eye)
    eye.lerp(REye.getWorldPosition(other), 0.5)
    // Where the animation already points his face, and his chest.
    Head.getWorldQuaternion(q)
    fwd.set(0, 1, 0).applyQuaternion(q)
    const animYaw = Math.atan2(fwd.x, fwd.z)
    const animPitch = Math.asin(clamp(fwd.y, -1, 1)) + 0.12 // his face sits lower than the bone axis
    Spine2.getWorldQuaternion(q)
    fwd.set(0, 1, 0).applyQuaternion(q)
    const bodyYaw = Math.atan2(fwd.x, fwd.z)

    to.subVectors(target, eye).normalize()
    const lookYaw = clamp(wrap(Math.atan2(to.x, to.z) - bodyYaw), -LIMIT.yaw, LIMIT.yaw) + bodyYaw
    const wantYaw = wrap(lookYaw - animYaw)
    const wantPitch = clamp(Math.asin(clamp(to.y, -1, 1)), -LIMIT.down, LIMIT.up) - animPitch

    const h = this.head
    const k = 46 * quickness
    const c = 11.5 * Math.sqrt(quickness)
    const steps = Math.max(1, Math.ceil(dt / 0.01))
    for (let i = 0; i < steps; i++) {
      const s = dt / steps
      h.vy += ((wantYaw * this.weight * 0.86 - h.yaw) * k - h.vy * c) * s
      h.vp += ((wantPitch * this.weight * 0.8 - h.pitch) * k - h.vp * c) * s
      h.yaw += h.vy * s
      h.pitch += h.vp * s
    }
    side.set(Math.cos(animYaw + h.yaw), 0, -Math.sin(animYaw + h.yaw))
    ;[
      [Neck, 0.38],
      [Head, 0.62],
    ].forEach(([bone, share]) => {
      q.setFromAxisAngle(UP, h.yaw * share)
      r.setFromAxisAngle(side, (nod - h.pitch) * share)
      turnBone(bone, r.multiply(q))
    })

    // Tiny jumps keep the eyes alive while he holds a gaze.
    this.saccade.wait -= dt
    if (this.saccade.wait <= 0) {
      this.saccade.wait = 0.5 + Math.random() * 1.9
      this.saccade.yaw = (Math.random() - 0.5) * 0.075
      this.saccade.pitch = (Math.random() - 0.5) * 0.04
    }
    const eyeYaw = clamp((wantYaw * this.weight - h.yaw) * 1.05 + this.saccade.yaw, -LIMIT.eyeYaw, LIMIT.eyeYaw)
    const eyePitch = clamp(
      (wantPitch * this.weight - h.pitch) * 1.05 + this.saccade.pitch,
      -LIMIT.eyePitch,
      LIMIT.eyePitch,
    )
    this.jump = Math.hypot(eyeYaw - this.eyes.yaw, eyePitch - this.eyes.pitch)
    this.eyes.yaw = THREE.MathUtils.damp(this.eyes.yaw, eyeYaw, 30, dt)
    this.eyes.pitch = THREE.MathUtils.damp(this.eyes.pitch, eyePitch, 30, dt)
    q.setFromAxisAngle(UP, this.eyes.yaw)
    r.setFromAxisAngle(side, -this.eyes.pitch).multiply(q)
    turnBone(LEye, r)
    turnBone(REye, r)
  }
}
