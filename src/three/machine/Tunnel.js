import * as THREE from 'three'
import { packHdr } from '../world/hdr'

// The ride through the display cable: glass fibres carrying red, green and
// blue light, with the code from his screen streaming along the walls. The
// tube always surrounds the camera; only the pattern on it travels.

const REACH = 46
const LENGTH = 70
const RINGS = 150
const SIDES = 64

const bend = (z) => [
  1.7 * Math.sin(z * 0.085) + 0.6 * Math.sin(z * 0.19 + 1.3),
  1.0 * Math.sin(z * 0.07 + 2) + 0.4 * Math.sin(z * 0.21),
]

// Lines of real code, painted once.
function codeTexture(files) {
  const canvas = document.createElement('canvas')
  canvas.width = 1024
  canvas.height = 512
  const c = canvas.getContext('2d')
  const lines = files
    .flatMap((file) => file.text.split('\n'))
    .map((line) => line.trim())
    .filter((line) => line.length > 6)
  c.font = '600 34px "Martian Mono Variable", monospace'
  c.textBaseline = 'middle'
  const tones = ['#ffffff', '#9fd2ff', '#ff8fa0', '#8ff0c4', '#ffffff', '#ffd98a']
  let next = 0
  for (let row = 0; row < 8; row++) {
    let x = 10
    while (x < 1000) {
      const text = lines[next++ % lines.length].slice(0, 26)
      const width = c.measureText(text).width
      if (x > 10 && x + width > 1020) break
      c.fillStyle = tones[(next * 5 + row) % tones.length]
      c.fillText(text, x, row * 64 + 34)
      x += width + 70
    }
  }
  const map = new THREE.CanvasTexture(canvas)
  map.wrapS = map.wrapT = THREE.RepeatWrapping
  map.anisotropy = 8
  map.flipY = false
  return map
}

