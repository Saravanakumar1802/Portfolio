import * as THREE from 'three'
import { CHAIR } from '../layout'
import { rig } from '../character/rig'
import { OCCLUDERS, sceneUniforms } from './bakedMaterial'
import { MIRROR_LAYER, buildRoom, posePart } from './buildRoom'
import { createCradle } from './cradle'
import { surfaceMaterial } from './dynamicMaterial'
import { packHdr, packOutput } from './hdr'
import { studioLights } from './lighting'
import { RainGlass } from './RainGlass'
import { KNEE, lightCube, unpackLight } from './roomLight'
import { Spring } from './spring'
import { createChatScreen } from './chatScreen'
import { createEditorScreen } from './editorScreen'
import { FILES } from './files'
import { Typist } from './typist'

const WINDOW = { x0: -2.72, x1: -0.92, y0: 0.8, y1: 2.42, z: -1.73 }
const { light } = studioLights
const damp = THREE.MathUtils.damp
const UP = new THREE.Vector3(0, 1, 0)
const Z = new THREE.Vector3(0, 0, 1)
const ONE = new THREE.Vector3(1, 1, 1)
const SPOT_WATTS = 1 / (4 * Math.PI) // Blender watts → three.js candela
const TIMEZONE = 'Asia/Kolkata'
// How bright each baked light group is by default (see lighting.js).
const MIX = { base: 1.3, decor: 1.25, lamp: 1.1, monitor: 1.05, neon: 1.3, pc: 1.35, lightning: 0.6 }
const clockFormat = new Intl.DateTimeFormat('en-GB', {
  timeZone: TIMEZONE,
  hour: 'numeric',
  minute: 'numeric',
  second: 'numeric',
  hour12: false,
})

export class StudioStage {
  constructor(world, { mirror } = {}) {
    this.world = world
    this.group = new THREE.Group()
    this.room = buildRoom(world, mirror?.uniforms)
    this.group.add(this.room.group)
    // One schedule drives the editor, the key caps and his fingers.
    this.typist = new Typist(FILES)
    this.board = new THREE.Matrix4().fromArray(world.manifest.pivots.keys)
    this.screens = { screenMain: createEditorScreen(this.typist), screenSide: createChatScreen() }
    this.time = 0
    this.power = { lamp: 1, neon: 1, pc: 1 }
    this.on = { lamp: true, neon: true, pc: true }
    this.warmth = 1
    this.fanSpeed = 1
    this.keyPress = new Float32Array(88)
    this.keyHeld = new Float32Array(88)
    this.cradle = createCradle()
    this.duck = { squash: new Spring(0, 240, 9), hop: new Spring(0, 160, 7) }
    this.mug = new Spring(0, 90, 5)
    this.guitar = new Spring(0, 42, 1.6)
    this.consoleAt = -Infinity // when the console was last woken
    this.storm = { queue: [], level: 0, next: 9 }
    this.chairMotion = {
      lastZ: rig.chairZ,
      lastYaw: rig.chairYaw,
      tilt: new Spring(0, 70, 9),
      bob: new Spring(0, 130, 8),
      casters: [0, 0, 0, 0, 0],
    }
    this.scratch = { q: new THREE.Quaternion(), v: new THREE.Vector3(), e: new THREE.Euler(), m: new THREE.Matrix4() }

    this.addGlass()
    this.addScreens()
    this.addChair()
    this.addLights()
    this.rain = new RainGlass(WINDOW, world.textures)
    this.group.add(this.rain.mesh)
  }

