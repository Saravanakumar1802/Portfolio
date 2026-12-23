import * as THREE from 'three'
import { LightProbeGenerator } from 'three/examples/jsm/lights/LightProbeGenerator.js'
import { frame } from '../../lib/store'
import { sceneUniforms } from '../world/bakedMaterial'
import { FACE, KNEE } from '../world/roomLight'
import { GROUPS } from '../world/lighting'
import { machineUniforms } from '../machine/machineMaterials'

// Development only. Photographs a finished world in all directions from its
// centre, for its own reflections, and stores the six pictures side by side:
//
//   await __photograph.room()   → src/assets/studio/room-light.webp
//                                 + src/three/world/irradiance.json
//   await __photograph.board()  → src/assets/machine/board-light.webp
//
// The browser saves PNG files; both light pictures ship as WebP (Pillow:
// quality=96, method=6).
//
// It also takes the loader's pictures: the opening shot with the lights out,
// with all of them on, and with each one alone (scripts/studio/stills.py turns
// those into the pictures and masks in src/assets/loader):
//
//   await __photograph.stills()
//
// and, with reduced motion emulated in the browser's developer tools, the
// picture that stands in for the studio where there is no WebGL:
//
//   await __photograph.desk()
//
// Run it again (console of the dev server) whenever a world was rebuilt.

// The soft boxes the board was lit by, as seen in its reflections.
const CARDS = [
  [[0.5, 6.4, -1.5], [Math.PI / 2, 0, 0], [11, 6], '#8fa4ff', 1.64],
  [[-3.5, 3.2, -8.9], [0, 0, 0], [9, 2.2], '#5f7dff', 4.2],
  [[9.4, 2.4, 4], [0, -Math.PI / 2, 0], [4, 1.6], '#ff9d6b', 7.5],
  [[-4, 4.5, 8.9], [0, Math.PI, 0], [6, 2], '#a9b6ff', 2.9],
  [[-3.4, 5.6, 3.4], [Math.PI / 2.6, 0, 0], [0.7, 0.7], '#fff1df', 60],
]

function shoot(renderer, scene, position, far) {
  const cube = new THREE.WebGLCubeRenderTarget(FACE, { type: THREE.HalfFloatType })
  const camera = new THREE.CubeCamera(0.05, far, cube)
  camera.position.copy(position)
  camera.update(renderer, scene)
  return cube
}

// Six faces in two rows, square-rooted and range-compressed (see roomLight.js).
async function develop(renderer, cube, knee) {
  const canvas = Object.assign(document.createElement('canvas'), { width: FACE * 3, height: FACE * 2 })
  const context = canvas.getContext('2d')
  const half = new Uint16Array(FACE * FACE * 4)
  for (let face = 0; face < 6; face++) {
    renderer.readRenderTargetPixels(cube, 0, 0, FACE, FACE, half, face)
    const picture = context.createImageData(FACE, FACE)
    for (let i = 0; i < half.length; i += 4) {
      const c = [0, 1, 2].map((k) => Math.max(0, THREE.DataUtils.fromHalfFloat(half[i + k])))
      const top = knee + Math.max(...c)
      c.forEach((value, k) => {
        picture.data[i + k] = Math.round(Math.sqrt(value / top) * 255)
      })
      picture.data[i + 3] = 255
    }
    context.putImageData(picture, (face % 3) * FACE, Math.floor(face / 3) * FACE)
  }
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/png'))
}

function save(blob, name) {
  const link = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: name })
  link.click()
}

const blank = () => new THREE.WebGLCubeRenderTarget(1).texture

async function room(renderer, stage) {
  const scene = new THREE.Scene()
  const pieces = [stage.room.group, stage.rain.mesh, ...Object.values(stage.panels)]
  scene.add(...pieces)
  // The room must not reflect itself while being photographed.
  const { value } = sceneUniforms.uEnv
  sceneUniforms.uEnv.value = blank()
  sceneUniforms.uMirrorPass.value = 1
  const cube = shoot(renderer, scene, sceneUniforms.uEnvPos.value, 30)
  sceneUniforms.uMirrorPass.value = 0
  sceneUniforms.uEnv.value = value
  stage.group.add(...pieces)
  const probe = await LightProbeGenerator.fromCubeRenderTarget(renderer, cube)
  const irradiance = probe.sh.coefficients.map((c) => c.toArray().map((x) => Number(x.toFixed(5))))
  return { picture: await develop(renderer, cube, KNEE.room), irradiance }
}

async function board(renderer, machine) {
  const cards = new THREE.Group()
  CARDS.forEach(([position, rotation, size, color, strength]) => {
    const light = new THREE.MeshBasicMaterial({
      color: new THREE.Color(color).multiplyScalar(strength),
      side: THREE.DoubleSide,
    })
    const card = new THREE.Mesh(new THREE.PlaneGeometry(...size), light)
    card.position.set(...position)
    card.rotation.set(...rotation)
    cards.add(card)
  })
  const { uEnv, uWave, uCapture, uEnvPos } = machineUniforms
  const before = [uEnv.value, uWave.value]
  machine.scene.add(cards)
  machine.currents.mesh.visible = false
  machine.setLevels(1)
  uWave.value = 16
  uCapture.value = 1
  uEnv.value = blank()
  const cube = shoot(renderer, machine.scene, uEnvPos.value, 60)
  uCapture.value = 0
  ;[uEnv.value, uWave.value] = before
  machine.currents.mesh.visible = true
  machine.scene.remove(cards)
  return { picture: await develop(renderer, cube, KNEE.board) }
}

