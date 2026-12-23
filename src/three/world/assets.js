import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'

// Download helpers shared by both worlds. Images decode off the main thread
// and meshes in workers, so nothing on screen stutters while they arrive.

const { useWorkers: startWorkers } = MeshoptDecoder
let workers = false
const canDecode = typeof createImageBitmap === 'function'
// { '../../assets/studio/room.glbz': url } → (file name) => url. Vite gives each
// file a hashed name, so browsers can keep it for good.
export function urls(files) {
  const byName = Object.fromEntries(Object.entries(files).map(([path, url]) => [path.split('/').pop(), url]))
  return (name) => byName[name]
}

// Phones and tablets get half-size images: a quarter of the memory.
const small = window.matchMedia('(pointer: coarse)').matches

export async function get(url) {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`${url}: ${response.status}`)
  return response
}

export async function image(url, halve = false) {
  const blob = await (await get(url)).blob()
  if (canDecode) {
    try {
      const options = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }
      const bitmap = await createImageBitmap(blob, options)
      if (!halve || !small || bitmap.width < 1024) return bitmap
      const half = await createImageBitmap(bitmap, {
        ...options,
        resizeWidth: bitmap.width / 2,
        resizeHeight: bitmap.height / 2,
        resizeQuality: 'high',
      })
      bitmap.close()
      return half
    } catch {
      // Older engines reject the options object; fall through to <img>.
    }
  }
  const element = new Image()
  element.src = URL.createObjectURL(blob)
  await element.decode()
  URL.revokeObjectURL(element.src)
  return element
}

export function texture(
  source,
  { colorSpace = THREE.NoColorSpace, wrap, anisotropy = 1, single = false, mips = true } = {},
) {
  const map = new THREE.Texture(source)
  map.flipY = false
  map.colorSpace = colorSpace
  if (single) map.format = THREE.RedFormat
  if (wrap) map.wrapS = map.wrapT = wrap
  map.anisotropy = anisotropy
  map.generateMipmaps = mips
  map.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter
  map.needsUpdate = true
  return map
}

// Meshes are stored gzipped: the meshopt format is made for a second, general
// purpose pass, which takes a third off again. Some servers unpack such files
// on the way, so look before unpacking.
async function unpack(data) {
  const [a, b] = new Uint8Array(data, 0, 2)
  if (a !== 0x1f || b !== 0x8b) return data
  if ('DecompressionStream' in window) {
    return new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  }
  const { gunzipSync } = await import('three/examples/jsm/libs/fflate.module.js')
  return gunzipSync(new Uint8Array(data)).buffer
}

export async function model(url) {
  if (!workers) startWorkers?.(2)
  workers = true
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  const data = await unpack(await (await get(url)).arrayBuffer())
  return loader.parseAsync(data, '')
}
