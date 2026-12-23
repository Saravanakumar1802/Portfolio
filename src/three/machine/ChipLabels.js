import * as THREE from 'three'
import { packHdr } from '../world/hdr'
import { CHIP_TOP } from './board'
import { machineUniforms } from './machineMaterials'

// Laser-etched names on the twenty skill chips. The text is painted from the
// site's own data, so editing a skill never needs a new model.

const COLUMNS = 5
const ROWS = 4
const CELL = [384, 256]
const SIZE = [0.57, 0.38]

function sheet(skills, categories) {
  const canvas = document.createElement('canvas')
  canvas.width = COLUMNS * CELL[0]
  canvas.height = ROWS * CELL[1]
  const c = canvas.getContext('2d')
  c.textBaseline = 'middle'
  skills.forEach((skill, i) => {
    const x = (i % COLUMNS) * CELL[0]
    const y = Math.floor(i / COLUMNS) * CELL[1]
    const { label } = categories[skill.category]
    c.fillStyle = '#fff'
    let size = 62
    do c.font = `700 ${size}px "Onest Variable", sans-serif`
    while (c.measureText(skill.name).width > CELL[0] - 56 && (size -= 2) > 30)
    c.fillText(skill.name, x + 28, y + 108)
    c.font = '500 21px "Martian Mono Variable", monospace'
    c.globalAlpha = 0.62
    c.fillText(label.toUpperCase(), x + 29, y + 170)
    c.fillText(`S${String(i + 1).padStart(2, '0')}`, x + CELL[0] - 74, y + 44)
    c.globalAlpha = 1
    c.fillRect(x + 28, y + 206, 132, 6)
  })
  const map = new THREE.CanvasTexture(canvas)
  map.flipY = false
  map.anisotropy = 8
  return map
}

export class ChipLabels {
  constructor(skills, categories, slots, parts) {
    const n = skills.length
    const position = []
    const uv = []
    const chip = []
    const index = []
    skills.forEach((_, i) => {
      const [x, z] = slots[i]
      const u = (i % COLUMNS) / COLUMNS
      const v = Math.floor(i / COLUMNS) / ROWS
      ;[
        [-1, -1],
        [1, -1],
        [-1, 1],
        [1, 1],
      ].forEach(([a, b]) => {
        position.push(x + (a * SIZE[0]) / 2, CHIP_TOP + 0.0015, z + (b * SIZE[1]) / 2)
        uv.push(u + (a + 1) / 2 / COLUMNS, v + (b + 1) / 2 / ROWS)
        chip.push(i, parts[i])
      })
      index.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3)
    })
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3))
    geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2))
    geometry.setAttribute('chip', new THREE.Float32BufferAttribute(chip, 2))
    geometry.setIndex(index)
    this.lit = new Array(n).fill(0)
    this.mesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        uniforms: {
          ...machineUniforms,
          tSheet: { value: sheet(skills, categories) },
          uTone: { value: skills.map((s) => new THREE.Color(categories[s.category].color)) },
          uLit: { value: this.lit },
        },
        vertexShader: /* glsl */ `
          attribute vec2 chip;
          uniform mat4 uPart[24];
          uniform vec3 uTone[${n}];
          uniform float uLit[${n}];
          varying vec2 vUv, vCell;
          varying vec3 vTone, vWorld;
          varying float vLit;
          void main() {
            vec4 w = uPart[int(chip.y + 0.5)] * vec4(position, 1.0);
            int i = int(chip.x + 0.5);
            vUv = uv;
            vCell = fract(uv * vec2(${COLUMNS.toFixed(1)}, ${ROWS.toFixed(1)}) * 0.99999);
            vTone = uTone[i];
            vLit = uLit[i];
            vWorld = w.xyz;
            gl_Position = projectionMatrix * viewMatrix * w;
          }
        `,
        fragmentShader: /* glsl */ `
          uniform sampler2D tSheet;
          uniform vec2 uCpu;
          uniform float uWave;
          varying vec2 vUv, vCell;
          varying vec3 vTone, vWorld;
          varying float vLit;
          ${packHdr}
          void main() {
            float on = smoothstep(uWave, uWave - 1.8, distance(vWorld.xz, uCpu));
            float ink = texture2D(tSheet, vUv).a;
            float bar = step(0.79, vCell.y);
            // Idle: a soft etched print. Selected: lit from inside, with a rim.
            vec2 e = min(vCell, 1.0 - vCell) * vec2(1.5, 1.0);
            float rim = exp(-pow((min(e.x, e.y) - 0.035) / 0.016, 2.0));
            vec3 idle = mix(vec3(0.34, 0.38, 0.48), vTone * 0.75, bar) * (0.10 + 0.55 * on);
            vec3 c = mix(idle, mix(vTone, vec3(1.0), 0.55) * 3.4, vLit) * ink + vTone * vLit * (rim * 5.0 + 0.05);
            float a = max(ink, vLit * (0.25 + rim));
            if (a < 0.01) discard;
            gl_FragColor = vec4(packHdr(c / max(a, 0.05)), a);
          }
        `,
        transparent: true,
        depthWrite: false,
        polygonOffset: true,
        polygonOffsetFactor: -2,
        polygonOffsetUnits: -2,
      }),
    )
    this.mesh.renderOrder = 2
    this.mesh.frustumCulled = false
  }

  dispose() {
    this.mesh.material.uniforms.tSheet.value.dispose()
    this.mesh.material.dispose()
    this.mesh.geometry.dispose()
  }
}
