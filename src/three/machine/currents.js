import * as THREE from 'three'
import { packHdr } from '../world/hdr'
import { FLOWS } from './board'

// Electricity: packets of light running along the board's real traces. Every
// route becomes one flat ribbon in a single mesh, so all of it is one draw.

const HALO = 0.085
const LIFT = 0.004

function ribbon(points, out, kind, seed, index) {
  const lengths = [0]
  for (let i = 1; i < points.length; i++)
    lengths.push(lengths[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]))
  const total = lengths.at(-1)
  const base = out.position.length / 3
  points.forEach(([x, z], i) => {
    const a = points[Math.max(0, i - 1)]
    const b = points[Math.min(points.length - 1, i + 1)]
    const normal = (p, q) => {
      const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1
      return [-(q[1] - p[1]) / l, (q[0] - p[0]) / l]
    }
    const n1 = normal(i ? a : points[0], i ? [x, z] : points[1])
    const n2 = normal(i < points.length - 1 ? [x, z] : points.at(-2), i < points.length - 1 ? b : points.at(-1))
    const m = [n1[0] + n2[0], n1[1] + n2[1]]
    const k = 1 / Math.max(0.35, m[0] * n1[0] + m[1] * n1[1])
    ;[-1, 1].forEach((side) => {
      out.position.push(x + m[0] * k * HALO * side, LIFT, z + m[1] * k * HALO * side)
      out.path.push(lengths[i], side, total, seed)
      out.kind.push(kind, index)
    })
    if (i)
      out.index.push(base + i * 2 - 2, base + i * 2 - 1, base + i * 2, base + i * 2, base + i * 2 - 1, base + i * 2 + 1)
  })
  return total
}

export class Currents {
  constructor(routes, chipColors) {
    const out = { position: [], path: [], kind: [], index: [] }
    this.lengths = {}
    let seed = 0
    FLOWS.forEach((name, kind) => {
      this.lengths[name] = Math.max(
        ...routes[name].map((line, i) => ribbon(line, out, kind, (seed = (seed + 0.618034) % 1), i)),
      )
    })
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(out.position, 3))
    geometry.setAttribute('path', new THREE.Float32BufferAttribute(out.path, 4))
    geometry.setAttribute('kind', new THREE.Float32BufferAttribute(out.kind, 2))
    geometry.setIndex(out.index)
    this.uniforms = {
      uTime: { value: 0 },
      // Per route: how busy it is, and seconds since it last fired in full.
      uFlow: { value: FLOWS.map(() => 0) },
      uBurst: { value: FLOWS.map(() => 99) },
      uTint: {
        value: ['#8fd3ff', '#b79bff', '#ff6b7e', '#ffb066', '#9fd2ff', '#7fb4ff', '#6ff0b8'].map(
          (c) => new THREE.Color(c),
        ),
      },
      uChip: { value: chipColors.map(() => 99) },
      uChipTint: { value: chipColors.map((c) => new THREE.Color(c)) },
      uSpeed: { value: 3.4 },
    }
    this.mesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        vertexShader: /* glsl */ `
          attribute vec4 path;
          attribute vec2 kind;
          uniform float uFlow[7], uBurst[7], uChip[${chipColors.length}];
          uniform vec3 uTint[7], uChipTint[${chipColors.length}];
          varying vec4 vPath;
          varying vec4 vTone; // colour, busyness
          varying float vBurst, vDepth;
          void main() {
            int k = int(kind.x + 0.5);
            vPath = path;
            vTone = vec4(uTint[k], uFlow[k]);
            vBurst = uBurst[k];
            if (k == 4) {
              int c = int(kind.y + 0.5);
              vTone.rgb = uChipTint[c];
              vBurst = min(vBurst, uChip[c]);
            }
            vec4 p = viewMatrix * modelMatrix * vec4(position, 1.0);
            vDepth = -p.z;
            gl_Position = projectionMatrix * p;
          }
        `,
        fragmentShader: /* glsl */ `
          uniform float uTime, uSpeed;
          varying vec4 vPath;
          varying vec4 vTone;
          varying float vBurst, vDepth;
          ${packHdr}
          float hash(float n) { return fract(sin(n * 127.1) * 43758.5453); }
          // Light of the packet train at distance s: sharp head, fading tail.
          float train(float s, float speed, float gap, float seed, float tail) {
            float p = uTime * speed - s + seed * 40.0;
            float id = floor(p / gap), d = p - id * gap;
            float on = step(hash(id + seed * 91.0), 0.34 + vTone.a * 0.4);
            return on * exp(-d * tail) * smoothstep(0.0, 0.03, d);
          }
          void main() {
            float s = vPath.x, across = abs(vPath.y), L = vPath.z;
            // The visible line never gets thinner than a pixel.
            float core = max(0.13, fwidth(vPath.y) * 0.9);
            float line = smoothstep(core, core * 0.35, across) * 0.13 / core;
            float halo = exp(-across * across * 7.0) * (1.0 - across);
            float flow = (train(s, uSpeed, 2.3, vPath.w, 3.6) + train(s, uSpeed * 1.7, 5.1, vPath.w + 0.37, 5.0)) * vTone.a;
            float b = vBurst * 9.0 - s;
            flow += step(0.0, b) * exp(-b * 1.5) * 2.6 * smoothstep(0.0, 0.04, b);
            float ends = smoothstep(0.0, 0.12, s) * smoothstep(0.0, 0.12, L - s);
            float light = (line * 7.0 + halo * 0.55) * flow * ends + line * vTone.a * 0.10;
            vec3 c = mix(vTone.rgb, vec3(1.0), line * min(flow, 1.0) * 0.55) * light * exp(-vDepth * 0.055);
            vec3 q = packHdr(c);
            gl_FragColor = vec4(q, max(q.r, max(q.g, q.b)));
          }
        `,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        // Adds light, yet can never push the packed colour past white.
        blending: THREE.CustomBlending,
        blendSrc: THREE.OneFactor,
        blendDst: THREE.OneMinusSrcAlphaFactor,
      }),
    )
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 3
  }

  flow(name, amount) {
    this.uniforms.uFlow.value[FLOWS.indexOf(name)] = amount
  }

  fire(name) {
    this.uniforms.uBurst.value[FLOWS.indexOf(name)] = 0
  }

  fireChip(index) {
    this.uniforms.uChip.value[index] = 0
  }

  update(dt, time) {
    const { uBurst, uChip, uTime } = this.uniforms
    uTime.value = time
    for (let i = 0; i < uBurst.value.length; i++) uBurst.value[i] = Math.min(99, uBurst.value[i] + dt)
    for (let i = 0; i < uChip.value.length; i++) uChip.value[i] = Math.min(99, uChip.value[i] + dt)
  }

  dispose() {
    this.mesh.geometry.dispose()
    this.mesh.material.dispose()
  }
}
