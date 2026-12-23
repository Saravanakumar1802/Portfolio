// Quantises and meshopt-compresses the raw character GLB for the web.
//   node scripts/avatar/pack-avatar.mjs <raw.glb> <out.glbz>
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'
import { quantize, reorder, resample } from '@gltf-transform/functions'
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

// Every point of the head names the point whose movement it shares: bristles
// the skin they grow from, all others themselves. Only possible once the order
// of the points is final.
function linkRoots(doc) {
  const [head] = doc
    .getRoot()
    .listMeshes()
    .filter((mesh) => mesh.getName() === 'head')
  const primitive = head.listPrimitives()[0]
  const position = primitive.getAttribute('POSITION')
  const root = primitive.getAttribute('_ROOT')
  const key = (p) => p.map((v) => Math.round(v * 1e5)).join()
  const at = new Map()
  for (let i = 0; i < position.getCount(); i++) at.set(key(position.getElement(i, [])), i)
  const links = new Uint16Array(position.getCount())
  for (let i = 0; i < links.length; i++) {
    const own = key(position.getElement(i, []))
    const from = key(root.getElement(i, []))
    links[i] = own === from ? i : (at.get(from) ?? i)
  }
  root.setType('SCALAR').setArray(links)
}

// How many bits each part keeps. Beyond these steps (a tenth of a millimetre or
// less) nobody sees a difference, but every bit is downloaded. Shading has
// normals of its own, so it stays as smooth as before. The steps are powers of
// two: the bits left out are zeros, which is what makes them compress.
const BITS = {
  POSITION: { body: 14, head: 13, hair: 12 },
  COLOR_0: { body: 6, head: 6, hair: 6 },
  TEXCOORD_0: { body: 12, head: 12, hair: 11 },
}

function coarsen(doc) {
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const [semantic, bits] of Object.entries(BITS)) {
      const attribute = mesh.listPrimitives()[0].getAttribute(semantic)
      if (!bits[mesh.getName()] || !attribute) continue
      const values = attribute.getArray()
      const size = values.BYTES_PER_ELEMENT * 8
      const top = values instanceof Int16Array ? 32767 : 2 ** size - 1
      const step = 2 ** (size - bits[mesh.getName()])
      attribute.setArray(values.map((value) => Math.min(top, Math.round(value / step) * step)))
    }
  }
}

await doc.transform(
  resample({ tolerance: 0.0002 }),
  reorder({ encoder: MeshoptEncoder, target: 'size' }),
  linkRoots,
  quantize({
    quantizePosition: 14,
    quantizeNormal: 8,
    quantizeTexcoord: 12,
    quantizeWeight: 8,
    pattern: /^(POSITION|NORMAL|TANGENT|TEXCOORD_\d|WEIGHTS_\d)$/,
    patternTargets: /^(POSITION|NORMAL)$/,
  }),
  coarsen,
)
doc
  .createExtension(EXTMeshoptCompression)
  .setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
// Gzip on top of meshopt; the site unpacks it (see three/world/assets.js).
const packed = gzipSync(await io.writeBinary(doc), { level: 9 })
writeFileSync(output, packed)
console.log(output, (packed.length / 1024).toFixed(0), 'kB')
