import * as THREE from 'three'
import { unpackHdr } from './hdr'
import { setOf } from './prepare'

// A small purpose-built post chain, cheaper than a generic composer:
// HDR scene (MSAA) → half-res bloom pyramid → one composite pass that does
// focus blur, bloom, exposure, film curve, vignette, grain and dither.

const LEVELS = 6

const quadVertex = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`

const downFragment = /* glsl */ `
  uniform sampler2D tMap;
  uniform vec2 uTexel;
  uniform float uFirst;
  uniform vec2 uKnee;
  varying vec2 vUv;
  ${unpackHdr}
  // Clamped so one broken pixel can never spread through the glow.
  vec3 tap(vec2 o) {
    vec3 c = max(texture2D(tMap, vUv + o * uTexel).rgb, 0.0);
    return uFirst > 0.5 ? unpackHdr(c) : c;
  }
  // Karis average on the first level stops tiny highlights from flickering.
  vec4 tame(vec3 c, float w) { float k = w / (1.0 + max(c.r, max(c.g, c.b)) * uFirst); return vec4(c * k, k); }
  void main() {
    vec3 a = tap(vec2(-1.0, -1.0)), b = tap(vec2(1.0, -1.0)), c = tap(vec2(-1.0, 1.0)), d = tap(vec2(1.0, 1.0));
    vec3 e = tap(vec2(-2.0, 0.0)), f = tap(vec2(2.0, 0.0)), g = tap(vec2(0.0, -2.0)), h = tap(vec2(0.0, 2.0)), i = tap(vec2(0.0));
    vec4 s = tame(a, 0.18) + tame(b, 0.18) + tame(c, 0.18) + tame(d, 0.18) + tame(i, 0.12) + tame(e, 0.04) + tame(f, 0.04) + tame(g, 0.04) + tame(h, 0.04);
    vec3 color = s.rgb / s.a;
    // Only what shines by itself may glow. A lit shirt or wall stays crisp.
    if (uKnee.y > 0.0) color *= smoothstep(uKnee.x, uKnee.y, max(color.r, max(color.g, color.b)));
    gl_FragColor = vec4(color, 1.0);
  }
`

const upFragment = /* glsl */ `
  uniform sampler2D tMap;
  uniform vec2 uTexel;
  uniform float uWeight;
  varying vec2 vUv;
  void main() {
    vec4 d = uTexel.xyxy * vec4(1.0, 1.0, -1.0, 0.0);
    vec3 s = texture2D(tMap, vUv - d.xy).rgb + texture2D(tMap, vUv + d.xy).rgb + texture2D(tMap, vUv - d.zy).rgb + texture2D(tMap, vUv + d.zy).rgb;
    s += 2.0 * (texture2D(tMap, vUv + d.xw).rgb + texture2D(tMap, vUv - d.xw).rgb + texture2D(tMap, vUv + d.wy).rgb + texture2D(tMap, vUv - d.wy).rgb);
    s += 4.0 * texture2D(tMap, vUv).rgb;
    gl_FragColor = vec4(s / 16.0 * uWeight, 1.0);
  }
