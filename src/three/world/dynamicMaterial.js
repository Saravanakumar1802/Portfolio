import * as THREE from 'three'
import { sceneUniforms } from './bakedMaterial'
import { packHdr } from './hdr'
import { roomLit } from './roomLight'

// For things that move through the light (chair, character): standard PBR lit
// by real lights plus the light arriving from the baked room. Meshes
// from scripts/studio carry roughness, metalness and occlusion per vertex.
export function patchForMirror(material) {
  const previous = material.onBeforeCompile
  material.onBeforeCompile = (shader, renderer) => {
    previous?.call(material, shader, renderer)
    shader.uniforms.uMirrorPass = sceneUniforms.uMirrorPass
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vHeight;')
      .replace(
        '#include <project_vertex>',
        '#include <project_vertex>\nvHeight = (modelMatrix * vec4(transformed, 1.0)).y;',
      )
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying float vHeight;\nuniform float uMirrorPass;\n${packHdr}`)
      .replace(
        '#include <dithering_fragment>',
        '#include <dithering_fragment>\nif (uMirrorPass > 0.5) gl_FragColor.a = max(vHeight, 0.0);\nelse gl_FragColor.rgb = packHdr(gl_FragColor.rgb);',
      )
  }
  return material
}

export function surfaceMaterial(options) {
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 1, ...options })
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 _surf;\nvarying vec3 vSurf;')
      .replace(
        '#include <color_vertex>',
        '#include <color_vertex>\nvSurf = _surf.xyz;\nvColor.rgb = pow(vColor.rgb, vec3(2.2));',
      )
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vSurf;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(roughness * vSurf.x, 0.06, 1.0);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = metalness * vSurf.y;')
      .replace(
        '#include <aomap_fragment>',
        `float occlusion = mix(0.12, 1.0, vSurf.z);
         reflectedLight.indirectDiffuse *= occlusion;
         reflectedLight.indirectSpecular *= occlusion;
         reflectedLight.directSpecular *= mix(0.4, 1.0, occlusion);`,
      )
  }
  return patchForMirror(roomLit(material))
}
