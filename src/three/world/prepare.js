import * as THREE from 'three'

// Getting a world ready to draw without holding up the page: shaders compile
// in parallel (KHR_parallel_shader_compile) and textures travel to the GPU a
// few at a time. Anything missed here would freeze the first frame instead.

const PIXELS = 4.2e6 // uploaded per frame: about one 2048 × 2048 texture

export const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve))

// Every job is a scene, with the camera and the scene whose lights it is seen
// by. Drawing into a buffer needs other shaders than drawing to the screen.
export async function compile(gl, jobs) {
  const buffer = new THREE.WebGLRenderTarget(1, 1)
  const ready = jobs.map(({ scene, camera = new THREE.Camera(), lights, screen }) => {
    gl.setRenderTarget(screen ? null : buffer)
    return gl.compileAsync(scene, camera, lights)
  })
  gl.setRenderTarget(null)
  await Promise.all(ready)
  buffer.dispose()
}

// One stand-in per kind of mesh the shadow map will draw.
export function shadowCasters(scene) {
  const casters = new THREE.Scene()
  const kinds = new Set()
  scene.traverse((source) => {
    if (!source.isMesh || !source.castShadow) return
    const { geometry, skeleton, isSkinnedMesh, morphTargetInfluences } = source
    const kind = `${Boolean(isSkinnedMesh)} ${morphTargetInfluences?.length}`
    if (kinds.has(kind)) return
    kinds.add(kind)
    // Shadow maps draw the far side of front-facing materials.
    const depth = new THREE.MeshDepthMaterial({ side: THREE.BackSide })
    const mesh = isSkinnedMesh ? new THREE.SkinnedMesh(geometry, depth) : new THREE.Mesh(geometry, depth)
    if (isSkinnedMesh) mesh.skeleton = skeleton
    mesh.morphTargetInfluences = morphTargetInfluences
    casters.add(mesh)
  })
  return casters
}

// Loose meshes, compiled as if they were in a scene of their own.
export const setOf = (materials, geometry) =>
  new THREE.Scene().add(...materials.map((material) => new THREE.Mesh(geometry, material)))

function texturesOf(scene) {
  const textures = new Set()
  scene.traverse(({ material }) => {
    ;[material].flat().forEach((one) => {
      if (!one) return
      Object.values(one).forEach((value) => value?.isTexture && textures.add(value))
      Object.values(one.uniforms ?? {}).forEach(({ value }) => value?.isTexture && textures.add(value))
    })
  })
  return [...textures].filter((texture) => !texture.isRenderTargetTexture && texture.image?.width > 1)
}

export async function upload(gl, scene) {
  let pixels = 0
  for (const texture of texturesOf(scene)) {
    const size = texture.image.width * texture.image.height
    if (pixels && pixels + size > PIXELS) {
      await nextFrame()
      pixels = 0
    }
    gl.initTexture(texture)
    pixels += size
  }
  await nextFrame()
}
