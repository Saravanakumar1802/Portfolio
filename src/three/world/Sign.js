import * as THREE from 'three'
import { frame } from '../../lib/store'
import { sceneUniforms } from './bakedMaterial'
import { packHdr } from './hdr'
import { Spring } from './spring'

const { damp, lerp, smoothstep, clamp } = THREE.MathUtils

// The name on the left as a real sign: metal channel letters with lit acrylic
// faces, hanging from two wires (built by scripts/studio/sign.py). It is let
// down when the studio opens, its letters strike one after the other, and the
// camera flies past it on the way to the desk. It hangs exactly where the page
// has its headline, which stays there, unseen, for everything that reads text.

const DISTANCE = 1.1 // metres in front of the camera
const BASELINE = 0.8 // of the headline's first line, in em from its top
const MOST = 16 // letters the shader has room for
const GONE = 0.1 // place on the trip where the camera has passed the sign
const TINTS = [new THREE.Color(1, 0.985, 0.96), new THREE.Color(1, 0.006, 0.028)]

const common = /* glsl */ `
  uniform vec4 uBox; // where the light map lies, in em
  uniform float uFirst; // number of the second word's first letter
`

const letterVertex = /* glsl */ `
  attribute vec4 _part;
  uniform mat4 uUnpack; // from the packed coordinates to em
  uniform vec3 uPose[${MOST}]; // swing, twist, light
  uniform float uCentre[${MOST}];
  uniform vec2 uHinge;
  uniform float uLine, uWires;
  ${common}
  varying vec3 vWorld, vNormalW;
  varying vec2 vUv;
  varying float vDepth;
  flat varying vec3 vKind; // light, word, part
  void main() {
    int i = int(_part.x + 0.5);
    vec3 at = (uUnpack * vec4(position, 1.0)).xyz, p = at, n = normal;
    float word = p.y < -uLine + 0.8 ? 1.0 : 0.0, light = 0.0;
    if (at.y > 2.0) p.y = mix(0.0, p.y, uWires);
    if (i < ${MOST}) {
      word = float(i) < uFirst ? 0.0 : 1.0;
      vec3 pose = uPose[i], hinge = vec3(uCentre[i], uHinge.x - word * uLine, uHinge.y);
      light = pose.z;
      vec2 a = vec2(cos(pose.x), sin(pose.x)), b = vec2(cos(pose.y), sin(pose.y));
      p -= hinge;
      p.xz = vec2(p.x * b.x + p.z * b.y, p.z * b.x - p.x * b.y);
      n.xz = vec2(n.x * b.x + n.z * b.y, n.z * b.x - n.x * b.y);
      p.yz = vec2(p.y * a.x - p.z * a.y, p.y * a.y + p.z * a.x);
      n.yz = vec2(n.y * a.x - n.z * a.y, n.y * a.y + n.z * a.x);
      p += hinge;
    }
    vKind = vec3(light, word, _part.y);
    vUv = vec2(at.x - uBox.x, uBox.w - at.y) / vec2(uBox.y - uBox.x, uBox.w - uBox.z);
    vDepth = at.z;
    vec4 world = modelMatrix * vec4(p, 1.0);
    vWorld = world.xyz;
    vNormalW = normalize(mat3(modelMatrix) * n);
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`

