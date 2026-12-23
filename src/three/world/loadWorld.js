import * as THREE from 'three'
import { get, image, model, texture, urls } from './assets'

// Loads the baked studio. Everything downloads in parallel and images decode
// off the main thread, so the loader's animation never stutters.

const file = urls(import.meta.glob('../../assets/studio/*', { query: '?url', import: 'default', eager: true }))
const REPEAT = THREE.RepeatWrapping
const DATA = THREE.NoColorSpace
const SRGB = THREE.SRGBColorSpace

// name: [colour space, wrapping, anisotropy, halve on phones]
const TEXTURES = {
  'light-a': [DATA, undefined, 1, true],
  'light-b': [DATA, undefined, 1, true],
  'light-c': [DATA, undefined, 1, true],
  'light-d': [DATA, undefined, 1, true],
  floor: [SRGB, REPEAT, 8, true],
  'floor-n': [DATA, REPEAT, 4],
  walnut: [SRGB, REPEAT, 4, true],
  'walnut-n': [DATA, REPEAT, 2],
  'plaster-n': [DATA, REPEAT, 2],
  'fleece-n': [DATA, REPEAT, 2],
  'linen-n': [DATA, REPEAT, 2],
  'leather-n': [DATA, REPEAT, 2],
  'suede-n': [DATA, REPEAT, 2],
  'teddy-n': [DATA, REPEAT, 4],
  rug: [SRGB, undefined, 8],
  poster: [SRGB, undefined, 2],
  poster2: [SRGB, undefined, 2],
  phone: [SRGB, undefined, 2],
  legends: [DATA, undefined, 8],
  atlas: [SRGB, undefined, 4, true],
  'atlas-n': [DATA, undefined, 2, true],
  city: [SRGB, THREE.MirroredRepeatWrapping, 1, true],
  'av-body': [SRGB, undefined, 4, true],
  'av-body-n': [DATA, undefined, 4, true],
  'av-head': [SRGB, undefined, 4],
  'av-head-n': [DATA, undefined, 4],
  'room-light': [DATA, undefined, 1],
  'sign-light': [DATA, undefined, 1],
}

let promise

// onProgress receives 0..1 as pieces arrive.
export function loadWorld(onProgress) {
  promise ??= (async () => {
    const names = Object.keys(TEXTURES)
    const total = names.length + 12
    let done = 0
    const step = (weight) => (value) => {
      done += weight
      onProgress?.(done / total)
      return value
    }
    const [manifest, room, chair, avatar, sign, ...images] = await Promise.all([
      get(file('studio.json'))
        .then((r) => r.json())
        .then(step(1)),
      model(file('room.glbz')).then(step(5)),
      model(file('chair.glbz')).then(step(2)),
      model(file('avatar.glbz')).then(step(3)),
      model(file('sign.glbz')).then(step(1)),
      ...names.map((name) => image(file(`${name}.webp`), TEXTURES[name][3]).then(step(1))),
    ])
    const textures = Object.fromEntries(
      names.map((name, i) => {
        const [colorSpace, wrap, anisotropy] = TEXTURES[name]
        return [name, texture(images[i], { colorSpace, wrap, anisotropy, mips: name !== 'room-light' })]
      }),
    )
    return { manifest, room: room.scene, chair: chair.scene, avatar, sign: sign.scene, textures }
  })()
  promise.catch(() => {
    promise = undefined // allow a retry after a network failure
  })
  return promise
}
