import * as THREE from 'three'
import { packHdr } from '../world/hdr'
import { createLights } from '../world/lighting'
import { CPU } from './board'

// Materials for the world inside the computer. Light is path-traced offline,
// as in the studio; here it also switches on behind a wave of current that
// spreads from the processor.

const MAX_PARTS = 24
export const RIPPLES = 3

export const machineLights = createLights({
  base: ['#ffffff', 1],
  decor: ['#ffffff', 1],
  lamp: ['#8fdcff', 1],
  monitor: ['#ff5a6e', 1],
  key: ['#ffe6cf', 1],
  neon: ['#a5d5ff', 1],
  pc: ['#5ee0a8', 1],
  lightning: ['#cfe4ff', 0],
})

export const machineUniforms = {
  ...machineLights.uniforms,
  uPart: { value: Array.from({ length: MAX_PARTS }, () => new THREE.Matrix4()) },
  uEnv: { value: null },
  uEnvPos: { value: new THREE.Vector3(0.4, 1.7, 0.4) },
  uEnvMin: { value: new THREE.Vector3(-8, -0.2, -9) },
  uEnvMax: { value: new THREE.Vector3(9.5, 6.5, 9) },
  uCpu: { value: new THREE.Vector2(...CPU) },
  // Radius of the power-on wave, and of the heartbeat that follows it.
  uWave: { value: 0 },
  uPulse: { value: new THREE.Vector2(0, 0) },
  // Sparks where the board is touched: x, z, age, strength.
  uRipple: { value: Array.from({ length: RIPPLES }, () => new THREE.Vector4(0, 0, 9, 0)) },
  uCursor: { value: new THREE.Vector3(0, 0, 0) },
  uFog: { value: new THREE.Vector4(0.0022, 0.0045, 0.0165, 0.08) },
  uCapture: { value: 0 },
}

const common = /* glsl */ `
  #include <common>
  uniform vec3 uGroup[8];
  uniform samplerCube uEnv;
  uniform vec3 uEnvPos, uEnvMin, uEnvMax;
  uniform vec4 uFog;
  uniform vec2 uCpu;
  uniform float uWave, uCapture, uTime;
  varying vec3 vWorld;
  ${packHdr}

  float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

  // How far the current has already lit this spot.
  float powered() { return smoothstep(uWave, uWave - 1.8, distance(vWorld.xz, uCpu)); }

  vec3 fogged(vec3 c) {
    float d = distance(vWorld, cameraPosition);
    float f = 1.0 - exp(-pow(d * uFog.w, 1.7));
    return mix(c, uFog.rgb, f);
  }

  // Final colour: hazed and packed for the frame, plain for the reflections.
  vec4 emit(vec3 c) { return vec4(uCapture > 0.5 ? c : packHdr(fogged(c)), 1.0); }

  vec3 reflection(vec3 v, vec3 n, vec3 f0, float rough) {
    // Rough metal gathers light from closer to its normal than a mirror does.
    float k0 = 1.0 - rough;
    vec3 r = normalize(mix(n, reflect(-v, n), k0 * (sqrt(k0) + rough)));
    vec3 far = max((uEnvMax - vWorld) / r, (uEnvMin - vWorld) / r);
    vec3 hit = vWorld + r * min(min(far.x, far.y), far.z) - uEnvPos;
    vec3 env = textureLod(uEnv, hit, sqrt(rough) * 6.5).rgb;
    float nv = abs(dot(n, v)) + 1e-3;
    vec4 k = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(k.x * k.x, exp2(-9.28 * nv)) * k.x + k.y;
    vec2 ab = vec2(-1.04, 1.04) * a004 + k.zw;
    return env * (f0 * ab.x + ab.y);
  }
`

const lit = /* glsl */ `
  vec3 gather(vec3 a, vec3 b, vec3 c, vec3 d) {
    a *= a; b *= b; c *= c; d *= d;
    float on = powered();
    // Before the current arrives only a trace of the room's light is left.
    return a * uGroup[0] * mix(0.22, 1.0, on) + (b * uGroup[1] + c.y * uGroup[3] + c.z * uGroup[4] + d.x * uGroup[5] + d.y * uGroup[6]) * on + c.x * uGroup[2] + d.z * uGroup[7];
  }
`

