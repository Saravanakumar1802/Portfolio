// Quantises and meshopt-compresses the raw studio meshes for the web.
//   node scripts/studio/pack.mjs <in.raw.glb> <out.glbz>
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'
import { quantize, reorder } from '@gltf-transform/functions'
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'
import { writeFileSync } from 'node:fs'
import { gzipSync } from 'node:zlib'

const [input, output] = process.argv.slice(2)
await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'meshopt.decoder': MeshoptDecoder,
  'meshopt.encoder': MeshoptEncoder,
})
const doc = await io.read(input)

// The baked light keeps 6 of its 8 bits: the rest is path-tracer noise, which
// nobody sees but which hardly compresses.
const LIGHT = /^_L[A-D]$/
const lights = new Set(
  doc
    .getRoot()
    .listMeshes()
    .flatMap((mesh) => mesh.listPrimitives())
    .flatMap((part) => part.listSemantics().flatMap((name) => (LIGHT.test(name) ? [part.getAttribute(name)] : []))),
)
for (const light of lights) {
  const values = light.getArray()
  if (!(values instanceof Uint8Array)) throw new Error('expected 8-bit light')
  light.setArray(values.map((value) => Math.round((Math.round((value / 255) * 63) / 63) * 255)))
}

await doc.transform(
  reorder({ encoder: MeshoptEncoder, target: 'size' }),
  // One shared quantisation grid keeps neighbouring meshes watertight.
  quantize({
    quantizePosition: 14,
    quantizeNormal: 8,
    quantizeTexcoord: 16,
    quantizationVolume: 'scene',
    pattern: /^(POSITION|NORMAL|TEXCOORD_\d)$/,
  }),
)
doc
  .createExtension(EXTMeshoptCompression)
  .setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
// Gzip on top of meshopt; the site unpacks it (see three/world/assets.js).
const packed = gzipSync(await io.writeBinary(doc), { level: 9 })
writeFileSync(output, packed)
console.log(output, (packed.length / 1024).toFixed(0), 'kB')