const letterFragment = /* glsl */ `
  uniform sampler2D tLight;
  uniform samplerCube uEnv;
  uniform float uEnvGain;
  uniform vec3 uTint[2];
  uniform vec3 uLamp; // a soft light that follows the pointer
  uniform vec2 uGlow; // how brightly each word shines
  uniform float uFade;
  varying vec3 vWorld, vNormalW;
  varying vec2 vUv;
  varying float vDepth;
  flat varying vec3 vKind;
  ${packHdr}
  void main() {
    vec3 v = normalize(vWorld - cameraPosition), n = normalize(vNormalW), r = reflect(v, n);
    vec3 light = texture2D(tLight, vUv).rgb, tint = uTint[int(vKind.y + 0.5)];
    float edge = pow(1.0 - abs(dot(v, n)), 5.0);
    float lamp = max(dot(r, normalize(uLamp - vWorld)), 0.0);
    vec3 color;
    if (vKind.z > 1.5) {
      // Acrylic: milky when dark, glowing when lit, a little less towards the wall.
      vec3 dark = textureLod(uEnv, n, 5.0).rgb * uEnvGain * mix(vec3(0.95), tint * 0.85, vKind.y);
      vec3 lit = tint * (0.62 + 0.62 * smoothstep(0.45, 1.0, light.r));
      color = mix(dark, lit * mix(2.0, 1.15, vKind.y), vKind.x);
      color += textureLod(uEnv, r, 2.0).rgb * uEnvGain * (0.035 + 0.6 * edge) + pow(lamp, 60.0) * 0.16;
    } else {
      float trim = vKind.z;
      vec3 metal = mix(vec3(0.10, 0.125, 0.2), vec3(0.66, 0.7, 0.82), trim);
      color = textureLod(uEnv, r, mix(4.0, 2.4, trim)).rgb * uEnvGain * (metal + edge * 0.5);
      color += metal * pow(lamp, mix(9.0, 26.0, trim)) * 1.1;
      // Light of the face on its own trim, and of the neighbours on the cans.
      float near = smoothstep(-0.075, 0.075, vDepth);
      color += tint * vKind.x * trim * 0.2;
      color += uTint[0] * uGlow.x * light.b * metal * (1.0 - trim) * near * 0.5 * (1.0 - vKind.y);
      color += tint * uGlow[int(vKind.y + 0.5)] * light.b * (1.0 - trim) * near * 0.09;
    }
    gl_FragColor = vec4(packHdr(color), uFade);
  }
`

// The air around lit letters glows too.
const airFragment = /* glsl */ `
  uniform sampler2D tLight;
  uniform vec3 uTint[2];
  uniform vec2 uGlow;
  uniform float uLine;
  varying vec2 vUv, vAt;
  ${packHdr}
  void main() {
    vec3 light = texture2D(tLight, vUv).rgb;
    float second = smoothstep(0.02, -0.34, vAt.y);
    vec3 color = mix(uTint[0] * vec3(0.55, 0.72, 1.0) * uGlow.x, uTint[1] * uGlow.y * 1.5, second);
    gl_FragColor = vec4(packHdr(color * (light.b * light.b * 0.2 + light.g * 0.12)), 1.0);
  }
`

// Dims the room behind the text column, the way .hero-scrim does on the page,
// but behind the sign.
const veilFragment = /* glsl */ `
  uniform vec4 uStops; // where it gets lighter, in pixels
  uniform vec4 uDim;
  uniform vec2 uSize;
  uniform float uStrength;
  varying vec2 vUv;
  void main() {
    float at = uStops.w > 0.0 ? vUv.x * uSize.x : vUv.y * uSize.y;
    float a = at < uStops.x ? mix(uDim.x, uDim.y, at / uStops.x) : at < uStops.y ? mix(uDim.y, uDim.z, (at - uStops.x) / (uStops.y - uStops.x)) : mix(uDim.z, 0.0, min(1.0, (at - uStops.y) / (uStops.z - uStops.y)));
    // Light adds up differently from colours on a page.
    a = 1.0 - pow(1.0 - a, 1.7);
    gl_FragColor = vec4(0.0032, 0.0052, 0.0145, a * uStrength);
  }
`

// A lamp driver needs a few tries before the light stays on.
const TRIES = [
  [0, 0.9],
  [0.05, 0.06],
  [0.12, 0.6],
  [0.18, 0.12],
  [0.28, 1],
]
function strike(t) {
  if (t <= 0) return 0
  let level = 0
  for (const [at, value] of TRIES) if (t >= at) level = value
  // Then it settles from a little too bright.
  return t < 0.28 ? level : 1 + 0.35 * Math.exp(-(t - 0.28) * 5)
}

