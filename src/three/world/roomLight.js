import * as THREE from 'three'
import { sceneUniforms } from './bakedMaterial'
import irradiance from './irradiance.json'

// Light arriving from all around. Both worlds were photographed once from
// their centre (dev/photograph.js): six cube faces, square-rooted and
// compressed as c / (knee + max(c)). Unpacking the picture takes a millisecond;
// photographing the world again on every visit took more than a second.

export const FACE = 256
// The board has a far brighter lamp, which needs a gentler curve.
export const KNEE = { room: 1, board: 4 }

const material = new THREE.ShaderMaterial({
  uniforms: { tFaces: { value: null }, uOffset: { value: new THREE.Vector2() }, uKnee: { value: 1 } },
  vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: /* glsl */ `
    uniform sampler2D tFaces;
    uniform vec2 uOffset;
    uniform float uKnee;
    void main() {
      vec3 c = texelFetch(tFaces, ivec2(gl_FragCoord.xy + uOffset), 0).rgb;
      c *= c;
      gl_FragColor = vec4(c * uKnee / max(1.0 - max(c.r, max(c.g, c.b)), 0.004), 1.0);
    }
  `,
  depthTest: false,
  depthWrite: false,
})

const triangle = new THREE.BufferGeometry()
triangle.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3))
const quad = new THREE.Mesh(triangle, material)
quad.frustumCulled = false

// Its shader is compiled along with everything else (see prepare.js).
export const unpacker = new THREE.Scene().add(quad)

export const lightCube = () =>
  new THREE.WebGLCubeRenderTarget(FACE, {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearMipmapLinearFilter,
    depthBuffer: false,
  })

// Picture → cube map with mipmaps, for reflections of any roughness.
export function unpackLight(renderer, faces, knee, cube) {
  const camera = new THREE.Camera()
  const target = renderer.getRenderTarget()
  material.uniforms.tFaces.value = faces
  material.uniforms.uKnee.value = knee
  for (let face = 0; face < 6; face++) {
    material.uniforms.uOffset.value.set((face % 3) * FACE, Math.floor(face / 3) * FACE)
    cube.texture.generateMipmaps = face === 5
    renderer.setRenderTarget(cube, face)
    renderer.render(unpacker, camera)
  }
  renderer.setRenderTarget(target)
  material.uniforms.tFaces.value = null
  faces.dispose()
}

const uIrradiance = { value: irradiance.map((c) => new THREE.Vector3(...c)) }

// Lights a three.js material from the room: soft light from the irradiance,
// reflections from the cube map the baked surfaces use too.
export function roomLit(material, gain = 1) {
  const previous = material.onBeforeCompile
  material.onBeforeCompile = (shader, renderer) => {
    previous?.call(material, shader, renderer)
    Object.assign(shader.uniforms, {
      uIrradiance,
      uEnv: sceneUniforms.uEnv,
      uEnvGain: sceneUniforms.uEnvGain,
      uRoomGain: { value: gain },
    })
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        '#include <common>\nuniform vec3 uIrradiance[9];\nuniform samplerCube uEnv;\nuniform float uRoomGain, uEnvGain;',
      )
      .replace(
        '#include <lights_fragment_maps>',
        `vec3 roomNormal = (vec4(geometryNormal, 0.0) * viewMatrix).xyz;
         vec3 roomRay = reflect(-geometryViewDir, geometryNormal);
         // Rough surfaces gather light from around their normal.
         roomRay = (vec4(mix(roomRay, geometryNormal, pow4(material.roughness)), 0.0) * viewMatrix).xyz;
         iblIrradiance += max(shGetIrradianceAt(roomNormal, uIrradiance), 0.0) * uRoomGain * uEnvGain;
         radiance += textureLod(uEnv, roomRay, sqrt(material.roughness) * 7.0).rgb * uRoomGain * uEnvGain;`,
      )
  }
  return material
}
