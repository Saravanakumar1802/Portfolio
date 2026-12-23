import * as THREE from 'three'
import { packHdr, unpackHdr } from './hdr'
import { studioLights } from './lighting'

// Material for everything that never moves (or only wiggles): diffuse light
// comes from the bake, reflections from a parallax-corrected cube map of the
// room itself. No real-time lights, so cost stays flat however rich the room.

const MAX_PARTS = 32
const KEY_ROWS = 22 // vec4 per row, 88 keys
const OCCLUDERS = 9

const depthStub = () => {
  const texture = new THREE.DepthTexture(1, 1)
  texture.compareFunction = THREE.LessEqualCompare
  texture.needsUpdate = true
  return texture
}

export const sceneUniforms = {
  ...studioLights.uniforms,
  uPart: { value: Array.from({ length: MAX_PARTS }, () => new THREE.Matrix4()) },
  uKeys: { value: Array.from({ length: KEY_ROWS }, () => new THREE.Vector4()) },
  uEnv: { value: null },
  uEnvPos: { value: new THREE.Vector3(0.1, 1.25, 0.5) },
  uEnvMin: { value: new THREE.Vector3(-3.1, 0, -1.6) },
  uEnvMax: { value: new THREE.Vector3(2.4, 2.9, 6.5) },
  uEnvGain: { value: 1 },
  uLampPos: { value: new THREE.Vector3(0.18, 1.4, -1.31) },
  // Shadow of the character and chair in the key light.
  uShadowMap: { value: depthStub() },
  uShadowMatrix: { value: new THREE.Matrix4() },
  uShadowOn: { value: 0 },
  // Soft contact shadows: spheres under feet, casters and the seat.
  uOccluder: { value: Array.from({ length: OCCLUDERS }, () => new THREE.Vector4(0, -10, 0, 0)) },
  uMirrorPass: { value: 0 },
}

const vertexShader = /* glsl */ `
  attribute vec4 _surf;
  #ifdef LIGHTMAP
    attribute vec2 uv1;
    varying vec2 vLm;
  #else
    attribute vec3 _la, _lb, _lc, _ld;
    centroid varying vec3 vLa, vLb, vLc, vLd;
  #endif
  uniform mat4 uPart[${MAX_PARTS}];
  uniform vec4 uKeys[${KEY_ROWS}];
  varying vec2 vUv;
  varying vec3 vWorld;
  centroid varying vec3 vNormal, vTint;
  centroid varying vec2 vSurf;

  void main() {
    #ifdef TILED
      vUv = (uv - 0.5) * 64.0; // stored as texture repeats, see export.py
    #else
      vUv = uv;
    #endif
    vSurf = _surf.xy;
    vTint = pow(color.rgb, vec3(2.2));
    vec4 world = modelMatrix * vec4(position, 1.0);
    vec3 n = normalize(mat3(modelMatrix) * normal);
    int part = int(_surf.z * 255.0 + 0.5);
    if (part > 0) {
      mat4 m = uPart[part];
      world = m * world;
      n = mat3(m) * n;
    }
    int key = int(_surf.w * 255.0 + 0.5);
    if (key > 0) {
      key -= 1;
      world.y -= uKeys[key / 4][key % 4] * 0.0032;
    }
    #ifdef LIGHTMAP
      vLm = uv1;
    #else
      vLa = _la; vLb = _lb; vLc = _lc; vLd = _ld;
    #endif
    vWorld = world.xyz;
    vNormal = n;
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`