// ---- the board: traces, gold and lettering stay sharp at any distance ------
export function boardMaterial({ copper, gold, silk, lightmaps, size }) {
  return new THREE.ShaderMaterial({
    uniforms: {
      ...machineUniforms,
      tCopper: { value: copper },
      tGold: { value: gold },
      tSilk: { value: silk },
      tLa: { value: lightmaps[0] },
      tLb: { value: lightmaps[1] },
      tLc: { value: lightmaps[2] },
      tLd: { value: lightmaps[3] },
      uTexels: { value: new THREE.Vector2(copper.image.width, copper.image.height) },
      uSize: { value: new THREE.Vector2(...size) },
    },
    vertexShader: /* glsl */ `
      attribute vec2 uv1;
      uniform vec2 uSize;
      varying vec2 vUv, vLm;
      varying vec3 vWorld;
      void main() {
        vLm = uv1;
        vec4 w = modelMatrix * vec4(position, 1.0);
        vWorld = w.xyz;
        vUv = w.xz / uSize + 0.5;
        gl_Position = projectionMatrix * viewMatrix * w;
      }
    `,
    fragmentShader: /* glsl */ `
      ${common}
      ${lit}
      uniform sampler2D tCopper, tGold, tSilk, tLa, tLb, tLc, tLd;
      uniform vec2 uTexels, uPulse;
      uniform vec4 uRipple[${RIPPLES}];
      uniform vec3 uCursor;
      varying vec2 vUv, vLm;

      // Distance to the painted edge, in texels.
      float field(sampler2D t, vec2 uv) { return (texture2D(t, uv).r - 0.5) * 14.0; }
      float cover(float d, float w) { return clamp(d / w + 0.5, 0.0, 1.0); }
      float ring(float d, float r, float w) { float k = (d - r) / w; return exp(-k * k); }

      void main() {
        vec2 px = vUv * uTexels;
        float w = max(length(dFdx(px)), length(dFdy(px)));
        float c = field(tCopper, vUv), g = field(tGold, vUv), s = field(tSilk, vUv);
        float near = clamp(2.2 / w - 0.5, 0.0, 1.0);

        // Copper sits under the lacquer as a soft ridge.
        vec2 texel = 1.0 / uTexels;
        vec2 slope = vec2(field(tCopper, vUv + vec2(texel.x, 0.0)) - c, field(tCopper, vUv + vec2(0.0, texel.y)) - c);
        float edge = exp(-c * c * 0.55) * near;
        float gEdge = exp(-(g - 0.4) * (g - 0.4) * 0.8) * near;
        vec2 weave = vec2(sin(vWorld.x * 330.0), sin(vWorld.z * 330.0)) * 0.018 * clamp(0.5 / w - 0.6, 0.0, 1.0);
        vec3 n = normalize(vec3(-slope.x * edge * 0.42 + weave.x, 1.0, -slope.y * edge * 0.42 + weave.y));

        float copper = cover(c, w), gold = cover(g, w), silk = cover(s, w) * (1.0 - gold);
        vec3 albedo = mix(vec3(0.0042, 0.0085, 0.030), vec3(0.0085, 0.024, 0.100), copper);
        albedo = mix(albedo, vec3(0.86, 0.60, 0.27), gold);
        albedo = mix(albedo, vec3(0.62, 0.67, 0.78), silk);
        float metal = gold, rough = mix(mix(0.30, 0.34, gold), 0.75, silk) + gEdge * 0.1;

        vec3 light = gather(texture2D(tLa, vLm).rgb, texture2D(tLb, vLm).rgb, texture2D(tLc, vLm).rgb, texture2D(tLd, vLm).rgb);
        light *= 1.0 + dot(n.xz, vec2(-0.5, -0.8)) * 1.2;
        vec3 v = normalize(cameraPosition - vWorld);
        float vis = clamp(pow(luma(light) * 6.0 + 0.01, 0.6), 0.0, 1.0);
        vec3 color = albedo * (1.0 - metal) * light + reflection(v, n, mix(vec3(0.045), albedo, metal), rough) * vis;

        // Current in the copper: the power-on wave, a slow heartbeat, sparks
        // from a touch and a faint charge under the pointer.
        float d = distance(vWorld.xz, uCpu);
        float charge = ring(d, uWave, 0.16) * 9.0 * step(0.05, uWave) * exp(-d * 0.05) + smoothstep(uWave, uWave - 2.4, d) * smoothstep(uWave - 2.4, uWave, d) * 2.0;
        charge += (ring(d, uPulse.x, 0.22) + step(d, uPulse.x) * exp((d - uPulse.x) * 1.4) * 0.35) * uPulse.y;
        float grain = 0.55 + 0.45 * sin(vWorld.x * 37.0 + uTime * 7.0) * sin(vWorld.z * 41.0 - uTime * 6.0);
        for (int i = 0; i < ${RIPPLES}; i++) {
          vec4 q = uRipple[i];
          float e = distance(vWorld.xz, q.xy), r = q.z * 2.6;
          charge += (ring(e, r, 0.09) * 5.0 + step(e, r) * exp((e - r) * 3.0) * 1.2 * grain) * q.w * exp(-q.z * 2.4);
        }
        float e = distance(vWorld.xz, uCursor.xy);
        charge += exp(-e * e * 5.5) * uCursor.z * (0.7 + 0.5 * grain);
        color += mix(vec3(0.10, 0.36, 0.95), vec3(0.45, 0.82, 1.0), clamp(charge * 0.12, 0.0, 1.0)) * charge * copper * (1.0 - silk);
        color += vec3(0.75, 0.42, 0.12) * charge * gold * 0.35;

        gl_FragColor = emit(color);
      }
    `,
  })
}