export class Sign {
  constructor({ scene, light }) {
    const source = scene.getObjectByProperty('isMesh', true)
    scene.updateMatrixWorld(true)
    const { extras } = { extras: { ...scene.children[0]?.userData, ...source.userData } }
    this.plan = extras
    const { box, letters, first, hinge, back, line, centres } = extras
    const shared = {
      tLight: { value: light },
      uTint: { value: TINTS },
      uGlow: { value: new THREE.Vector2() },
      uBox: { value: new THREE.Vector4(...box) },
      uFirst: { value: first[1] ?? letters },
      uLine: { value: line },
    }
    this.pose = Array.from({ length: MOST }, () => new THREE.Vector3())
    this.uniforms = {
      ...shared,
      uUnpack: { value: source.matrixWorld.clone() },
      uEnv: sceneUniforms.uEnv,
      uEnvGain: sceneUniforms.uEnvGain,
      uPose: { value: this.pose },
      uCentre: { value: Array.from({ length: MOST }, (_, i) => centres[i] ?? 0) },
      uHinge: { value: new THREE.Vector2(hinge, back) },
      uLamp: { value: new THREE.Vector3() },
      uWires: { value: 1 },
      uFade: { value: 1 },
    }
    const letter = new THREE.Mesh(
      source.geometry,
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        vertexShader: letterVertex,
        fragmentShader: letterFragment,
        // Solid until the camera is about to pass, and drawn after the veil.
        transparent: true,
      }),
    )
    letter.renderOrder = 12

    const [x0, x1, y0, y1] = box
    const air = new THREE.Mesh(
      new THREE.PlaneGeometry(x1 - x0, y1 - y0).translate((x0 + x1) / 2, (y0 + y1) / 2, back - 0.05),
      new THREE.ShaderMaterial({
        uniforms: shared,
        vertexShader: `varying vec2 vUv, vAt; void main() { vUv = vec2(uv.x, 1.0 - uv.y); vAt = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: airFragment,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        transparent: true,
      }),
    )
    air.renderOrder = 11

    this.veil = new THREE.Mesh(
      new THREE.PlaneGeometry(2, 2),
      new THREE.ShaderMaterial({
        uniforms: {
          uStops: { value: new THREE.Vector4(1, 2, 3, 1) },
          uDim: { value: new THREE.Vector4() },
          uSize: { value: new THREE.Vector2(1, 1) },
          uStrength: { value: 0 },
        },
        vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
        fragmentShader: veilFragment,
        depthTest: false,
        depthWrite: false,
        transparent: true,
      }),
    )
    this.veil.renderOrder = 10

    this.hanging = new THREE.Group().add(letter, air)
    this.hanging.matrixAutoUpdate = false
    this.group = new THREE.Group().add(this.veil, this.hanging)
    this.group.traverse((o) => (o.frustumCulled = false))
    this.count = letters
    this.swing = Array.from({ length: letters }, () => new Spring(0, 70, 3.2))
    this.twist = Array.from({ length: letters }, () => new Spring(0, 95, 4.5))
    this.struck = new Array(letters).fill(Infinity)
    this.drop = new Spring(1, 34, 7.4)
    this.time = 0
    this.lean = { x: 0, y: 0 }
    this.anchor = null
    this.scratch = { local: new THREE.Matrix4(), place: new THREE.Matrix4(), turn: new THREE.Euler() }
  }

  // Let down from above (or up from below, where the headline is at the
  // bottom), and then the letters come on.
  open() {
    this.opened = this.time
    this.drop.value = 1
    this.drop.velocity = 0
    const order = Array.from({ length: this.count }, (_, i) => i)
    this.struck = order.map((i) => this.time + 1.0 + i * 0.05 + Math.random() * 0.3)
  }

  // A letter that is touched swings; one that is pressed also goes out and has
  // to strike again.
  touch(index, force, press) {
    if (!(index < this.count)) return
    this.swing[index].velocity += press ? -7 : -2.6 * Math.min(1.6, Math.abs(force) + 0.4)
    this.twist[index].velocity += clamp(force, -1.6, 1.6) * 3.2
    if (press) this.struck[index] = this.time + 0.22
  }

  // Where the page has its headline, in pixels. Read now and then while the
  // page is at rest, since fonts and the window may change it.
  measure(size) {
    this.next = this.time + 0.4
    const node = document.querySelector('.hero-name')
    if (!node) return
    const { left, top } = node.getBoundingClientRect()
    this.anchor = { x: left, y: top, em: parseFloat(getComputedStyle(node).fontSize) }
    const [w, h] = [size.width, size.height]
    // On upright screens wires would hang in front of him.
    this.anchor.low = w < h
    this.uniforms.uWires.value = Number(w >= h)
    const { uStops, uDim, uSize } = this.veil.material.uniforms
    uSize.value.set(w, h)
    // The same stops as .hero-scrim in index.css.
    if (w >= h) {
      const end = Math.max(32, (w - 1240) / 2) + Math.min(544, w * 0.52)
      uStops.value.set(end * 0.86, end + 64, end + 256, 1)
      uDim.value.set(0.85, 0.4, 0.16, 0)
    } else {
      uStops.value.set(h * 0.5, h * 0.5 + 1, h, 0)
      uDim.value.set(1, 0.45, 0.45, 0)
    }
  }

  update(delta, camera, size, { shown, storm = 0, calm = false }) {
    const dt = Math.min(delta, 0.05)
    this.time += dt
    const { place } = frame
    this.group.visible = shown && place < GONE
    if (!this.group.visible) return
    if (this.opened === undefined) this.open()
    if (!this.anchor || (place < 0.0004 && this.time > this.next) || size !== this.size) this.measure(size)
    this.size = size
    const { anchor, plan, drop, lean } = this
    if (!anchor) return

    // ---- letters
    const went = drop.value
    drop.target = 0
    drop.step(dt)
    const pulled = (drop.value - went) / Math.max(dt, 1e-3)
    const leaving = smoothstep(place, 0, GONE * 0.9)
    const glow = [0, 0]
    for (let i = 0; i < this.count; i++) {
      const [swing, twist] = [this.swing[i], this.twist[i]]
      // Braking and take-off set them swinging, each a little later.
      swing.target = clamp(pulled * 0.16, -0.7, 0.7) + leaving * 0.5
      let light = strike(this.time - this.struck[i])
      if (!calm) light *= 1 - 0.55 * storm * (0.4 + 0.6 * Math.abs(Math.sin(i * 7.7 + this.time * 40)))
      light *= 1 - smoothstep(leaving, 0.55, 0.95)
      this.pose[i].set(swing.step(dt), twist.step(dt), light)
      const word = i < this.uniforms.uFirst.value ? 0 : 1
      glow[word] += light / (word ? this.count - this.uniforms.uFirst.value : this.uniforms.uFirst.value)
    }
    this.uniforms.uGlow.value.set(...glow)
    this.uniforms.uFade.value = 1 - smoothstep(leaving, 0.6, 0.9)

    // ---- where it hangs
    lean.x = damp(lean.x, frame.pointer.x, 2.6, dt)
    lean.y = damp(lean.y, frame.pointer.y, 2.6, dt)
    const [across, up] = [camera.projectionMatrix.elements[0], camera.projectionMatrix.elements[5]]
    const [offX, offY] = [camera.projectionMatrix.elements[8], camera.projectionMatrix.elements[9]]
    // The camera really moves past it.
    const distance = lerp(DISTANCE, 0.05, leaving)
    const x = (anchor.x / size.width) * 2 - 1
    const y = 1 - ((anchor.y + BASELINE * anchor.em) / size.height) * 2
    const em = (anchor.em * 2 * DISTANCE) / (size.height * up)
    const away = anchor.low ? -(size.height - anchor.y + anchor.em) : anchor.y + anchor.em * 2.4
    const lift = (drop.value * away) / anchor.em
    const middle = plan.width / 2
    const { local, turn } = this.scratch
    camera.updateMatrixWorld()
    this.hanging.matrix
      .copy(camera.matrixWorld)
      .multiply(local.makeTranslation((DISTANCE * (x + offX)) / across, (DISTANCE * (y + offY)) / up, -distance))
      .multiply(local.makeScale(em, em, em))
      .multiply(local.makeTranslation(middle, lift, 0))
      .multiply(local.makeRotationFromEuler(turn.set(-lean.y * 0.05, lean.x * 0.1, 0)))
      .multiply(local.makeTranslation(-middle, 0, 0))
    this.hanging.matrixWorldNeedsUpdate = true
    this.uniforms.uLamp.value.set(lean.x * 0.9 - 0.1, 0.35 + lean.y * 0.5, -0.45).applyMatrix4(camera.matrixWorld)

    this.veil.material.uniforms.uStrength.value = 1 - smoothstep(place, 0, 0.07)
  }

  dispose() {
    this.group.traverse((o) => {
      o.geometry?.dispose()
      o.material?.dispose()
    })
  }
}