const fragmentShader = /* glsl */ `
  #include <common>
  #ifdef LIGHTMAP
    uniform sampler2D tLa, tLb, tLc, tLd;
    varying vec2 vLm;
  #else
    // Centroid sampling keeps thin edges from reading beyond the triangle.
    centroid varying vec3 vLa, vLb, vLc, vLd;
  #endif
  uniform vec3 uGroup[8];
  uniform samplerCube uEnv;
  uniform vec3 uEnvPos, uEnvMin, uEnvMax, uLampPos;
  uniform float uEnvGain, uMirrorPass, uShadowOn, uNormal, uSpec, uRough;
  uniform highp sampler2DShadow uShadowMap;
  uniform mat4 uShadowMatrix;
  uniform vec4 uOccluder[${OCCLUDERS}];
  #ifdef COLOR_MAP
    uniform sampler2D tColor;
  #endif
  #ifdef LEGENDS
    uniform sampler2D tLegends;
  #endif
  #ifdef DETAIL_MAP
    uniform sampler2D tDetail;
    uniform float uDetailScale;
  #endif
  #ifdef FLOOR
    uniform sampler2D tMirror;
    uniform mat4 uMirrorMatrix;
  #endif
  varying vec2 vUv;
  varying vec3 vWorld;
  centroid varying vec3 vNormal, vTint;
  centroid varying vec2 vSurf;
  ${packHdr}
  ${unpackHdr}

  float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

  // Bump detail without stored tangents (screen-space derivatives).
  vec3 perturb(vec3 n, vec2 xy, vec2 st) {
    vec3 dp1 = dFdx(vWorld), dp2 = dFdy(vWorld);
    vec2 d1 = dFdx(st), d2 = dFdy(st);
    vec3 p2 = cross(dp2, n), p1 = cross(n, dp1);
    vec3 t = p2 * d1.x + p1 * d2.x;
    vec3 b = p2 * d1.y + p1 * d2.y;
    float k = inversesqrt(max(max(dot(t, t), dot(b, b)), 1e-12));
    return normalize(n + (t * xy.x + b * xy.y) * k);
  }

  float shadow() {
    vec4 p = uShadowMatrix * vec4(vWorld, 1.0);
    vec3 c = p.xyz / p.w;
    if (uShadowOn < 0.5 || p.w <= 0.0 || c.z > 1.0 || any(lessThan(c.xy, vec2(0.0))) || any(greaterThan(c.xy, vec2(1.0)))) return 1.0;
    float s = 0.0;
    float a = 6.2832 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    // Penumbra widens with height above the ground plane being shaded.
    for (int i = 0; i < 6; i++) {
      float r = (float(i) + 0.5) / 6.0, t = a + float(i) * 2.399963;
      s += textureLod(uShadowMap, vec3(c.xy + vec2(cos(t), sin(t)) * sqrt(r) * 0.0065, c.z - 0.0012), 0.0);
    }
    return s / 6.0;
  }

  float contact(vec3 n) {
    float o = 1.0;
    for (int i = 0; i < ${OCCLUDERS}; i++) {
      vec4 s = uOccluder[i];
      vec3 d = s.xyz - vWorld;
      float l2 = dot(d, d) + 1e-4;
      if (s.w <= 0.0 || l2 > s.w * s.w * 40.0) continue;
      float k = clamp(dot(n, d) * inversesqrt(l2) * 0.7 + 0.3, 0.0, 1.0);
      o *= 1.0 - k * s.w * s.w / (l2 + s.w * s.w * 0.35);
    }
    return clamp(o, 0.0, 1.0);
  }

  #ifndef LIGHTMAP
    float inside(vec2 p, vec4 box, float soft) {
      vec2 d = min(p - box.xy, box.zw - p);
      return smoothstep(-soft, soft, min(d.x, d.y));
    }

    // The desk top from above: wood with the mat on it, in the light of the
    // lamp and of the monitor's bar. Fitted to the baked light map.
    vec3 deskTop(vec2 p) {
      vec2 l = p - vec2(0.22, -1.33), m = (p - vec2(0.85, -1.1)) / vec2(0.5, 0.35);
      vec3 light = uGroup[2] * 0.9 * pow(1.0 + dot(l, l) * 2.3, -1.5) + uGroup[3] * 0.9 * exp(-dot(m, m)) + uGroup[4] * 0.03;
      return light * mix(vec3(0.29, 0.107, 0.04), vec3(0.008, 0.01, 0.03), inside(p, vec4(0.32, -1.2, 1.24, -0.8), 0.01));
    }
  #endif

  void main() {
    vec3 geo = normalize(gl_FrontFacing ? vNormal : -vNormal);
    vec3 albedo = vTint;
    float rough = clamp(vSurf.x * uRough, 0.05, 1.0), metal = vSurf.y;
    vec3 n = geo;

    #ifdef COLOR_MAP
      albedo *= texture2D(tColor, vUv).rgb;
    #endif

    #ifdef LEGENDS
      float ink = texture2D(tLegends, vUv).r * smoothstep(0.5, 0.9, geo.y);
      albedo = mix(albedo, vec3(0.78, 0.84, 1.0), ink);
    #endif

    #ifdef LIGHTMAP
      vec3 a = texture2D(tLa, vLm).rgb, b = texture2D(tLb, vLm).rgb, c = texture2D(tLc, vLm).rgb, d = texture2D(tLd, vLm).rgb;
    #else
      vec3 a = vLa, b = vLb, c = vLc, d = vLd;
    #endif
    a *= a; b *= b; c *= c; d *= d;

    // The mirrored copy under the floor only needs its broad colours.
    if (uMirrorPass > 0.5) {
      vec3 e = a * uGroup[0] + b * uGroup[1] + c.x * uGroup[2] + c.y * uGroup[3] + c.z * uGroup[4] + d.x * uGroup[5] + d.y * uGroup[6] + d.z * uGroup[7];
      gl_FragColor = vec4(albedo * e, max(vWorld.y, 0.0));
      return;
    }

    #ifdef DETAIL_MAP
      vec2 st = vUv * uDetailScale;
      vec3 t = texture2D(tDetail, st).rgb;
      n = perturb(geo, (t.xy * 2.0 - 1.0) * uNormal * vec2(1.0, -1.0), st);
      #ifdef PACKED_METAL
        metal = step(t.b, 0.5);
        rough = clamp(metal > 0.5 ? t.b / 0.46 : (t.b - 0.54) / 0.46, 0.08, 1.0);
      #else
        rough = clamp(rough * (0.45 + t.b * 1.1), 0.05, 1.0);
      #endif
    #endif

    // Where normals change faster than pixels, widen the highlight to match.
    vec3 nx = dFdx(n), ny = dFdy(n);
    float bend = dot(nx, nx) + dot(ny, ny);
    #ifdef LIGHTMAP
      rough = sqrt(min(1.0, rough * rough + min(bend * 0.6, 0.3)));
    #else
      rough *= rough;
      rough = pow(min(1.0, rough * rough + min(bend * 0.5, 0.18)), 0.25);
    #endif

    vec3 v = normalize(cameraPosition - vWorld);
    float nv = abs(dot(n, v)) + 1e-3;
    float sh = shadow();
    float ao = contact(geo);
    vec3 lamp = c.x * uGroup[2];
    vec3 light = (a * uGroup[0] + b * uGroup[1] + d.y * uGroup[6]) * ao + lamp * mix(1.0, ao, 0.6) + (c.y * uGroup[3] + d.x * uGroup[5]) * mix(1.0, ao, 0.8) + c.z * uGroup[4] * sh * mix(1.0, ao, 0.5) + d.z * uGroup[7] * mix(1.0, sh * ao, 0.5);

    // Baked light has no direction left, so let the surface detail tilt it.
    vec3 lampDir = normalize(uLampPos - vWorld);
    #ifdef DETAIL_MAP
      vec3 sky = normalize(vec3(-0.35, 0.75, 0.45));
      light *= clamp(1.0 + dot(n - geo, sky) * 1.6, 0.35, 1.8);
      lamp *= clamp(1.0 + dot(n - geo, lampDir) * 1.8, 0.2, 2.2);
    #endif

    vec3 f0 = mix(vec3(0.08 * uSpec), albedo, metal);
    vec3 r = reflect(-v, n);
    // Intersect the reflected ray with the room's box for correct parallax.
    vec3 far = max((uEnvMax - vWorld) / r, (uEnvMin - vWorld) / r);
    vec3 hit = vWorld + r * min(min(far.x, far.y), far.z) - uEnvPos;
    vec3 env = textureLod(uEnv, hit, sqrt(rough) * 7.0).rgb * uEnvGain;
    #ifndef LIGHTMAP
      // What stands on the desk mirrors its lit top. The cube map, taken in the
      // middle of the room, does not hold it.
      if (vWorld.y > 0.759 && r.y < 0.2) {
        vec2 p = vWorld.xz + r.xz * max(vWorld.y - 0.76, 0.0) / max(-r.y, 0.004);
        float blur = rough * rough;
        env = mix(env, deskTop(p), smoothstep(-blur, blur + 0.02, -r.y) * inside(p, vec4(0.0, -1.54, 1.7, -0.78), 0.01 + blur * 0.2));
      }
    #endif

    vec4 k = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(k.x * k.x, exp2(-9.28 * nv)) * k.x + k.y;
    vec2 ab = vec2(-1.04, 1.04) * a004 + k.zw;
    vec3 brdf = f0 * ab.x + ab.y;

    // Corners that receive little light should not mirror the bright room.
    float vis = clamp(pow(luma(light) * 5.0 + 0.04, 0.6), 0.0, 1.0) * mix(ao, 1.0, 0.2);
    #ifdef FLOOR
      vec4 m = uMirrorMatrix * vec4(vWorld, 1.0);
      vec2 mu = m.xy / m.w + (n.xz - geo.xz) * 0.05;
      // Reflections sharpen toward contact: the mirror stores height in alpha.
      float h = textureLod(tMirror, mu, 3.0).a;
      float lod = clamp(rough * (1.4 + min(h, 2.2) * 2.6), 0.0, 6.0);
      // Polished wood smears reflections towards the viewer. Averaging packed
      // colours keeps a neon tube one line instead of four.
      vec2 px = vec2(0.0, exp2(lod)) / vec2(textureSize(tMirror, 0));
      vec3 mir = packHdr(textureLod(tMirror, mu - px * 1.35, lod).rgb) + packHdr(textureLod(tMirror, mu - px * 0.45, lod).rgb) + packHdr(textureLod(tMirror, mu + px * 0.45, lod).rgb) + packHdr(textureLod(tMirror, mu + px * 1.35, lod).rgb);
      mir = unpackHdr(mir * 0.25);
      vec3 spec = mir * (brdf * 1.35 + 0.012);
    #else
      vec3 spec = env * brdf * vis;
    #endif

    // Crisp highlight from the desk lamp, shadowed by its own light map.
    vec3 hv = normalize(lampDir + v);
    float nh = max(dot(n, hv), 0.0), al = max(rough * rough, 0.02), peak = 24.0;
    #ifndef LIGHTMAP
      al = min(1.0, al + 0.025 / distance(uLampPos, vWorld)); // as wide as the shade's opening
      peak = 90.0;
    #endif
    float al2 = al * al, dn = nh * nh * (al2 - 1.0) + 1.0;
    spec += lamp * brdf * min(al2 / (dn * dn), peak) * 0.35;

    gl_FragColor = vec4(packHdr(albedo * (1.0 - metal) * light + spec), 1.0);
  }
`

