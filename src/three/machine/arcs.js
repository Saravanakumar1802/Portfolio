import * as THREE from 'three'
import { packHdr } from '../world/hdr'

// Short electric arcs. Each one is a strip that crackles between two points
// and always faces the camera.

const COUNT = 7
const STEPS = 26

export class Arcs {
  constructor() {
    const strip = []
    const index = []
    for (let a = 0; a < COUNT; a++) {
      for (let i = 0; i <= STEPS; i++) strip.push(a, i / STEPS, -1, a, i / STEPS, 1)
      for (let i = 0; i < STEPS; i++) {
        const b = (a * (STEPS + 1) + i) * 2
        index.push(b, b + 1, b + 2, b + 2, b + 1, b + 3)
      }
    }
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(strip, 3))
    geometry.setIndex(index)
    const vectors = () => Array.from({ length: COUNT }, () => new THREE.Vector3())
    this.uniforms = {
      uTime: { value: 0 },
      uFrom: { value: vectors() },
      uTo: { value: vectors() },
      uLife: { value: new Array(COUNT).fill(0) },
    }
    this.next = 0
    this.mesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        vertexShader: /* glsl */ `
          uniform vec3 uFrom[${COUNT}], uTo[${COUNT}];
          uniform float uLife[${COUNT}], uTime;
          varying vec3 vArc;
          float hash(float n) { return fract(sin(n * 91.7) * 47453.5) * 2.0 - 1.0; }
          float noise(float x) { float i = floor(x), f = fract(x); return mix(hash(i), hash(i + 1.0), f); }
          vec3 path(int a, float t) {
            vec3 d = uTo[a] - uFrom[a];
            float l = length(d), s = floor(uTime * 24.0) + float(a) * 17.0, w = sin(t * 3.1416);
            vec3 j = vec3(noise(t * 5.0 + s), noise(t * 5.0 + s + 40.0), noise(t * 5.0 + s + 80.0)) * 0.10 + vec3(noise(t * 15.0 + s * 1.7), noise(t * 15.0 + s * 1.7 + 40.0), noise(t * 15.0 + s * 1.7 + 80.0)) * 0.035;
            return uFrom[a] + d * t + j * l * w + vec3(0.0, w * l * 0.24, 0.0);
          }
          void main() {
            int a = int(position.x + 0.5);
            float t = position.y;
            vec3 p = path(a, t), q = path(a, min(t + 0.04, 1.0)) - path(a, max(t - 0.04, 0.0));
            vec3 side = normalize(cross(q, cameraPosition - p) + 1e-5);
            vArc = vec3(position.z, uLife[a], t);
            vec4 v = viewMatrix * vec4(p + side * position.z * 0.055 * step(0.001, uLife[a]), 1.0);
            gl_Position = projectionMatrix * v;
          }
        `,
        fragmentShader: /* glsl */ `
          varying vec3 vArc;
          ${packHdr}
          void main() {
            float x = abs(vArc.x), core = max(0.10, fwidth(vArc.x));
            vec3 c = (vec3(0.75, 0.9, 1.0) * smoothstep(core, core * 0.3, x) * 22.0 + vec3(0.16, 0.42, 1.0) * exp(-x * x * 8.0) * (1.0 - x) * 1.5) * vArc.y;
            vec3 q = packHdr(c);
            gl_FragColor = vec4(q, max(q.r, max(q.g, q.b)));
          }
        `,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.CustomBlending,
        blendSrc: THREE.OneFactor,
        blendDst: THREE.OneMinusSrcAlphaFactor,
      }),
    )
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 5
    this.mesh.visible = false
  }

  strike(from, to) {
    const i = (this.next = (this.next + 1) % COUNT)
    this.uniforms.uFrom.value[i].fromArray(from)
    this.uniforms.uTo.value[i].fromArray(to)
    this.uniforms.uLife.value[i] = 1
  }

  update(dt, time) {
    this.uniforms.uTime.value = time
    let alive = false
    this.uniforms.uLife.value = this.uniforms.uLife.value.map((life) => {
      const next = Math.max(0, life - dt * 2.6)
      alive ||= next > 0
      return next
    })
    this.mesh.visible = alive
  }

  dispose() {
    this.mesh.geometry.dispose()
    this.mesh.material.dispose()
  }
}
