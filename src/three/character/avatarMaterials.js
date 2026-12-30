import * as THREE from 'three'
import { patchForMirror } from '../world/dynamicMaterial'
import { packOutput } from '../world/hdr'
import { roomLit } from '../world/roomLight'

// Shading for the character. All three materials keep three.js's own lights,
// shadows and room reflections and only replace how a surface responds:
// skin lets light bleed past the shadow edge (red furthest, as in real
// tissue), cloth has a soft fuzz at grazing angles, hair is lit along the
// strand instead of across it.

// Head and torso as soft ellipsoids (centre, radius). Only the key light has a
// shadow map; these two stop every other light from shining through him. `uFace`
// is where his face points: light from behind does not get into his mouth.
export const bodyShadow = {
  uFace: { value: new THREE.Vector3(0, 0, 1) },
  uHead: { value: new THREE.Vector4(0, 1.66, 0, 0.088) },
  uTorso: { value: new THREE.Vector4(0, 1.2, 0, 0.135) },
}

const shadowed = (material) => {
  const previous = material.onBeforeCompile
  material.onBeforeCompile = (shader, renderer) => {
    previous.call(material, shader, renderer)
    Object.assign(shader.uniforms, bodyShadow)
  }
  return material
}

const direct = (body) => /* glsl */ `
  #include <lights_physical_pars_fragment>
  uniform vec4 uHead, uTorso;
  uniform vec3 uFace;
  float blocked(vec3 p, vec3 l, vec4 s, float tall) {
    vec3 k = vec3(1.0, 1.0 / tall, 1.0), to = (s.xyz - p) * k, dir = normalize(l * k);
    float along = dot(to, dir);
    return smoothstep(s.w * 1.15, s.w * 0.55, length(to - dir * along)) * smoothstep(0.0, s.w, along);
  }
  void RE_Direct_Avatar(const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight) {
    vec3 p = (vec4(geometryPosition, 1.0) - vec4(viewMatrix[3].xyz, 0.0)).xyz * mat3(viewMatrix);
    vec3 l = directLight.direction * mat3(viewMatrix);
    float open = (1.0 - blocked(p, l, uHead, 1.28)) * (1.0 - blocked(p, l, uTorso, 2.1));
    open *= mix(1.0, smoothstep(0.1, 0.7, dot(l, uFace)), gMouth);
    ${body}
  }
  #undef RE_Direct
  #define RE_Direct RE_Direct_Avatar
`

// Light also travels inside real skin and fills what hair and brow shade, which
// the wrap below cannot reach. Without this the face is dimmer than the shirt.
// Too much of it and he glows.
const SKIN_LIFT = '1.42'
// Pale cloth is a little darker than in its picture, or the shirt would be the
// brightest thing in a room at night.
const PALE_CLOTH = '0.7'

// Vertex colour carries baked occlusion, not tint. It is always clamped:
// multisampled edges can push interpolated values slightly below zero.
const globals = /* glsl */ `
  #include <common>
  float gSkin = 0.0, gOcc = 1.0, gMouth = 0.0;
`

const BRISTLE = 'vec2(0.13, 0.2)' // see like_head in scripts/avatar/assemble.py

