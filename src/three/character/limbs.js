import * as THREE from 'three'

// World-space helpers for posing bones after the animation has been applied.
const a = new THREE.Vector3()
const b = new THREE.Vector3()
const c = new THREE.Vector3()
const d = new THREE.Vector3()
const hinge = new THREE.Vector3()
const elbow = new THREE.Vector3()
const from = new THREE.Vector3()
const to = new THREE.Vector3()
const q = new THREE.Quaternion()
const p = new THREE.Quaternion()
const w = new THREE.Quaternion()
const X = new THREE.Vector3(1, 0, 0)

// Rotate a bone by a world-space rotation, optionally only part of the way.
export function turnBone(bone, rotation, weight = 1) {
  bone.parent.getWorldQuaternion(p)
  bone.getWorldQuaternion(w)
  q.copy(rotation).multiply(w)
  q.premultiply(p.invert())
  if (weight >= 1) bone.quaternion.copy(q)
  else bone.quaternion.slerp(q, weight)
  bone.updateWorldMatrix(false, true)
}

export function setWorldRotation(bone, rotation, weight = 1) {
  bone.parent.getWorldQuaternion(p)
  q.copy(p.invert()).multiply(rotation)
  if (weight >= 1) bone.quaternion.copy(q)
  else bone.quaternion.slerp(q, weight)
  bone.updateWorldMatrix(false, true)
}

// How far a rotation turns about a bone's length.
export const twistOf = ({ x, w }) => 2 * Math.atan2(x, w)

// Turns `bone` about its own length by part of the twist that the next bone
// needs beyond its natural one (`rest`) to face `rotation` (world). A forearm
// rolls along with the hand; the wrist alone would crease.
export function share(bone, rest, rotation, part) {
  bone.getWorldQuaternion(w)
  q.copy(w.invert()).multiply(rotation)
  const twist = twistOf(q) - rest
  bone.quaternion.multiply(p.setFromAxisAngle(X, Math.atan2(Math.sin(twist), Math.cos(twist)) * part))
  bone.updateWorldMatrix(false, true)
}

const aim = new THREE.Quaternion()

// Two-bone reach: bends root and mid so `end` lands on `target`, elbow (or
// knee) biased toward `pole`, a world direction.
export function reach(root, mid, end, target, pole, weight = 1) {
  a.setFromMatrixPosition(root.matrixWorld)
  b.setFromMatrixPosition(mid.matrixWorld)
  c.setFromMatrixPosition(end.matrixWorld)
  to.copy(target)
  if (weight < 1) to.lerpVectors(c, target, weight)
  const upper = a.distanceTo(b)
  const lower = b.distanceTo(c)
  d.subVectors(to, a)
  const length = THREE.MathUtils.clamp(d.length(), 0.05, (upper + lower) * 0.998)
  d.normalize()
  hinge.subVectors(b, a)
  if (pole) hinge.normalize().addScaledVector(pole, 0.6)
  hinge.addScaledVector(d, -hinge.dot(d)).normalize()
  const cos = THREE.MathUtils.clamp((upper * upper + length * length - lower * lower) / (2 * upper * length), -1, 1)
  elbow
    .copy(a)
    .addScaledVector(d, cos * upper)
    .addScaledVector(hinge, Math.sqrt(1 - cos * cos) * upper)
  aim.setFromUnitVectors(from.subVectors(b, a).normalize(), hinge.subVectors(elbow, a).normalize())
  turnBone(root, aim)
  b.setFromMatrixPosition(mid.matrixWorld)
  c.setFromMatrixPosition(end.matrixWorld)
  d.subVectors(to, a).setLength(length).add(a)
  aim.setFromUnitVectors(from.subVectors(c, b).normalize(), hinge.subVectors(d, b).normalize())
  turnBone(mid, aim)
}