export class Tunnel {
  constructor(files) {
    this.scene = new THREE.Scene()
    this.camera = new THREE.PerspectiveCamera(64, 1, 0.05, 80)
    const position = []
    const index = []
    for (let j = 0; j <= RINGS; j++) {
      const t = (j / RINGS) ** 1.5
      for (let i = 0; i <= SIDES; i++) position.push(i / SIDES, t, 0)
    }
    for (let j = 0; j < RINGS; j++) {
      for (let i = 0; i < SIDES; i++) {
        const a = j * (SIDES + 1) + i
        index.push(a, a + 1, a + SIDES + 1, a + 1, a + SIDES + 2, a + SIDES + 1)
      }
    }
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3))
    geometry.setIndex(index)
    this.uniforms = {
      tCode: { value: codeTexture(files) },
      uZ: { value: 0 },
      uTime: { value: 0 },
      uRush: { value: 0 },
      uDawn: { value: 0 },
    }
    this.mesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        side: THREE.DoubleSide,
        vertexShader: /* glsl */ `
          uniform float uZ;
          varying vec3 vWall; // angle 0..1, distance along the cable, distance ahead
          vec2 bend(float z) { return vec2(1.7 * sin(z * 0.085) + 0.6 * sin(z * 0.19 + 1.3), sin(z * 0.07 + 2.0) + 0.4 * sin(z * 0.21)); }
          void main() {
            float ahead = position.y * ${REACH.toFixed(1)} - 1.0;
            float z = uZ + ahead;
            float a = position.x * 6.2831853;
            vec2 p = bend(z) + vec2(cos(a), sin(a)) * 1.3;
            vWall = vec3(position.x, z, ahead);
            gl_Position = projectionMatrix * viewMatrix * vec4(p, -z, 1.0);
          }
        `,
        fragmentShader: /* glsl */ `
          uniform sampler2D tCode;
          uniform float uTime, uRush, uDawn;
          varying vec3 vWall;
          ${packHdr}
          float hash(float n) { return fract(sin(n * 127.1) * 43758.5453); }
          void main() {
            float a = vWall.x, z = vWall.y, ahead = max(vWall.z, 0.0);
            float fade = exp(-ahead * 0.055);
            vec3 c = vec3(0.0015, 0.004, 0.014);

            // Bundles of glass fibre: each lane carries one colour of light.
            float lanes = 45.0, x = a * lanes, id = floor(x), f = fract(x) - 0.5;
            float wide = fwidth(x);
            float k = mod(id, 3.0), h = hash(id);
            vec3 tone = k < 0.5 ? vec3(1.0, 0.11, 0.17) : k < 1.5 ? vec3(0.16, 1.0, 0.52) : vec3(0.13, 0.42, 1.0);
            tone = mix(tone, vec3(0.25, 0.62, 1.0), step(0.55, h) * 0.75);
            float core = max(0.05, wide * 0.6);
            float glass = smoothstep(core, 0.0, abs(f)) * 0.05 / core;
            float halo = exp(-f * f * 26.0);
            float speed = 9.0 + h * 11.0, gap = 7.0 + h * 9.0;
            float p = uTime * speed - z + h * 60.0, n = floor(p / gap), d = p - n * gap;
            float packet = step(hash(n + id * 7.3), 0.62) * exp(-d * mix(1.3, 0.35, uRush)) * smoothstep(0.0, 0.25, d);
            c += tone * (glass * 0.7 + halo * 0.012) + mix(tone, vec3(1.0), 0.35 * glass) * (glass * 26.0 + halo * 0.9) * packet;

            // Code streaming past on four ribbons of the wall.
            float bands = 4.0, b = a * bands + 0.08, inBand = fract(b), side = floor(b);
            float row = inBand / 0.5;
            if (row < 1.0) {
              vec2 st = vec2((z + uTime * (1.2 + side * 0.7)) * 0.115 + side * 0.31, (row * 3.0 + side * 2.0) / 8.0);
              vec4 ink = textureGrad(tCode, st, dFdx(vec2(z * 0.115, a * bands * 0.75)), dFdy(vec2(z * 0.115, a * bands * 0.75)));
              float margin = smoothstep(0.0, 0.05, row) * smoothstep(1.0, 0.95, row);
              c = mix(c, vec3(0.0015, 0.004, 0.016), 0.75 * margin) + ink.rgb * ink.a * margin * 1.7;
            }

            // Frame markers: the monitor's refresh, seen from inside.
            float m = fract(z / 9.0 - uTime * 0.35) - 0.5;
            float mark = smoothstep(max(0.006, fwidth(z / 9.0)), 0.0, abs(m));
            c += vec3(0.30, 0.62, 1.0) * mark * (1.0 - exp(-ahead * 0.4)) * 2.2;

            c = mix(vec3(0.004, 0.016, 0.07), c, fade);
            // Light at the end of the cable: a disc that grows as it comes closer.
            float reach = ahead / mix(38.0, 4.5, uDawn);
            c = mix(c, vec3(1.7, 2.5, 4.2), (1.0 - exp(-reach * reach)) * smoothstep(0.0, 0.3, uDawn));
            gl_FragColor = vec4(packHdr(c), 1.0);
          }
        `,
      }),
    )
    this.mesh.frustumCulled = false
    this.scene.add(this.mesh)
    this.target = new THREE.Vector3()
    this.last = 0
  }

  // `progress` 0..1 along the cable; `passing` is the time the light travels.
  update(dt, progress, aspect, pointer, passing = dt) {
    const { uniforms, camera } = this
    const z = progress * LENGTH
    uniforms.uTime.value += passing
    uniforms.uZ.value = z
    const rush = Math.min(1, Math.abs(z - this.last) / Math.max(dt, 1e-3) / 45)
    this.last = z
    uniforms.uRush.value += (rush - uniforms.uRush.value) * Math.min(1, dt * 5)
    uniforms.uDawn.value = THREE.MathUtils.smoothstep(progress, 0.7, 1)
    const [x, y] = bend(z)
    const [tx, ty] = bend(z + 5)
    camera.position.set(x + pointer.x * 0.16, y + pointer.y * 0.12, -z)
    camera.up.set(Math.sin((tx - x) * 0.34 + progress * 1.2), Math.cos((tx - x) * 0.34 + progress * 1.2), 0)
    camera.lookAt(this.target.set(tx, ty, -z - 5))
    camera.fov = (aspect < 1 ? 78 : 62) + uniforms.uRush.value * 14
    camera.aspect = aspect
    camera.updateProjectionMatrix()
  }

  dispose() {
    this.uniforms.tCode.value.dispose()
    this.mesh.geometry.dispose()
    this.mesh.material.dispose()
  }
}