// `packed` holds normal x, y and roughness; roughness below one half marks skin.
// Where skin meets beard the value runs through zero on its way: `matt` is the
// least roughness of what is not skin, so that seam never shines.
// The head's picture keeps teeth, gums and tongue in one corner (`mouth`). A wide
// open mouth has gaps at its corners: there one sees the inside of the cheek, which
// is dark, and not through him to the wall. Bristles, which all share one point of
// the picture, still have a front only.
export function humanMaterial({ map, packed, weave, weaveScale = 22, normal = 1, matt = 0.06, mouth = false }) {
  const material = new THREE.MeshStandardMaterial({
    map,
    normalMap: packed,
    normalScale: new THREE.Vector2(normal, -normal),
    vertexColors: true,
    roughness: 1,
    metalness: 0,
    ...(mouth && { side: THREE.DoubleSide, shadowSide: THREE.BackSide }),
  })
  material.onBeforeCompile = (shader) => {
    shader.uniforms.tWeave = { value: weave ?? null }
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', globals + (weave ? 'uniform sampler2D tWeave;' : ''))
      .replace(
        '#include <color_fragment>',
        `gOcc = saturate(vColor.r);
         ${mouth ? 'gMouth = step(0.6, vMapUv.y) * step(vMapUv.x, 0.36) * step(0.61 + vMapUv.x * 0.42, vMapUv.y);' : ''}`,
      )
      .replace(
        '#include <roughnessmap_fragment>',
        `vec4 surface = texture2D(normalMap, vNormalMapUv);
         gSkin = step(surface.b, 0.5);
         diffuseColor.rgb *= mix(mix(1.0, ${PALE_CLOTH}, smoothstep(0.08, 0.35, diffuseColor.g)), ${SKIN_LIFT}, gSkin);
         float roughnessFactor = clamp(gSkin > 0.5 ? surface.b / 0.46 : max((surface.b - 0.54) / 0.46, ${matt.toFixed(2)}), 0.06, 1.0);`,
      )
      .replace(
        '#include <normal_fragment_maps>',
        `vec2 bump = (surface.xy * 2.0 - 1.0) * normalScale;
         ${weave ? `bump += (texture2D(tWeave, vNormalMapUv * ${weaveScale.toFixed(1)}).xy * 2.0 - 1.0) * vec2(0.55, -0.55) * (1.0 - gSkin);` : ''}
         normal = normalize(tbn * vec3(bump, 1.0));`,
      )
      .replace(
        '#include <lights_physical_pars_fragment>',
        direct(/* glsl */ `
          float nl = dot(geometryNormal, directLight.direction);
          vec3 wrap = vec3(0.40, 0.15, 0.08) * gSkin;
          vec3 soft = clamp((nl + wrap) / ((1.0 + wrap) * (1.0 + wrap)), 0.0, 1.0);
          float graze = pow(1.0 - saturate(dot(geometryNormal, geometryViewDir)), 3.0) * (1.0 - gSkin);
          vec3 light = directLight.color * mix(0.35, 1.0, gOcc) * open;
          reflectedLight.directSpecular += saturate(nl) * light * BRDF_GGX(directLight.direction, geometryViewDir, geometryNormal, material);
          reflectedLight.directDiffuse += (soft + graze * 0.12 * saturate(nl)) * light * BRDF_Lambert(material.diffuseContribution);
        `),
      )
      .replace(
        '#include <aomap_fragment>',
        `reflectedLight.indirectDiffuse *= pow(vec3(gOcc), mix(vec3(1.0), vec3(0.62, 0.95, 1.05), gSkin));
         reflectedLight.indirectSpecular *= gOcc * gOcc;`,
      )
      .replace(
        '#include <opaque_fragment>',
        `${mouth ? `if (!gl_FrontFacing) { if (distance(vMapUv, ${BRISTLE}) < 0.002) discard; outgoingLight = vec3(0.006, 0.0015, 0.0015); }` : ''}
         #include <opaque_fragment>`,
      )
  }
  material.customProgramCacheKey = () => `human-${Boolean(weave)}-${matt}-${mouth}`
  return patchForMirror(roomLit(shadowed(material)))
}

export function eyeMaterial(map) {
  const material = new THREE.MeshStandardMaterial({ map, vertexColors: true, roughness: 0.05, metalness: 0 })
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', globals)
      .replace('#include <color_fragment>', 'gOcc = saturate(vColor.r); diffuseColor.rgb *= mix(0.25, 0.95, gOcc);')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= gOcc;')
  }
  return packOutput(roomLit(material, 1.6))
}

