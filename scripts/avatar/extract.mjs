// Reads Microsoft Rocketbox FBX files with three.js and dumps plain arrays
// that the Python steps can work on.
//
//   node scripts/avatar/extract.mjs mesh <avatar.fbx> <out dir>/<name>
//   node scripts/avatar/extract.mjs clips <out dir> <clip.fbx>...
//
// Each dump is <name>.json (layout) + <name>.bin (little-endian data).
import { readFileSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import * as THREE from 'three'
import { FBXLoader } from 'three/examples/jsm/loaders/FBXLoader.js'

globalThis.self ??= globalThis

// Textures are handled by textures.py; the loader only needs a placeholder.
const manager = new THREE.LoadingManager()
manager.addHandler(/\.(tga|png|jpe?g|dds|bmp)$/i, {
  setPath() {
    return this
  },
  load: () => new THREE.Texture(),
})
const loader = new FBXLoader(manager)
const parse = (file) => loader.parse(readFileSync(file).buffer, '')

// Facial shapes the site animates: [source suffix, short name].
const SHAPES = {
  AK_01_BrowDownLeft: 'browDownL',
  AK_02_BrowDownRight: 'browDownR',
  AK_03_BrowInnerUp: 'browInnerUp',
  AK_04_BrowOuterUpLeft: 'browUpL',
  AK_05_BrowOuterUpRight: 'browUpR',
  AK_07_CheekSquintLeft: 'cheekL',
  AK_08_CheekSquintRight: 'cheekR',
  AK_09_EyeBlinkLeft: 'blinkL',
  AK_10_EyeBlinkRight: 'blinkR',
  AK_25_JawOpen: 'jawOpen',
  AK_44_MouthSmileLeft: 'smileL',
  AK_45_MouthSmileRight: 'smileR',
  AA_VI_01_PP: 'PP',
  AA_VI_02_FF: 'FF',
  AA_VI_03_TH: 'TH',
  AA_VI_04_DD: 'DD',
  AA_VI_05_KK: 'KK',
  AA_VI_06_CH: 'CH',
  AA_VI_07_SS: 'SS',
  AA_VI_08_nn: 'NN',
  AA_VI_09_RR: 'RR',
  AA_VI_10_aa: 'aa',
  AA_VI_11_E: 'E',
  AA_VI_12_I: 'I',
  AA_VI_13_O: 'O',
  AA_VI_14_U: 'U',
  AU_18_LipPuckerer: 'pucker',
  HB_12_TongueUp: 'tongueUp',
  AK_52_TongueOut: 'tongueOut',
}

class Dump {
  constructor() {
    this.meta = { arrays: {} }
    this.chunks = []
    this.offset = 0
  }
  add(name, typed, width = 1) {
    this.meta.arrays[name] = {
      type: typed.constructor.name.replace('Array', '').toLowerCase(),
      width,
      count: typed.length / width,
      offset: this.offset,
    }
    const bytes = Buffer.from(typed.buffer, typed.byteOffset, typed.byteLength)
    this.chunks.push(bytes)
    this.offset += bytes.length
  }
  save(path) {
    writeFileSync(`${path}.bin`, Buffer.concat(this.chunks))
    writeFileSync(`${path}.json`, JSON.stringify(this.meta))
    console.log(path, `${(this.offset / 1024).toFixed(0)} kB`)
  }
}

function skeletonOf(root) {
  const bones = []
  root.traverse((node) => node.isBone && bones.push(node))
  return bones
}

function mesh([file, out]) {
  const root = parse(file)
  root.updateMatrixWorld(true)
  const bones = skeletonOf(root)
  const dump = new Dump()
  dump.meta.bones = bones.map((bone) => ({
    name: bone.name,
    parent: bones.indexOf(bone.parent),
    local: bone.matrix.toArray(),
    world: bone.matrixWorld.toArray(),
  }))
  let skinned = null
  root.traverse((node) => node.isSkinnedMesh && (skinned ??= node))
  const { geometry } = skinned
  const g = geometry.index ? geometry.toNonIndexed() : geometry
  dump.meta.materials = [skinned.material].flat().map((m) => m.name)
  dump.meta.groups = g.groups.length ? g.groups : [{ start: 0, count: g.attributes.position.count, materialIndex: 0 }]
  dump.meta.bind = skinned.bindMatrix.toArray()
  dump.meta.matrixWorld = skinned.matrixWorld.toArray()
  // Bone order inside the skin differs from the hierarchy order.
  dump.meta.joints = skinned.skeleton.bones.map((bone) => bones.indexOf(bone))
  dump.meta.inverses = skinned.skeleton.boneInverses.map((m) => m.toArray())
  dump.add('position', Float32Array.from(g.attributes.position.array), 3)
  dump.add('normal', Float32Array.from(g.attributes.normal.array), 3)
  dump.add('uv', Float32Array.from(g.attributes.uv.array), 2)
  dump.add('skinIndex', Float32Array.from(g.attributes.skinIndex.array), 4)
  dump.add('skinWeight', Float32Array.from(g.attributes.skinWeight.array), 4)
  const names = Object.keys(skinned.morphTargetDictionary ?? {})
  dump.meta.available = names
  dump.meta.shapes = []
  Object.entries(SHAPES).forEach(([suffix, short]) => {
    const full = names.find((name) => name.endsWith(suffix))
    if (!full) return console.warn('missing shape', suffix)
    dump.meta.shapes.push(short)
    dump.add(
      `shape:${short}`,
      Float32Array.from(g.morphAttributes.position[skinned.morphTargetDictionary[full]].array),
      3,
    )
  })
  dump.save(out)
  console.log(
    'materials',
    dump.meta.materials,
    'triangles',
    g.attributes.position.count / 3,
    'bones',
    bones.length,
    'joints',
    dump.meta.joints.length,
  )
}

function clips([out, ...files]) {
  files.forEach((file) => {
    const root = parse(file)
    const clip = root.animations[0]
    const bones = skeletonOf(root)
    const mixer = new THREE.AnimationMixer(root)
    mixer.clipAction(clip).play()
    const fps = 30
    const frames = Math.round(clip.duration * fps) + 1
    const quaternion = new Float32Array(frames * bones.length * 4)
    const position = new Float32Array(frames * bones.length * 3)
    for (let f = 0; f < frames; f++) {
      mixer.setTime(Math.min(f / fps, clip.duration - 1e-4))
      bones.forEach((bone, b) => {
        bone.quaternion.toArray(quaternion, (f * bones.length + b) * 4)
        bone.position.toArray(position, (f * bones.length + b) * 3)
      })
    }
    const dump = new Dump()
    dump.meta.fps = fps
    dump.meta.frames = frames
    dump.meta.bones = bones.map((bone) => ({ name: bone.name, parent: bones.indexOf(bone.parent) }))
    dump.meta.root = root.matrix.toArray()
    dump.add('quaternion', quaternion, 4)
    dump.add('position', position, 3)
    const name = basename(file)
      .replace(/^m_/, '')
      .replace(/(\.max)?\.fbx$/, '')
    dump.save(join(out, name))
  })
}

const [command, ...args] = process.argv.slice(2)
;({ mesh, clips })[command](args)