  addGlass() {
    const { named } = this.room
    const glass = named['glass|none']
    if (glass) {
      glass.material = new THREE.ShaderMaterial({
        uniforms: { uEnv: sceneUniforms.uEnv },
        vertexShader: `varying vec3 vW, vN; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: /* glsl */ `
          uniform samplerCube uEnv;
          varying vec3 vW, vN;
          void main() {
            vec3 v = normalize(vW - cameraPosition), n = normalize(vN);
            float f = 0.04 + 0.96 * pow(1.0 - abs(dot(v, n)), 5.0);
            gl_FragColor = vec4(textureLod(uEnv, reflect(v, n), 0.8).rgb * f + vec3(0.0006, 0.0008, 0.0014), 0.06 + f * 0.5);
          }
        `,
        transparent: true,
        depthWrite: false,
      })
      glass.renderOrder = 2
      this.group.add(glass)
    }
    const phone = named['phone|none']
    if (phone) {
      phone.material = packOutput(
        new THREE.MeshBasicMaterial({ map: this.world.textures.phone, color: new THREE.Color(0.75, 0.75, 0.75) }),
      )
      this.group.add(phone)
    }
  }

  addScreens() {
    const { named } = this.room
    this.panels = {}
    ;['screenMain', 'screenSide'].forEach((name) => {
      const mesh = named[`${name}|none`]
      const screen = this.screens[name]
      if (!mesh || !screen) return
      mesh.material = new THREE.ShaderMaterial({
        uniforms: {
          tScreen: { value: screen.texture },
          uEnv: sceneUniforms.uEnv,
          uSize: { value: new THREE.Vector2(screen.texture.image.width, screen.texture.image.height) },
          uPower: { value: 1.5 },
          uMirrorPass: sceneUniforms.uMirrorPass,
        },
        vertexShader: `varying vec2 vUv; varying vec3 vW, vN; void main() { vUv = vec2(uv.x, 1.0 - uv.y); vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: /* glsl */ `
          uniform sampler2D tScreen;
          uniform samplerCube uEnv;
          uniform vec2 uSize;
          uniform float uPower, uMirrorPass;
          varying vec2 vUv;
          varying vec3 vW, vN;
          ${packHdr}
          void main() {
            vec3 v = normalize(vW - cameraPosition), n = normalize(vN);
            // Close up, the picture falls apart into pixels, and those into a
            // red, a green and a blue stripe each.
            vec2 px = vUv * uSize;
            float footprint = max(length(dFdx(px)), length(dFdy(px)));
            float close = smoothstep(0.26, 0.10, footprint);
            vec3 c = texture2D(tScreen, mix(px, floor(px) + 0.5, close) / uSize).rgb;
            c = c * c * 0.35 + c * 0.65;
            if (close > 0.0) {
              vec2 f = fract(px);
              float soft = max(0.02, footprint * 0.7);
              vec3 stripe = smoothstep(0.137 + soft, 0.137 - soft, abs(f.x - vec3(1.0, 3.0, 5.0) / 6.0));
              stripe *= smoothstep(0.455 + soft, 0.455 - soft, abs(f.y - 0.5));
              c = mix(c, c * stripe * 3.9, close);
            }
            float face = abs(dot(v, n));
            vec3 r = textureLod(uEnv, reflect(v, n), 4.0).rgb * (0.03 + 0.9 * pow(1.0 - face, 5.0));
            c = c * uPower * mix(0.55, 1.0, face) + r;
            gl_FragColor = uMirrorPass > 0.5 ? vec4(c, vW.y) : vec4(packHdr(c), 1.0);
          }
        `,
      })
      mesh.layers.enable(MIRROR_LAYER)
      this.panels[name] = mesh
      this.group.add(mesh)
    })
  }