// Strand coverage across a lock: four variants side by side, drawn once. Red is
// the brightness of a strand, green how far down the lock it reaches.
function strandTexture() {
  const W = 256
  const H = 256
  const data = new Uint8Array(W * H * 4)
  let seed = 7
  const random = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646
  for (let cell = 0; cell < 4; cell++) {
    const strands = Array.from({ length: 17 }, () => ({
      x: 5 + random() * 54,
      sway: 1.2 + random() * 3.2,
      phase: random() * 6.28,
      wave: 1 + Math.floor(random() * 2),
      size: 1.5 + random() * 2.1,
      tone: 0.55 + random() * 0.45,
      reach: random(),
    }))
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < 64; x++) {
        let alpha = 0
        let tone = 0.6
        let reach = 1
        strands.forEach((s) => {
          const d = Math.abs(x - s.x - Math.sin((y / H) * 6.283 * s.wave + s.phase) * s.sway) / s.size
          const a = Math.max(0, 1 - d * d)
          if (a > alpha) {
            alpha = a
            tone = s.tone * (0.55 + 0.45 * a)
            reach = s.reach
          }
        })
        const i = (y * W + cell * 64 + x) * 4
        data[i] = tone * 255
        data[i + 1] = reach * 255
        data[i + 3] = Math.min(255, alpha * 420)
      }
    }
  }
  const texture = new THREE.DataTexture(data, W, H)
  texture.wrapT = THREE.RepeatWrapping
  texture.repeat.y = 2.5 // LENGTHS in scripts/avatar/hair.py
  texture.magFilter = THREE.LinearFilter
  texture.minFilter = THREE.LinearMipmapLinearFilter
  texture.generateMipmaps = true
  texture.anisotropy = 4
  texture.needsUpdate = true
  return texture
}

export function hairMaterial() {
  const material = new THREE.MeshStandardMaterial({
    map: strandTexture(),
    color: '#2a221f',
    vertexColors: true,
    roughness: 0.62,
    metalness: 0,
    side: THREE.DoubleSide,
    alphaTest: 0.32,
    alphaToCoverage: true,
  })
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 tangent;\nvarying vec3 vStrand;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvStrand = normalize(normalMatrix * tangent.xyz);')
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', globals + 'varying vec3 vStrand;\nfloat gTone = 1.0;')
      .replace(
        '#include <map_fragment>',
        `vec4 strand = texture2D(map, vMapUv);
         gTone = strand.r;
         float along = vColor.g;
         diffuseColor.a = strand.a * smoothstep(0.0, 0.08, 1.06 - 0.5 * (1.0 - strand.g) - along) * smoothstep(0.0, 0.12, along + strand.g * 0.05);`,
      )
      .replace(
        '#include <color_fragment>',
        // Vertex colour: occlusion, place along the lock, brightness (1 = five times).
        'gOcc = saturate(vColor.r); diffuseColor.rgb *= (0.45 + 0.55 * gTone) * vColor.b * 5.0;',
      )
      // The lock's own normal, not the flipped back face: light it as a volume.
      .replace(
        '#include <normal_fragment_begin>',
        'vec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;',
      )
      .replace(
        '#include <lights_physical_pars_fragment>',
        direct(/* glsl */ `
          vec3 t1 = normalize(vStrand + geometryNormal * (gTone - 0.62) * 0.55);
          vec3 t2 = normalize(vStrand - geometryNormal * 0.16);
          vec3 h = normalize(directLight.direction + geometryViewDir);
          float a = dot(t1, h), b = dot(t2, h), c = dot(vStrand, directLight.direction);
          float facing = saturate(dot(geometryNormal, directLight.direction) * 0.65 + 0.35);
          vec3 light = directLight.color * facing * gOcc * mix(0.25, 1.0, open);
          reflectedLight.directSpecular += light * (pow(max(1.0 - a * a, 0.0), 70.0) * 0.034 + pow(max(1.0 - b * b, 0.0), 10.0) * vec3(0.034, 0.025, 0.019) * gTone);
          reflectedLight.directDiffuse += light * sqrt(max(1.0 - c * c, 0.0)) * BRDF_Lambert(material.diffuseContribution);
        `),
      )
      .replace(
        '#include <aomap_fragment>',
        'reflectedLight.indirectDiffuse *= gOcc; reflectedLight.indirectSpecular *= gOcc * 0.35 * gTone;',
      )
  }
  return packOutput(roomLit(shadowed(material)))
}
