import * as THREE from 'three'

// Each world's light was path-traced offline, one light group at a time (see
// scripts/studio). Every group keeps its own live brightness and colour here,
// so a lamp, neon or a flash of lightning relights everything, bounced light
// included, for the price of a few texture reads.
//
// Order matches the packing in scripts/studio/export.py:
//   A.rgb base · B.rgb decor · C lamp, monitor, key · D neon, pc, lightning
export const GROUPS = ['base', 'decor', 'lamp', 'monitor', 'key', 'neon', 'pc', 'lightning']

export function createLights(levels) {
  const light = Object.fromEntries(
    GROUPS.map((name) => [name, { color: new THREE.Color(levels[name][0]), level: levels[name][1], range: 1 }]),
  )
  // Shared by every baked material; one write per frame relights the world.
  const uniforms = {
    uGroup: { value: GROUPS.map(() => new THREE.Vector3(1, 1, 1)) },
    uTime: { value: 0 },
  }
  return {
    light,
    uniforms,
    setRanges(ranges) {
      GROUPS.forEach((name) => {
        light[name].range = ranges[name]
      })
    },
    sync(time) {
      GROUPS.forEach((name, i) => {
        const { color, level, range } = light[name]
        uniforms.uGroup.value[i].set(color.r, color.g, color.b).multiplyScalar(level * range)
      })
      uniforms.uTime.value = time
    },
  }
}

export const studioLights = createLights({
  base: ['#ffffff', 1],
  decor: ['#ffffff', 1],
  lamp: ['#ffb877', 1],
  monitor: ['#a9c8ff', 1],
  key: ['#ffe9d2', 1],
  neon: ['#ff4a63', 1],
  pc: ['#a79cff', 1],
  lightning: ['#dfe8ff', 0],
})
