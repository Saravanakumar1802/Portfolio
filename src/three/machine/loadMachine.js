import { get, image, model, texture, urls } from '../world/assets'

// The motherboard world: meshes, baked light, the board's distance fields and
// the routes its electricity follows (all built by scripts/machine).

const file = urls(import.meta.glob('../../assets/machine/*', { query: '?url', import: 'default', eager: true }))
const FILES = {
  copper: { single: true, anisotropy: 8 },
  gold: { single: true, anisotropy: 4 },
  silk: { single: true, anisotropy: 8 },
  print: { single: true, anisotropy: 8 },
  'light-a': {},
  'light-b': {},
  'light-c': {},
  'light-d': {},
  'board-light': { mips: false },
}

let promise

export function loadMachine() {
  promise ??= (async () => {
    const names = Object.keys(FILES)
    const [manifest, routes, gltf, ...images] = await Promise.all([
      get(file('machine.json')).then((r) => r.json()),
      get(file('routes.json')).then((r) => r.json()),
      model(file('machine.glbz')),
      ...names.map((name) => image(file(`${name}.webp`), name !== 'board-light')),
    ])
    const textures = Object.fromEntries(names.map((name, i) => [name, texture(images[i], FILES[name])]))
    return { manifest, routes, scene: gltf.scene, textures }
  })()
  promise.catch(() => {
    promise = undefined
  })
  return promise
}