  addChair() {
    const { chair, manifest, textures } = this.world
    // Texture repeats are stored as uv / 64 + 0.5 (see export.py).
    const tiled = (map) => {
      const own = map.clone()
      own.repeat.set(64, 64)
      own.offset.set(-32, -32)
      return own
    }
    const make = (map, scale) =>
      surfaceMaterial({ normalMap: map && tiled(map), normalScale: new THREE.Vector2(scale, -scale) })
    const materials = {
      solid: make(null, 1),
      leather: make(textures['leather-n'], 0.55),
      suede: make(textures['suede-n'], 0.45),
    }
    // The packed maps keep only x and y; three rebuilds z for tangent maps.
    ;[materials.leather, materials.suede].forEach((material) => {
      const patch = material.onBeforeCompile
      material.onBeforeCompile = (shader, renderer) => {
        patch(shader, renderer)
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <normal_fragment_maps>',
          `vec3 mapN = texture2D(normalMap, vNormalMapUv).xyz * 2.0 - 1.0;
           mapN.xy *= normalScale;
           mapN.z = 1.0;
           normal = normalize(tbn * mapN);`,
        )
      }
      material.customProgramCacheKey = () => 'packed-normal'
    })
    const pivots = Object.fromEntries(
      Object.entries(manifest.pivots).map(([k, v]) => [k, new THREE.Matrix4().fromArray(v)]),
    )
    const nodes = {}
    const node = (name) => (nodes[name] ??= Object.assign(new THREE.Group(), { name }))
    chair.updateMatrixWorld(true)
    chair.traverse((source) => {
      if (!source.isMesh) return
      const [part, bucket] = source.name.split('|')
      const mesh = new THREE.Mesh(source.geometry, materials[bucket] ?? materials.solid)
      mesh.applyMatrix4(source.matrixWorld)
      mesh.castShadow = mesh.receiveShadow = true
      mesh.layers.enable(MIRROR_LAYER)
      node(part).add(mesh)
    })
    // Pivots were exported at the parked spot; make them chair-relative.
    const origin = new THREE.Matrix4().makeTranslation(-CHAIR.x, 0, -CHAIR.parkedZ)
    Object.entries(nodes).forEach(([name, group]) => {
      const m = origin.clone().multiply(pivots[name] ?? new THREE.Matrix4())
      m.decompose(group.position, group.quaternion, group.scale)
      group.userData.rest = group.quaternion.clone()
    })
    this.chair = new THREE.Group()
    this.chair.name = 'chair'
    const { chairBase, chairSeat, chairBack } = nodes
    this.chair.add(chairBase, chairSeat)
    // The backrest tilts with the seat.
    chairSeat.updateMatrix()
    chairBack.applyMatrix4(chairSeat.matrix.clone().invert())
    chairBack.userData.rest = chairBack.quaternion.clone()
    chairSeat.add(chairBack)
    this.casters = [0, 1, 2, 3, 4].map((i) => nodes[`caster${i}`])
    this.casters.forEach((caster) => chairBase.add(caster))
    this.chairParts = { chairBase, chairSeat, chairBack }
    this.group.add(this.chair)
  }

  addLights() {
    // Real lights only touch the character and chair (the room is baked), and
    // sit exactly where Blender had them.
    const spot = (color, watts, from, to, angle, penumbra) => {
      const s = new THREE.SpotLight(color, watts * SPOT_WATTS, 0, angle, penumbra, 2)
      s.position.set(...from)
      s.target.position.set(...to)
      s.layers.enable(MIRROR_LAYER)
      s.userData.base = s.intensity
      this.group.add(s, s.target)
      return s
    }
    this.lights = {
      key: spot('#ffe9d2', 185, [-1.9, 2.75, 2.9], [0, 0.85, 0.1], 0.46, 0.9),
      lamp: spot('#ffb877', 34, [0.178, 1.42, -1.311], [0.42, 0.76, -1.22], 1.05, 0.7),
      monitor: spot('#b4ccff', 6.5, [0.78, 1.12, -1.34], [0.78, 1.1, 0], 1.45, 1),
      rim: spot('#ff4a63', 40, [-0.34, 2.12, -1.5], [0.1, 1.1, 0.6], 1.2, 1),
      // Soft front light, as a photographer would add for a face. Well below the
      // key light: equal light from two sides leaves no shape on him.
      fill: spot('#ffe1c8', 76, [0.9, 2.0, 3.6], [0.1, 1.45, -0.1], 0.42, 1),
      sky: spot('#93a0ff', 36, [-1.8, 1.8, -1.55], [-0.4, 1.0, 0.8], 1.2, 1),
    }
    const { key } = this.lights
    key.castShadow = true
    key.shadow.mapSize.set(1024, 1024)
    key.shadow.camera.near = 1
    key.shadow.camera.far = 6.5
    key.shadow.bias = -0.0004
    key.shadow.normalBias = 0.012
    key.shadow.radius = 3
  }

  // What the room looks like from its middle: reflections for everything in it.
  light(renderer) {
    this.cube ??= lightCube()
    unpackLight(renderer, this.world.textures['room-light'], KNEE.room, this.cube)
    sceneUniforms.uEnv.value = this.cube.texture
  }

  // Keys: `index` presses a cap; it springs back on its own.
  press(index, hold = 0.09) {
    if (index >= 0 && index < 88) this.keyHeld[index] = hold
  }

  wakeConsole() {
    this.consoleAt = this.time
  }

  strikeLightning() {
    // Two or three uneven flickers, never faster than three a second.
    this.storm.queue = [
      [0.0, 1.0],
      [0.09, 0.25],
      [0.42, 0.75],
      [0.55, 0.0],
    ].map(([t, v]) => [this.time + t, v])
    this.storm.next = this.time + 16 + Math.random() * 22
    this.rain.strike()
  }

  update(delta, { seated = 0, keyLevel = 1, feet, calm = false, talk = false } = {}) {
    const dt = Math.min(delta, 0.05)
    this.time += dt
    if (!calm) this.typist.update(dt)
    this.screens.screenMain.update(dt)
    if (talk && !calm) this.screens.screenSide.update(dt)
    const t = this.time
    const { parts, glowLevels, glows } = this.room
    const { q, v, e } = this.scratch

    // ---- switches: bulbs warm up, gas tubes stutter on
    ;['lamp', 'neon', 'pc'].forEach((name) => {
      this.power[name] = damp(this.power[name], this.on[name] ? 1 : 0, name === 'lamp' ? 9 : 14, dt)
    })
    const hum = calm ? 1 : 0.97 + 0.03 * Math.sin(t * 61) * Math.sin(t * 7.3)
    const starting = this.on.neon && this.power.neon < 0.92 ? (Math.sin(t * 34) > 0.2 ? 1 : 0.35) : 1
    const neon = this.power.neon * hum * starting
    const breathe = calm ? 1 : 0.88 + 0.12 * Math.sin(t * 0.9)
    const flame = calm ? 1 : 0.9 + 0.1 * Math.sin(t * 9.1) * Math.sin(t * 5.7)

    // ---- weather
    const { storm } = this
    if (!calm && t > storm.next) this.strikeLightning()
    while (storm.queue.length && t >= storm.queue[0][0]) storm.goal = storm.queue.shift()[1]
    storm.level = damp(storm.level, storm.goal ?? 0, 24, dt)
    this.rain.flash = storm.level

    light.lamp.level = this.power.lamp * MIX.lamp
    light.neon.level = neon * MIX.neon
    light.decor.level = breathe * MIX.decor
    light.pc.level = this.power.pc * MIX.pc
    light.monitor.level = MIX.monitor
    light.key.level = keyLevel
    light.lightning.level = storm.level * MIX.lightning
    light.base.level = MIX.base
    sceneUniforms.uEnvGain.value = 0.68 + 0.17 * this.power.lamp + 0.1 * neon + 0.05 * this.power.pc
    studioLights.sync(t)
    // Woken, the console breathes three times and its controller shakes.
    const awake = t - this.consoleAt
    const pulse = awake < 3.6 ? Math.sin((awake / 1.2) * Math.PI) ** 2 * (1 - awake / 4.5) : 0
    const level = {
      base: 0.9 * flame,
      decor: breathe,
      lamp: this.power.lamp,
      monitor: 1,
      neon,
      pc: this.power.pc,
      console: 1 + pulse * 3,
    }
    glows.forEach((name, i) => {
      glowLevels.value[i] = level[name] ?? 1
    })
    const { lights } = this
    lights.key.intensity = lights.key.userData.base * keyLevel
    lights.lamp.intensity = lights.lamp.userData.base * this.power.lamp
    lights.monitor.intensity = lights.monitor.userData.base * light.monitor.level
    lights.rim.intensity = lights.rim.userData.base * neon
    lights.sky.intensity = lights.sky.userData.base * (1 + storm.level * 9)

    // ---- fans, clock, cradle
    this.fanSpeed = damp(this.fanSpeed, this.on.pc && !calm ? 1 : 0, 0.9, dt)
    this.fanAngle = (this.fanAngle ?? 0) + dt * 14 * this.fanSpeed
    Object.keys(parts).forEach((name) => {
      if (!name.startsWith('fan')) return
      q.setFromAxisAngle(Z, name[3] === 'G' ? this.fanAngle * 1.3 : -this.fanAngle)
      posePart(parts[name], v.set(0, 0, 0), q, ONE)
    })
    if (!this.clockAt || t - this.clockAt > 20) {
      this.clockAt = t
      const [h, m, s] = clockFormat.format(new Date()).split(':').map(Number)
      this.clockBase = h * 3600 + m * 60 + s - t
    }
    const now = this.clockBase + t
    const tick = Math.floor(now) + Math.min(1, (now % 1) * 7) - 1
    const turn = { clockH: now / 43200, clockM: now / 3600, clockS: tick / 60 }
    // The source model shows 10:10:28; rotate from there.
    const rest = { clockH: 10 / 12 + 10 / 720, clockM: 10 / 60, clockS: 28.5 / 60 }
    Object.keys(turn).forEach((name) => {
      q.setFromAxisAngle(Z, -(turn[name] - rest[name]) * Math.PI * 2)
      posePart(parts[name], v.set(0, 0, 0), q, ONE)
    })
    this.cradle.step(dt)
    this.cradle.angle.forEach((angle, i) => {
      q.setFromAxisAngle(Z, angle)
      posePart(parts[`ball${i}`], v.set(0, 0, 0), q, ONE)
    })

    // ---- little things on the desk
    const squash = this.duck.squash.step(dt)
    const hop = Math.max(0, this.duck.hop.step(dt))
    posePart(
      parts.duck,
      v.set(0, hop * 0.05, 0),
      q.setFromAxisAngle(UP, squash * 0.9),
      (this.scratch.s1 ??= new THREE.Vector3()),
    )
    this.scratch.s1.set(1 + squash * 0.35, 1 - squash * 0.5, 1 + squash * 0.35)
    const sway = this.mug.step(dt)
    posePart(parts.mug, v.set(0, 0, 0), q.setFromEuler(e.set(sway * 0.05, 0, sway * 0.09)), ONE)
    const swing = this.guitar.step(dt)
    posePart(parts.guitar, v.set(0, 0, 0), q.setFromEuler(e.set(Math.abs(swing) * 0.02, 0, swing * 0.05)), ONE)
    const shake = awake < 0.9 ? (1 - awake / 0.9) ** 0.5 : 0
    posePart(
      parts.pad,
      v.set(Math.sin(t * 131) * 0.0011 * shake, Math.abs(Math.sin(t * 97)) * 0.0012 * shake, 0),
      q.setFromEuler(e.set(0, Math.sin(t * 113) * 0.012 * shake, 0)),
      ONE,
    )
    for (let i = 0; i < 88; i++) {
      const held = (this.keyHeld[i] = Math.max(0, this.keyHeld[i] - dt))
      this.keyPress[i] += ((held > 0 ? 1 : 0) - this.keyPress[i]) * Math.min(1, dt * (held > 0 ? 60 : 26))
      sceneUniforms.uKeys.value[i >> 2].setComponent(i & 3, this.keyPress[i])
    }

    this.updateChair(dt, seated)
    this.updateContacts(feet)
  }

  updateChair(dt, seated) {
    const m = this.chairMotion
    const vz = (rig.chairZ - m.lastZ) / Math.max(dt, 1e-3)
    const spin = (rig.chairYaw - m.lastYaw) / Math.max(dt, 1e-3)
    m.lastZ = rig.chairZ
    m.lastYaw = rig.chairYaw
    this.chair.position.set(rig.chairX, 0, rig.chairZ)
    const { chairSeat, chairBack, chairBase } = this.chairParts
    // Gas spring sinks under his weight; the back gives when he leans.
    m.bob.target = -0.018 * seated
    chairSeat.position.y = m.bob.step(dt)
    chairSeat.rotation.y = rig.chairYaw
    m.tilt.target = -0.035 * seated - THREE.MathUtils.clamp(vz * 0.05, -0.05, 0.05) - (rig.lean ?? 0)
    this.scratch.q.setFromAxisAngle(this.scratch.v.set(1, 0, 0), m.tilt.step(dt))
    chairBack.quaternion.copy(chairBack.userData.rest).multiply(this.scratch.q)
    // The star base drags a little behind a swivel.
    chairBase.rotation.y = damp(chairBase.rotation.y, rig.chairYaw * 0.12, 3, dt)
    // Casters trail behind the direction of travel.
    this.casters.forEach((caster, i) => {
      const speed = Math.abs(vz) + Math.abs(spin) * 0.02
      if (speed > 0.02) {
        const heading = (vz > 0 ? 0 : Math.PI) - chairBase.rotation.y + Math.sin(i * 2.1) * 0.25
        let d = (heading - m.casters[i]) % (Math.PI * 2)
        if (d > Math.PI) d -= Math.PI * 2
        if (d < -Math.PI) d += Math.PI * 2
        m.casters[i] += d * Math.min(1, dt * speed * 14)
      }
      caster.rotation.set(0, m.casters[i] + i * 1.2, 0)
    })
  }

  updateContacts(feet) {
    const list = sceneUniforms.uOccluder.value
    const { v } = this.scratch
    this.casters.forEach((caster, i) => {
      caster.getWorldPosition(v)
      list[i].set(v.x, 0.03, v.z, 0.034)
    })
    list[5].set(rig.chairX, 0.1, rig.chairZ, 0.07)
    list[6].set(rig.chairX, 0.45, rig.chairZ, 0.2)
    for (let i = 7; i < OCCLUDERS; i++) {
      const foot = feet?.[i - 7]
      if (foot) list[i].set(foot.x, foot.y + 0.03, foot.z, 0.075)
      else list[i].set(0, -10, 0, 0)
    }
  }

  // Hands the key light's shadow map to the baked surfaces.
  shareShadow() {
    const { shadow } = this.lights.key
    if (!shadow.map?.depthTexture) return
    sceneUniforms.uShadowMap.value = shadow.map.depthTexture
    sceneUniforms.uShadowMatrix.value = shadow.matrix
    sceneUniforms.uShadowOn.value = 1
  }

  dispose() {
    this.rain.dispose()
    this.cube?.dispose()
    this.group.traverse((object) => {
      if (object.isMesh) {
        object.geometry.dispose()
        ;[object.material].flat().forEach((material) => material.dispose())
      }
    })
  }
}
