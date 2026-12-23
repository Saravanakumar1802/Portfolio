import * as THREE from 'three'
import { packHdr } from '../world/hdr'
import { machineUniforms } from './machineMaterials'

// What lies beyond the board: the case's big fans turning in the haze, the
// studio seen out of focus through the glass side, and dust in the light.

const additive = {
  transparent: true,
  depthWrite: false,
  blending: THREE.CustomBlending,
  blendSrc: THREE.OneFactor,
  blendDst: THREE.OneMinusSrcAlphaFactor,
}

function sky(room) {
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(38, 32, 16),
    new THREE.ShaderMaterial({
      uniforms: { uCapture: machineUniforms.uCapture, tRoom: { value: room } },
      side: THREE.BackSide,
      depthWrite: false,
      vertexShader:
        'varying vec3 vP; void main() { vP = position; gl_Position = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform samplerCube tRoom;
        uniform float uCapture;
        varying vec3 vP;
        ${packHdr}
        void main() {
          vec3 d = normalize(vP);
          if (uCapture > 0.5) {
            // Reflections see a photographer's dome: soft light from above.
            float up = smoothstep(-0.05, 0.95, d.y);
            gl_FragColor = vec4(mix(vec3(0.02, 0.035, 0.10), vec3(0.55, 0.68, 1.15), up) + vec3(0.55, 0.22, 0.12) * pow(max(d.x, 0.0), 6.0) * up, 1.0);
            return;
          }
          float low = exp(-abs(d.y + 0.02) * 4.5);
          vec3 c = vec3(0.0016, 0.0032, 0.0120) + low * vec3(0.0045, 0.0140, 0.0560);
          // The glass side of the case, divided by its frame.
          float side = smoothstep(0.05, 0.45, d.x + d.z * 0.25);
          float frame = smoothstep(0.012, 0.03, abs(fract(atan(d.z, d.x) * 1.1 + 0.32) - 0.5) * 0.9);
          vec3 room = textureLod(tRoom, vec3(d.x * 0.6, d.y * 0.8 + 0.12, d.z), 4.2).rgb;
          c += room * side * frame * 0.16 * smoothstep(-0.12, 0.10, d.y);
          gl_FragColor = vec4(packHdr(c), 1.0);
        }
      `,
    }),
  )
  mesh.renderOrder = -2
  mesh.frustumCulled = false
  return mesh
}

const FANS = [
  // x, y, z, radius, facing, hue
  [-6.4, 3.0, -12, 2.9, 0, 0.0],
  [0.1, 3.0, -12.4, 2.9, 0, 0.35],
  [6.6, 3.0, -12, 2.9, 0, 0.7],
  [-4.2, 3.0, 12.5, 2.9, Math.PI, 0.7],
  [3.4, 3.0, 12.5, 2.9, Math.PI, 0.15],
]

function fans(time) {
  const group = new THREE.Group()
  const geometry = new THREE.PlaneGeometry(2, 2)
  FANS.forEach(([x, y, z, radius, turn, hue], i) => {
    const mesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        ...additive,
        uniforms: { uTime: time, uHue: { value: hue }, uSpin: { value: 2.1 + i * 0.17 } },
        vertexShader:
          'varying vec2 vP; void main() { vP = position.xy; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0); }',
        fragmentShader: /* glsl */ `
          uniform float uTime, uHue, uSpin;
          varying vec2 vP;
          ${packHdr}
          void main() {
            float r = length(vP);
            if (r > 1.0) discard;
            float a = atan(vP.y, vP.x);
            // Nine curved blades, softened by their own speed.
            float b = cos(9.0 * (a + r * 0.9 - uTime * uSpin));
            float blade = smoothstep(-0.35, 0.45, b) * smoothstep(0.27, 0.33, r) * smoothstep(0.90, 0.86, r);
            float hub = smoothstep(0.30, 0.28, r);
            float t = fract(a / 6.2832 * 2.0 + uTime * 0.07 + uHue);
            vec3 tone = mix(vec3(0.16, 0.42, 1.0), vec3(0.95, 0.14, 0.26), smoothstep(0.25, 0.75, abs(t * 2.0 - 1.0)));
            float led = exp(-pow((r - 0.945) / 0.012, 2.0));
            float glow = exp(-pow((r - 0.945) / 0.12, 2.0));
            vec3 c = tone * (led * 3.4 + glow * 0.17) + vec3(0.004, 0.012, 0.045) * (1.0 - blade) * smoothstep(1.0, 0.4, r) + tone * blade * 0.045 * smoothstep(0.35, 0.9, r);
            c *= 1.0 - hub * 0.85;
            vec3 q = packHdr(c * 0.8);
            gl_FragColor = vec4(q, max(q.r, max(q.g, q.b)));
          }
        `,
      }),
    )
    mesh.position.set(x, y, z)
    mesh.rotation.y = turn
    mesh.scale.setScalar(radius)
    group.add(mesh)
  })
  return group
}

const MOTES = 240

function dust(time) {
  const position = new Float32Array(MOTES * 3)
  const seed = new Float32Array(MOTES)
  for (let i = 0; i < MOTES; i++) {
    position.set([(Math.random() - 0.5) * 15, 0.15 + Math.random() * 3.6, (Math.random() - 0.5) * 13], i * 3)
    seed[i] = Math.random()
  }
  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3))
  geometry.setAttribute('seed', new THREE.BufferAttribute(seed, 1))
  const points = new THREE.Points(
    geometry,
    new THREE.ShaderMaterial({
      ...additive,
      uniforms: { uTime: time, uScale: { value: 1000 } },
      vertexShader: /* glsl */ `
        attribute float seed;
        uniform float uTime, uScale;
        varying vec2 vTone;
        void main() {
          vec3 p = position;
          float t = uTime * (0.05 + seed * 0.07) + seed * 40.0;
          p += vec3(sin(t * 1.7) * 0.6, sin(t * 1.1 + 2.0) * 0.25, cos(t * 1.3) * 0.6);
          vec4 v = viewMatrix * vec4(p, 1.0);
          float size = (0.004 + seed * seed * 0.010) * uScale / max(-v.z, 0.2);
          gl_PointSize = clamp(size, 1.5, 26.0);
          vTone = vec2(seed, clamp(2.0 / size, 0.12, 1.0) * smoothstep(0.25, 0.9, -v.z) * exp(v.z * 0.12));
          gl_Position = projectionMatrix * v;
        }
      `,
      fragmentShader: /* glsl */ `
        varying vec2 vTone;
        ${packHdr}
        void main() {
          float d = length(gl_PointCoord - 0.5) * 2.0;
          float a = smoothstep(1.0, 0.2, d) * vTone.y;
          vec3 q = packHdr(mix(vec3(0.30, 0.58, 1.0), vec3(1.0, 0.45, 0.45), step(0.86, vTone.x)) * a * 0.75);
          gl_FragColor = vec4(q, max(q.r, max(q.g, q.b)));
        }
      `,
    }),
  )
  points.frustumCulled = false
  points.renderOrder = 4
  return points
}

export function createBackdrop(room) {
  const time = { value: 0 }
  const group = new THREE.Group()
  const motes = dust(time)
  group.add(sky(room), fans(time), motes)
  return {
    group,
    update(seconds, height) {
      time.value = seconds
      motes.material.uniforms.uScale.value = height * 1.5
    },
    dispose() {
      group.traverse((object) => {
        object.geometry?.dispose()
        object.material?.dispose()
      })
    },
  }
}
