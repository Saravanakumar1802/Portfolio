import * as THREE from 'three'
import { bakedMaterial, glowMaterial, sceneUniforms } from './bakedMaterial'
import { studioLights } from './lighting'

// Turns the loaded meshes into a ready scene graph. Buckets are named
// "<surface>|<light source>" by scripts/studio/bake.py.

// Drawn into the floor's reflection as well as the main view.
export const MIRROR_LAYER = 1

const RECIPES = {
  floor: { tiled: true, color: 'floor', detail: 'floor-n', normal: 0.4, spec: 0.55, rough: 0.8 },
  plaster: { tiled: true, detail: 'plaster-n', normal: 0.9, spec: 0.35, mirror: true },
  walnut: { tiled: true, color: 'walnut', detail: 'walnut-n', normal: 0.55, spec: 0.55, rough: 0.9, mirror: true },
  solid: { mirror: true },
  linen: { tiled: true, detail: 'linen-n', normal: 0.9, spec: 0.2, side: THREE.DoubleSide, mirror: true },
  fleece: { tiled: true, detail: 'fleece-n', normal: 0.9, spec: 0.2 },
  leather: { tiled: true, detail: 'leather-n', normal: 0.8 },
  suede: { tiled: true, detail: 'suede-n', normal: 0.6, spec: 0.3 },
  rug: { color: 'rug', detail: 'teddy-n', detailScale: 5, normal: 1.2, spec: 0.15 },
  poster: { color: 'poster', spec: 0.4 },
  poster2: { color: 'poster2', spec: 0.4 },
  atlas: { color: 'atlas', detail: 'atlas-n', normal: 1, packedMetal: true, side: THREE.DoubleSide, mirror: true },
  keys: { mirror: false, legends: true },
}

export function buildRoom({ manifest, room, textures }, floorUniforms) {
  studioLights.setRanges(manifest.range)
  const group = new THREE.Group()
  group.name = 'room'
  const lightmaps = ['a', 'b', 'c', 'd'].map((k) => textures[`light-${k}`])
  lightmaps.forEach((map) => {
    map.channel = 1
  })
  const glowLevels = { value: new Array(8).fill(1) }
  const named = {}

  room.updateMatrixWorld(true)
  room.traverse((source) => {
    if (!source.isMesh) return
    const [bucket, lit] = source.name.split('|')
    const mesh = new THREE.Mesh(source.geometry)
    mesh.name = bucket
    mesh.matrixAutoUpdate = false
    mesh.matrix.copy(source.matrixWorld)
    mesh.frustumCulled = false
    const recipe = RECIPES[bucket]
    if (bucket === 'glow') {
      mesh.material = glowMaterial(glowLevels)
      mesh.material.side = THREE.DoubleSide
      mesh.layers.enable(MIRROR_LAYER)
    } else if (recipe) {
      mesh.material = bakedMaterial({
        ...recipe,
        lightmaps: lit === 'tex' && lightmaps,
        color: textures[recipe.color],
        detail: textures[recipe.detail],
        legends: recipe.legends && textures.legends,
        floor: bucket === 'floor' && floorUniforms,
      })
      if (recipe.mirror) mesh.layers.enable(MIRROR_LAYER)
    } else {
      named[bucket] = mesh // glass and screens get bespoke materials
    }
    named[`${bucket}|${lit}`] = mesh
    if (mesh.material && recipe !== undefined) group.add(mesh)
    if (bucket === 'glow') group.add(mesh)
  })

  // Moving parts: name → index into the shared matrix array, plus its pivot.
  const parts = {}
  manifest.parts.forEach((name, index) => {
    if (!name) return
    const pivot = new THREE.Matrix4()
    if (manifest.pivots[name]) pivot.fromArray(manifest.pivots[name])
    parts[name] = {
      index,
      pivot,
      inverse: pivot.clone().invert(),
      matrix: sceneUniforms.uPart.value[index],
      box:
        manifest.boxes[name] &&
        new THREE.Box3(new THREE.Vector3(...manifest.boxes[name][0]), new THREE.Vector3(...manifest.boxes[name][1])),
    }
  })
  return { group, named, parts, glowLevels, glows: manifest.glows }
}

const local = new THREE.Matrix4()

// Poses a part around its pivot: world = pivot · local · pivot⁻¹.
export function posePart(part, position, quaternion, scale) {
  if (!part) return
  local.compose(position, quaternion, scale)
  part.matrix.copy(part.pivot).multiply(local).multiply(part.inverse)
}
