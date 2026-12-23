import * as THREE from 'three'
import { packHdr } from '../world/hdr'

// The optical cable that carries messages out of the machine: a glass core
// with light running through it, inside a dark sheath.

export class Fibre {
  constructor() {
    const curve = new THREE.CatmullRomCurve3(
      [
        [-5.62, 0.26, -4.32],
        [-6.35, 0.26, -5.05],
        [-7.2, 0.42, -6.1],
        [-8.6, 1.5, -7.9],
        [-11.5, 2.4, -10.5],
        [-17, 2.6, -16],
      ].map((p) => new THREE.Vector3(...p)),
    )
    this.uniforms = { uTime: { value: 0 }, uFlow: { value: 0.3 }, uBurst: { value: 99 } }
    this.mesh = new THREE.Mesh(
      new THREE.TubeGeometry(curve, 160, 0.05, 12),
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        vertexShader:
          'varying vec3 vN, vW; varying float vS; void main() { vS = uv.x * 21.0; vN = normal; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
        fragmentShader: /* glsl */ `
          uniform float uTime, uFlow, uBurst;
          varying vec3 vN, vW;
          varying float vS;
          ${packHdr}
          float hash(float n) { return fract(sin(n * 127.1) * 43758.5453); }
          void main() {
            float f = abs(dot(normalize(vN), normalize(cameraPosition - vW)));
            float p = uTime * 5.0 - vS, id = floor(p / 1.7), d = p - id * 1.7;
            float packet = step(hash(id), 0.3 + uFlow * 0.7) * exp(-d * 2.6) * smoothstep(0.0, 0.08, d);
            float b = uBurst * 9.0 - vS;
            packet += step(0.0, b) * exp(-b * 0.9) * 3.0;
            vec3 tone = vec3(0.16, 0.95, 0.80);
            vec3 c = vec3(0.004, 0.006, 0.012) + tone * (0.05 + 0.16 * uFlow) * f + mix(tone, vec3(1.0), f * 0.6) * packet * f * f * 6.0;
            c += vec3(0.02, 0.05, 0.13) * pow(1.0 - f, 3.0);
            c = mix(c, vec3(0.0035, 0.0065, 0.022), 1.0 - exp(-pow(distance(vW, cameraPosition) * 0.085, 1.7)));
            gl_FragColor = vec4(packHdr(c), 1.0);
          }
        `,
      }),
    )
    this.mesh.frustumCulled = false
  }

  fire() {
    this.uniforms.uBurst.value = 0
  }

  update(dt, time, flow) {
    this.uniforms.uTime.value = time
    this.uniforms.uFlow.value = flow
    this.uniforms.uBurst.value = Math.min(99, this.uniforms.uBurst.value + dt)
  }

  dispose() {
    this.mesh.geometry.dispose()
    this.mesh.material.dispose()
  }
}