`

const compositeFragment = /* glsl */ `
  #include <common>
  #include <tonemapping_pars_fragment>
  uniform sampler2D tScene, tHalf, tBloom;
  #ifdef FOCUS
    uniform highp sampler2D tDepth;
  #endif
  uniform vec2 uResolution;
  uniform vec4 uFocus; // distance, range, max blur (px), strength
  uniform vec2 uClip;
  uniform float uBloom, uVignette, uGrain, uTime, uSplit, uWarp, uSaturation, uLight;
  uniform vec4 uFlash;
  uniform vec2 uShade, uRush; // uRush: speed of a flight between sections, distance flown
  varying vec2 vUv;

  ${unpackHdr}

  float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
  }

  #ifdef FOCUS
    float viewZ(vec2 uv) {
      float z = textureLod(tDepth, uv, 0.0).r;
      return uClip.x * uClip.y / (uClip.y - z * (uClip.y - uClip.x));
    }
    float blurAt(float z) {
      float d = (z - uFocus.x) / z;
      return clamp((abs(d) - uFocus.y) * 2.2, 0.0, 1.0);
    }
  #endif

  vec3 readScene(vec2 uv) {
    vec3 c = textureLod(tScene, uv, 0.0).rgb;
    if (uSplit > 0.0) {
      vec2 d = (uv - 0.5) * dot(uv - 0.5, uv - 0.5) * uSplit;
      c.r = textureLod(tScene, uv - d, 0.0).r;
      c.b = textureLod(tScene, uv + d, 0.0).b;
    }
    return unpackHdr(c);
  }

  // Everything is drawn out towards the vanishing point.
  vec3 rushPast(vec2 uv, vec3 color) {
    vec2 to = uv - 0.5;
    float a = uRush.x * 0.24 * smoothstep(0.0, 0.32, length(to)), jitter = hash(gl_FragCoord.xy + 0.5);
    for (int i = 0; i < 9; i++) {
      vec2 o = uv - to * a * (float(i) + jitter) / 9.0;
      color += unpackHdr(textureLod(tScene, o, 0.0).rgb);
    }
    return color / 10.0;
  }

  // Signals racing past: thin lines that start far away and end beside us.
  vec3 streaks() {
    vec2 p = (vUv - 0.5) * vec2(uResolution.x / uResolution.y, 1.0);
    float r = length(p), turn = atan(p.y, p.x) / 6.28318 + 0.5;
    vec3 sum = vec3(0.0);
    for (int i = 0; i < 3; i++) {
      float lanes = 70.0 + float(i) * 53.0, at = turn * lanes, id = floor(at);
      float h = hash(vec2(id, float(i) * 7.0 + 3.0)), k = hash(vec2(id + 0.5, float(i)));
      float z = fract(k * 9.0 + uRush.y * (0.8 + h * 1.4));
      float head = z * z * 1.25 + 0.03, tail = head - (0.04 + 0.42 * z) * uRush.x;
      float line = smoothstep(0.5, 0.0, abs(fract(at) - 0.5) * (2.2 - z)) * smoothstep(tail, head, r) * step(r, head);
      vec3 tint = h > 0.62 ? vec3(1.0, 0.07, 0.13) : h > 0.3 ? vec3(0.16, 0.5, 1.0) : vec3(0.9, 0.95, 1.0);
      sum += tint * line * step(0.58, k) * (0.3 + z);
    }
    return sum * uRush.x * 1.9;
  }

  void main() {
    vec2 uv = vUv;
    if (uWarp > 0.0) {
      vec2 p = uv - 0.5;
      uv = 0.5 + p * (1.0 - uWarp * (0.5 - dot(p, p)));
    }
    vec3 color = readScene(uv);
    if (uRush.x > 0.004) color = rushPast(uv, color);

    #ifdef FOCUS
      if (uFocus.w > 0.0) {
        float z = viewZ(uv), c = blurAt(z);
        if (c > 0.01) {
          float r = c * uFocus.z, a = hash(gl_FragCoord.xy) * 6.2832, total = 1.0;
          vec3 sum = textureLod(tHalf, uv, 0.0).rgb;
          for (int i = 0; i < 9; i++) {
            float t = a + float(i) * 2.399963, q = sqrt((float(i) + 0.6) / 9.0) * r;
            vec2 o = uv + vec2(cos(t), sin(t)) * q / uResolution;
            // In-focus pixels in front must not smear into the background.
            float zo = viewZ(o), w = zo < z - 0.12 ? blurAt(zo) : 1.0;
            sum += textureLod(tHalf, o, 0.0).rgb * w;
            total += w;
          }
          color = mix(color, sum / total, smoothstep(0.0, 0.35, c) * uFocus.w);
        }
      }
    #endif

    color += texture2D(tBloom, uv).rgb * uBloom;
    if (uRush.x > 0.004) color += streaks();
    vec2 q = vUv - 0.5;
    q.x *= mix(1.0, uResolution.x / uResolution.y, 0.45);
    color *= mix(1.0, smoothstep(0.95, 0.18, length(q)), uVignette);
    // Darker where the page puts its text: the left on wide screens, below on tall ones.
    color *= uLight * (1.0 - uShade.x * smoothstep(0.80, 0.18, vUv.x)) * (1.0 - uShade.y * smoothstep(0.62, 0.38, vUv.y));
    color = mix(color, uFlash.rgb, uFlash.a);
    color = AgXToneMapping(color);
    // A little punch back after the soft film shoulder.
    color = clamp(color, 0.0, 1.0);
    float l = dot(color, vec3(0.2126, 0.7152, 0.0722));
    color = mix(vec3(l), color, uSaturation);
    color = mix(color, color * color * (3.0 - 2.0 * color), 0.42);
    color = clamp(color, 0.0, 1.0);
    color = mix(color * 12.92, 1.055 * pow(color, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, color));
    float n = hash(gl_FragCoord.xy + fract(uTime) * 617.0) - 0.5;
    color += n * (uGrain * (1.0 - l * 0.7) + 1.0 / 255.0);
    gl_FragColor = vec4(color, 1.0);
  }