// How bright each light is in the loader's pictures. `moon` is the light a
// flash of lightning throws through the window, at a trickle; `room` is what
// the reflections show. He is only there once all lights are on.
const OUT = { base: 0.2, moon: 0.06, room: 0.3, decor: 0, lamp: 0, monitor: 0, key: 0, neon: 0, pc: 0 }
const ON = { ...Object.fromEntries(Object.keys(OUT).map((name) => [name, 1])), moon: 0 }
const STILLS = {
  dark: OUT,
  screens: { ...OUT, monitor: 1, pc: 1 },
  neon: { ...OUT, neon: 1, decor: 1 },
  lamp: { ...OUT, lamp: 1 },
  full: ON,
  lit: { ...ON, present: true },
}
const FRAMES = { wide: [2576, 1080], tall: [828, 1792] }

const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve))

// The view as it is, in the size of a frame.
async function view(root, [width, height]) {
  const { gl, advance, setSize, setFrameloop } = root()
  setFrameloop('never')
  gl.setPixelRatio(1)
  setSize(width, height)
  await nextFrame()
  for (let i = 0; i < 4; i++) {
    frame.touched = performance.now() // or it would rest between two frames
    advance(performance.now() + i * 16)
  }
  return new Promise((resolve) => gl.domElement.toBlob(resolve, 'image/png'))
}

async function still(root, worlds, [width, height], lights) {
  const { gl, advance, setSize, setFrameloop } = root()
  const { studio: stage, pipeline } = worlds
  const { update } = stage
  setFrameloop('never')
  window.__still = true
  const { __director: director } = window
  director.intro()
  director.update(0, root().camera)
  director.avatar.root.visible = Boolean(lights.present)
  gl.setPixelRatio(1)
  setSize(width, height)
  await nextFrame()
  stage.update = (delta, options) => {
    update.call(stage, 0, { ...options, calm: true, feet: lights.present ? options.feet : null })
    GROUPS.forEach((name, i) => sceneUniforms.uGroup.value[i].multiplyScalar(lights[name] ?? 1))
    sceneUniforms.uGroup.value[GROUPS.indexOf('lightning')].set(0.62, 0.74, 1).multiplyScalar(lights.moon * 8)
    worlds.studio.room.glows.forEach((name, i) => {
      stage.room.glowLevels.value[i] *= name === 'base' ? (lights.base < 1 ? 0 : 1) : lights[name]
    })
    // The studio never touches this one, so it would stay dimmed.
    stage.lights.fill.intensity = stage.lights.fill.userData.base
    const real = { key: 'key', fill: 'key', lamp: 'lamp', monitor: 'monitor', rim: 'neon' }
    Object.entries(real).forEach(([name, group]) => {
      stage.lights[name].intensity *= lights[group]
    })
    if (lights.moon) stage.lights.sky.intensity *= 1 + lights.moon * 9
    Object.values(stage.panels).forEach((panel) => {
      panel.material.uniforms.uPower.value = 1.5 * lights.monitor
    })
    sceneUniforms.uEnvGain.value *= lights.room
  }
  const { uGrain, uVignette } = pipeline.look
  const grain = uGrain.value
  uGrain.value = 0
  Object.defineProperty(uVignette, 'value', { configurable: true, get: () => 0, set: () => {} })
  // The floor reflects the previous frame's shadow map, so draw a few.
  for (let i = 0; i < 4; i++) advance(performance.now() + i * 16)
  const picture = await new Promise((resolve) => gl.domElement.toBlob(resolve, 'image/png'))
  delete uVignette.value
  uVignette.value = 0.55
  uGrain.value = grain
  delete stage.update
  stage.lights.fill.intensity = stage.lights.fill.userData.base
  director.avatar.root.visible = true
  window.__still = false
  return picture
}

export function installPhotographer(root, worlds) {
  const renderer = root().gl
  window.__photograph = {
    root,
    shootRoom: () => room(renderer, worlds.studio),
    shootBoard: () => board(renderer, worlds.machine),
    shootStill: (format, name) =>
      name === 'desk' ? view(root, FRAMES[format]) : still(root, worlds, FRAMES[format], STILLS[name]),
    async room() {
      const { picture, irradiance } = await this.shootRoom()
      save(picture, 'room-light.png')
      save(new Blob([JSON.stringify(irradiance)], { type: 'application/json' }), 'irradiance.json')
    },
    async board() {
      save((await this.shootBoard()).picture, 'board-light.png')
    },
    async stills() {
      for (const format of Object.keys(FRAMES)) {
        for (const name of Object.keys(STILLS)) save(await this.shootStill(format, name), `${format}-${name}.png`)
      }
      window.location.reload()
    },
    async desk() {
      for (const format of Object.keys(FRAMES)) save(await this.shootStill(format, 'desk'), `${format}-desk.png`)
      window.location.reload()
    },
  }
}