// options: { lightmaps, color, detail, detailScale, normal, spec, rough, packedMetal, tiled, floor, legends }
export function bakedMaterial({ lightmaps, color, detail, floor, legends, ...o } = {}) {
  const defines = {}
  if (lightmaps) defines.LIGHTMAP = ''
  if (color) defines.COLOR_MAP = ''
  if (detail) defines.DETAIL_MAP = ''
  if (o.packedMetal) defines.PACKED_METAL = ''
  if (o.tiled) defines.TILED = ''
  if (floor) defines.FLOOR = ''
  if (legends) defines.LEGENDS = ''
  const uniforms = {
    ...sceneUniforms,
    uNormal: { value: o.normal ?? 0.6 },
    uSpec: { value: o.spec ?? 0.5 },
    uRough: { value: o.rough ?? 1 },
    uDetailScale: { value: o.detailScale ?? 1 },
    ...(color && { tColor: { value: color } }),
    ...(detail && { tDetail: { value: detail } }),
    ...(legends && { tLegends: { value: legends } }),
    ...floor,
  }
  if (lightmaps) ['tLa', 'tLb', 'tLc', 'tLd'].forEach((name, i) => (uniforms[name] = { value: lightmaps[i] }))
  return new THREE.ShaderMaterial({
    vertexShader,
    fragmentShader,
    uniforms,
    defines,
    vertexColors: true,
    side: o.side ?? THREE.FrontSide,
  })
}