const partVertex = /* glsl */ `
  attribute vec4 _surf;
  attribute vec3 _la, _lb, _lc, _ld;
  uniform mat4 uPart[${MAX_PARTS}];
  centroid varying vec3 vLa, vLb, vLc, vLd;
  centroid varying vec3 vNormal, vTint;
  centroid varying vec2 vSurf;
  varying vec3 vWorld;
  varying vec2 vUv;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vec3 n = normalize(mat3(modelMatrix) * normal);
    int part = int(_surf.z * 255.0 + 0.5);
    if (part > 0) { world = uPart[part] * world; n = mat3(uPart[part]) * n; }
    vLa = _la; vLb = _lb; vLc = _lc; vLd = _ld;
    vSurf = _surf.xy;
    vTint = pow(color.rgb, vec3(2.2));
    vNormal = n;
    vWorld = world.xyz;
    #ifdef USE_UV
      vUv = uv;
    #endif
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`

// ---- everything soldered onto it -------------------------------------------
export function partMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: machineUniforms,
    vertexColors: true,
    vertexShader: partVertex,
    fragmentShader: /* glsl */ `
      ${common}
      ${lit}
      centroid varying vec3 vLa, vLb, vLc, vLd;
      centroid varying vec3 vNormal, vTint;
      centroid varying vec2 vSurf;
      void main() {
        vec3 n = normalize(gl_FrontFacing ? vNormal : -vNormal);
        float rough = clamp(vSurf.x, 0.06, 1.0), metal = vSurf.y;
        vec3 nx = dFdx(n), ny = dFdy(n);
        rough = sqrt(min(1.0, rough * rough + min((dot(nx, nx) + dot(ny, ny)) * 0.6, 0.3)));
        vec3 light = gather(vLa, vLb, vLc, vLd);
        vec3 v = normalize(cameraPosition - vWorld);
        float vis = clamp(pow(luma(light) * 4.0 + 0.012, 0.6), 0.0, 1.0);
        vec3 color = vTint * (1.0 - metal) * light + reflection(v, n, mix(vec3(0.04), vTint, metal), rough) * vis;
        gl_FragColor = emit(color);
      }
    `,
  })
}

// ---- printed and etched labels ---------------------------------------------
export function printMaterial(sheet) {
  return new THREE.ShaderMaterial({
    uniforms: { ...machineUniforms, tSheet: { value: sheet } },
    vertexColors: true,
    defines: { USE_UV: '' },
    vertexShader: partVertex,
    fragmentShader: /* glsl */ `
      ${common}
      ${lit}
      uniform sampler2D tSheet;
      centroid varying vec3 vLa, vLb, vLc, vLd;
      centroid varying vec3 vTint;
      varying vec2 vUv;
      void main() {
        float d = (texture2D(tSheet, vUv).r - 0.5) * 14.0;
        vec2 px = vUv * vec2(textureSize(tSheet, 0));
        float w = max(length(dFdx(px)), length(dFdy(px)));
        float ink = clamp(d / max(w, 0.4) + 0.5, 0.0, 1.0);
        if (ink < 0.01) discard;
        gl_FragColor = vec4(emit(vTint * gather(vLa, vLb, vLc, vLd)).rgb, ink);
      }
    `,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  })
}

// ---- light bars, rings and status lights -----------------------------------
export function glowMaterial(levels, ram) {
  return new THREE.ShaderMaterial({
    uniforms: { ...machineUniforms, uLevel: levels, uRam: ram },
    vertexColors: true,
    defines: { USE_COLOR_ALPHA: '' },
    vertexShader: /* glsl */ `
      attribute vec4 _surf;
      uniform float uLevel[8];
      varying vec3 vGlow, vWorld;
      varying float vGroup;
      void main() {
        vec4 world = modelMatrix * vec4(position, 1.0);
        int group = int(_surf.x * 255.0 + 0.5);
        vGroup = float(group);
        vGlow = pow(color.rgb, vec3(2.2)) * color.a * 32.0 * uLevel[group];
        vWorld = world.xyz;
        gl_Position = projectionMatrix * viewMatrix * world;
      }
    `,
    fragmentShader: /* glsl */ `
      ${common}
      uniform vec4 uRam[4]; // colour and strength of each memory module
      varying vec3 vGlow;
      varying float vGroup;
      void main() {
        vec3 c = vGlow * mix(0.02, 1.0, powered());
        // Memory light bars: a slow swell travels along each module.
        if (vWorld.x > 1.5 && vWorld.x < 4.0 && vWorld.y > 1.0) {
          int i = vWorld.x < 1.98 ? 0 : vWorld.x < 2.7 ? 1 : vWorld.x < 3.5 ? 2 : 3;
          float swell = 0.55 + 0.45 * sin(vWorld.z * 1.7 - uTime * 1.9 + float(i) * 0.9);
          float g = max(c.r, max(c.g, c.b));
          c = mix(c * (0.5 + swell * 0.7), uRam[i].rgb * g * (0.6 + swell * 0.9), uRam[i].a);
        }
        gl_FragColor = emit(c);
      }
    `,
  })
}