`

const pass = (fragmentShader, uniforms, extra) =>
  new THREE.ShaderMaterial({
    vertexShader: quadVertex,
    fragmentShader,
    uniforms,
    depthTest: false,
    depthWrite: false,
    ...extra,
  })

export class RenderPipeline {
  constructor(renderer, { samples = 4, focus = true } = {}) {
    this.renderer = renderer
    // 32-bit float-packed colour: half the bandwidth of RGBA16F, which is what
    // limits integrated GPUs under MSAA.
    const packed = renderer.extensions.has('EXT_color_buffer_float')
    this.format = packed
      ? { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat }
      : { type: THREE.HalfFloatType, format: THREE.RGBAFormat }
    this.scene = new THREE.WebGLRenderTarget(1, 1, {
      ...this.format,
      samples,
      depthBuffer: true,
      generateMipmaps: false,
    })
    if (focus) {
      this.scene.depthTexture = new THREE.DepthTexture(1, 1, THREE.UnsignedIntType)
    } else this.scene.resolveDepthBuffer = false
    const plain = { ...this.format, depthBuffer: false }
    this.down = Array.from({ length: LEVELS }, () => new THREE.WebGLRenderTarget(1, 1, plain))

    this.downPass = pass(downFragment, {
      tMap: { value: null },
      uTexel: { value: new THREE.Vector2() },
      uFirst: { value: 0 },
      uKnee: { value: new THREE.Vector2() },
    })
    // Brightness at which the glow sets in and where it is complete (0: all of
    // the picture glows).
    this.knee = new THREE.Vector2()
    this.upPass = pass(
      upFragment,
      { tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uWeight: { value: 1 } },
      { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor },
    )
    this.composite = pass(
      compositeFragment,
      {
        tScene: { value: this.scene.texture },
        tHalf: { value: this.down[0].texture },
        tBloom: { value: this.down[0].texture },
        tDepth: { value: this.scene.depthTexture },
        uResolution: { value: new THREE.Vector2(1, 1) },
        uFocus: { value: new THREE.Vector4(4, 0.2, 7, 0) },
        uClip: { value: new THREE.Vector2(0.04, 40) },
        uBloom: { value: 0.09 },
        uVignette: { value: 0.55 },
        uGrain: { value: 0.022 },
        uTime: { value: 0 },
        uSplit: { value: 0 },
        uWarp: { value: 0 },
        uSaturation: { value: 1.04 },
        // Brightness of the picture, and light that washes over it (strength in w).
        uLight: { value: 1 },
        uShade: { value: new THREE.Vector2() },
        uRush: { value: new THREE.Vector2() },
        uFlash: { value: new THREE.Vector4(1.5, 2.3, 4, 0) },
        toneMappingExposure: { value: 1.35 },
      },
      { defines: focus ? { FOCUS: '' } : {} },
    )

    const triangle = new THREE.BufferGeometry()
    triangle.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3))
    triangle.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2))
    this.quad = new THREE.Mesh(triangle, this.composite)
    this.quad.frustumCulled = false
    this.quadScene = new THREE.Scene()
    this.quadScene.add(this.quad)
    this.quadCamera = new THREE.Camera()
    this.size = new THREE.Vector2()
    this.buffer = new THREE.Vector2()
    // Share of the canvas resolution that is really rendered (see quality.js).
    this.scale = 1
  }

  get look() {
    return this.composite.uniforms
  }

  // What there is to compile (see prepare.js).
  get passes() {
    const { geometry } = this.quad
    return [
      { scene: setOf([this.downPass, this.upPass], geometry) },
      { scene: setOf([this.composite], geometry), screen: true },
    ]
  }

  resize() {
    const size = this.renderer.getDrawingBufferSize(this.buffer).multiplyScalar(this.scale).round()
    if (size.equals(this.size)) return
    this.size.copy(size)
    this.scene.setSize(size.x, size.y)
    let w = size.x
    let h = size.y
    this.down.forEach((target) => {
      w = Math.max(2, Math.round(w / 2))
      h = Math.max(2, Math.round(h / 2))
      target.setSize(w, h)
    })
    this.look.uResolution.value.copy(size)
  }

  draw(material, target) {
    this.quad.material = material
    this.renderer.setRenderTarget(target)
    this.renderer.render(this.quadScene, this.quadCamera)
  }

  render(scene, camera, time) {
    const { renderer, look } = this
    this.resize()
    // Depth is only needed while the focus blur is in use.
    if (this.scene.depthTexture) this.scene.resolveDepthBuffer = look.uFocus.value.w > 0
    renderer.setRenderTarget(this.scene)
    renderer.autoClear = true
    renderer.render(scene, camera)

    renderer.autoClear = false
    let source = this.scene
    this.down.forEach((target, i) => {
      this.downPass.uniforms.tMap.value = source.texture
      this.downPass.uniforms.uTexel.value.set(1 / source.width, 1 / source.height)
      this.downPass.uniforms.uFirst.value = i === 0 ? 1 : 0
      // The focus blur reads the first level, so that one keeps everything.
      if (i === 1) this.downPass.uniforms.uKnee.value.copy(this.knee)
      else this.downPass.uniforms.uKnee.value.set(0, 0)
      this.draw(this.downPass, target)
      source = target
    })
    // Walk back up, adding each wider blur onto the level above it. The first
    // level stays untouched: the focus blur reads it.
    for (let i = LEVELS - 1; i > 1; i--) {
      this.upPass.uniforms.tMap.value = this.down[i].texture
      this.upPass.uniforms.uTexel.value.set(1 / this.down[i].width, 1 / this.down[i].height)
      this.upPass.uniforms.uWeight.value = 1
      this.draw(this.upPass, this.down[i - 1])
    }
    look.tBloom.value = this.down[1].texture
    look.uClip.value.set(camera.near, camera.far)
    look.uTime.value = time
    this.draw(this.composite, null)
    renderer.autoClear = true
  }

  dispose() {
    this.scene.dispose()
    this.scene.depthTexture?.dispose()
    this.down.forEach((target) => target.dispose())
    ;[this.downPass, this.upPass, this.composite].forEach((material) => material.dispose())
    this.quad.geometry.dispose()
  }
}