// Self-lit pieces: coves, LEDs, neon glass, bulbs. Vertex alpha holds the
// strength, `_surf.x` the light group it belongs to.
export function glowMaterial(levels) {
  return new THREE.ShaderMaterial({
    uniforms: { uPart: sceneUniforms.uPart, uLevel: levels, uMirrorPass: sceneUniforms.uMirrorPass },
    vertexColors: true,
    defines: { USE_COLOR_ALPHA: '' },
    vertexShader: /* glsl */ `
      attribute vec4 _surf;
      uniform mat4 uPart[${MAX_PARTS}];
      uniform float uLevel[8];
      varying vec3 vGlow, vN, vW;
      varying float vTube;
      void main() {
        vec4 world = modelMatrix * vec4(position, 1.0);
        vec3 n = normalize(mat3(modelMatrix) * normal);
        int part = int(_surf.z * 255.0 + 0.5);
        if (part > 0) { world = uPart[part] * world; n = mat3(uPart[part]) * n; }
        int group = int(_surf.x * 255.0 + 0.5);
        float strength = color.a * 32.0;
        vTube = step(11.0, strength);
        vGlow = pow(color.rgb, vec3(2.2)) * strength * uLevel[group];
        vN = n; vW = world.xyz;
        gl_Position = projectionMatrix * viewMatrix * world;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uMirrorPass;
      varying vec3 vGlow, vN, vW;
      varying float vTube;
      ${packHdr}
      void main() {
        // Gas tubes burn white in the middle and saturate toward the glass edge.
        float f = abs(dot(normalize(vN), normalize(cameraPosition - vW)));
        float g = max(vGlow.r, max(vGlow.g, vGlow.b));
        vec3 tube = mix(vGlow * 0.55, mix(vGlow, vec3(g), 0.34), smoothstep(0.5, 0.98, f));
        vec3 c = mix(vGlow, tube, vTube);
        gl_FragColor = uMirrorPass > 0.5 ? vec4(c, max(vW.y, 0.0)) : vec4(packHdr(c), 1.0);
      }
    `,
  })
}

export { MAX_PARTS, OCCLUDERS }
