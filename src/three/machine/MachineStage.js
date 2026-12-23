import * as THREE from 'three'
import { skillCategories, skills } from '../../data/skills'
import { KNEE, lightCube, unpackLight } from '../world/roomLight'
import { Spring } from '../world/spring'
import { Arcs } from './arcs'
import { createBackdrop } from './backdrop'
import { CHIP_TOP, CPU } from './board'
import { ChipLabels } from './ChipLabels'
import { Currents } from './currents'
import { Fibre } from './fibre'
import {
  RIPPLES,
  boardMaterial,
  glowMaterial,
  machineLights,
  machineUniforms,
  partMaterial,
  printMaterial,
} from './machineMaterials'

// The world inside the computer: a motherboard the size of a city block. It
// lies dark until the visitor arrives with the signal; the current reaches
// the processor and a wave of power switches everything on.

const { light } = machineLights
const damp = THREE.MathUtils.damp
const MIX = { base: 1, decor: 1, lamp: 1, monitor: 1, key: 0.9, neon: 1, pc: 1 }
const WAVE_SPEED = 8.5
const FULL = 16 // wave radius that covers the whole board
const TRAFFIC = 0.55 // how busy the traces are
const RUN_IN = 0.95 // seconds the signal needs from the port to the processor
const RAM_COLORS = ['#7cc4ff', '#ff5a70', '#5ee0a8', '#ffd166'] // one module per branch of work

export class MachineStage {
  constructor({ manifest, routes, scene: model, textures }, room) {
    this.scene = new THREE.Scene()
    this.manifest = manifest
    this.faces = textures['board-light']
    this.routes = routes
    machineLights.setRanges(manifest.range)
    this.levels = { value: new Array(8).fill(1) }
    this.ram = { value: RAM_COLORS.map((c) => new THREE.Vector4(...new THREE.Color(c), 0)) }
    this.parts = {}
    this.solid = new THREE.Group()
    model.updateMatrixWorld(true)
    const lightmaps = ['a', 'b', 'c', 'd'].map((k) => textures[`light-${k}`])
    model.traverse((source) => {
      if (!source.isMesh) return
      const [bucket] = source.name.split('|')
      const material =
        bucket === 'board'
          ? boardMaterial({
              copper: textures.copper,
              gold: textures.gold,
              silk: textures.silk,
              lightmaps,
              size: routes.size,
            })
          : bucket === 'print'
            ? printMaterial(textures.print)
            : bucket === 'glow'
              ? glowMaterial(this.levels, this.ram)
              : partMaterial()
      const mesh = new THREE.Mesh(source.geometry, material)
      mesh.matrixAutoUpdate = false
      mesh.matrix.copy(source.matrixWorld)
      mesh.frustumCulled = false
      mesh.name = bucket
      if (bucket === 'print') mesh.renderOrder = 1
      this.solid.add(mesh)
    })
    const chipParts = skills.map((_, i) => manifest.parts.indexOf(`skill${String(i).padStart(2, '0')}`))
    this.chips = chipParts.map((index) => ({ index, height: new Spring(0, 260, 15), lit: 0, due: Infinity }))
    this.labels = new ChipLabels(skills, skillCategories, routes.slots, chipParts)
    this.currents = new Currents(
      routes.routes,
      skills.map((s) => skillCategories[s.category].color),
    )
    this.arcs = new Arcs()
    this.fibre = new Fibre()
    this.backdrop = createBackdrop(room)
    this.scene.add(
      this.backdrop.group,
      this.solid,
      this.labels.mesh,
      this.currents.mesh,
      this.arcs.mesh,
      this.fibre.mesh,
    )

    this.time = 0
    this.ambient = 0
    this.power = 0 // seconds since the signal entered; 0 while dark
    this.wanted = false
    this.wave = 0
    this.heat = 0
    this.hover = -1
    this.active = -1
    this.group = null // a skill category that is lit as a whole
    this.focus = { gpu: 0, net: 0, ram: -1 }
    this.ripple = 0
    this.nextArc = 0
    this.nextBeat = 6
    this.restAt = 0 // when the last pulse or spark that was set off has faded
    this.cursor = new THREE.Vector3()
    this.matrix = new THREE.Matrix4()
    machineUniforms.uWave.value = 0
  }

  // What the finished board looks like from its middle, for its reflections.
  light(renderer) {
    this.cube ??= lightCube()
    unpackLight(renderer, this.faces, KNEE.board, this.cube)
    machineUniforms.uEnv.value = this.cube.texture
  }

  // The signal arrives (or leaves again): everything else follows from it.
  switchOn(on, instantly = false) {
    if (this.wanted === on && !instantly) return
    this.wanted = on
    this.stir()
    if (on && instantly) {
      this.power = 9
      this.wave = FULL
      this.heat = 1
    } else if (on) {
      this.power = 0.001
      this.currents.fire('in')
    }
  }

  stir() {
    this.restAt = this.time + 3
  }

  // Something the visitor set off is still on its way.
  get lively() {
    return this.time < this.restAt
  }

  fire(name) {
    this.stir()
    this.currents.fire(name)
    if (name === 'gpu') this.focus.gpu = 1
    if (name === 'net') {
      this.focus.net = 1
      this.sent = this.time + 1.05 // reaches the fibre after crossing the board
    }
  }

  // A finger on the board: sparks spread through the copper, and the nearest
  // trace carries the shock to the processor.
  touch(x, z) {
    const ripple = machineUniforms.uRipple.value[(this.ripple = (this.ripple + 1) % RIPPLES)]
    ripple.set(x, z, 0, 1)
    this.stir()
    let best = null
    Object.entries(this.routes.routes).forEach(([name, lines]) =>
      lines.forEach((line, i) =>
        line.forEach((p) => {
          const d = Math.hypot(p[0] - x, p[1] - z)
          if (!best || d < best.d) best = { d, name, i, p }
        }),
      ),
    )
    if (best.d > 1.6) return
    this.arcs.strike([x, 0.05, z], [best.p[0], 0.02, best.p[1]])
    if (best.name === 'chips') this.currents.fireChip(best.i)
    else this.currents.fire(best.name)
  }

  // A skill chip: it dips, lights up and sends its pulse to the processor.
  press(index) {
    this.active = index
    const chip = this.chips[index]
    if (!chip) return
    this.stir()
    chip.height.velocity = -1.5
    chip.lit = 1.35
    this.currents.fireChip(index)
  }

  // Chips light up one after another and report to the processor.
  rollCall(wanted = () => true) {
    let turn = 0
    this.stir()
    this.chips.forEach((chip, i) => {
      if (wanted(skills[i])) chip.due = this.time + turn++ * 0.07
    })
  }

  pick(ray) {
    const t = (CHIP_TOP - ray.origin.y) / ray.direction.y
    if (t <= 0) return -1
    const x = ray.origin.x + ray.direction.x * t
    const z = ray.origin.z + ray.direction.z * t
    const [w, d] = this.routes.chip
    return this.routes.slots.findIndex(([a, b]) => Math.abs(x - a) < w / 2 + 0.04 && Math.abs(z - b) < d / 2 + 0.05)
  }

  setLevels(k) {
    Object.entries(MIX).forEach(([name, value]) => {
      light[name].level = value * k
    })
    light.lightning.level = 0
    machineLights.sync(this.time)
  }

  // `calm` stops everything that moves by itself; touches still answer.
  update(delta, { height = 1080, calm = false, cursor = null } = {}) {
    const dt = Math.min(delta, 0.05)
    this.time += dt
    if (!calm) this.ambient += dt
    const t = this.time
    const { currents, arcs } = this

    // ---- power: signal in → processor wakes → wave of current
    // Paused, the board is simply on: no wave has to run across it.
    if (this.wanted && calm) Object.assign(this, { power: Math.max(this.power, 9), wave: FULL, heat: 1 })
    else if (this.wanted) this.power += dt
    else this.power = 0
    const awake = this.power > RUN_IN
    this.wave = awake
      ? Math.min(FULL, this.wave + dt * WAVE_SPEED * (0.6 + this.wave * 0.12))
      : Math.max(0, this.wave - dt * 40)
    const before = this.heat
    this.heat = damp(this.heat, awake ? 1 : 0, awake ? 5 : 8, dt)
    if (before < 0.02 && this.heat >= 0.02 && !calm) this.nextArc = t
    machineUniforms.uWave.value = this.wave
    const started = this.power - RUN_IN
    const flash = awake ? Math.exp(-started * 2.2) : 0
    const settled = THREE.MathUtils.smoothstep(this.wave, 6, FULL)

    // ---- arcs jump from the regulators while it wakes, then now and then
    if (awake && !calm && t >= this.nextArc) {
      const busy = started < 1.3
      const side = Math.random() < 0.6
      const from = side
        ? [-2.32, 0.34, -2.75 + Math.floor(Math.random() * 7) * 0.62]
        : [-1.75 + Math.floor(Math.random() * 5) * 0.62, 0.34, -2.86]
      const to = side
        ? [CPU[0] - 0.8, 0.3, THREE.MathUtils.clamp(from[2], -1.4, -0.2)]
        : [THREE.MathUtils.clamp(from[0], -1.2, 0), 0.3, CPU[1] - 0.8]
      arcs.strike(from, to)
      this.nextArc = t + (busy ? 0.09 + Math.random() * 0.12 : 2.6 + Math.random() * 5)
    }
    arcs.update(dt, t)

    // ---- heartbeat through the copper
    const pulse = machineUniforms.uPulse.value
    if (settled > 0.9 && t > this.nextBeat && !calm) {
      this.nextBeat = t + 5.4
      this.beat = 0
    }
    this.beat = (this.beat ?? 99) + dt * 4.2
    pulse.set(this.beat, this.beat < 15 ? 0.85 * (1 - this.beat / 15) : 0)

    // ---- traffic on the traces
    const flow = calm ? 0 : settled * TRAFFIC
    currents.flow('in', calm ? 0 : Math.max(flow, this.power > 0 ? 0.8 : 0.12))
    ;['ram', 'power', 'chips', 'pch'].forEach((name) => currents.flow(name, name === 'chips' ? flow * 0.55 : flow))
    this.focus.gpu = damp(this.focus.gpu, 0, 0.7, dt)
    this.focus.net = damp(this.focus.net, 0, 0.45, dt)
    currents.flow('gpu', flow + this.focus.gpu * 0.6)
    currents.flow('net', flow + this.focus.net)
    currents.update(dt, t)
    if (this.sent && t > this.sent) {
      this.sent = 0
      this.fibre.fire()
    }
    this.fibre.update(dt, t, flow + this.focus.net * 0.5)

    // ---- light groups
    const breathe = 0.94 + 0.06 * Math.sin(this.ambient * 1.3)
    light.base.level = MIX.base
    light.decor.level = MIX.decor * breathe
    light.lamp.level = MIX.lamp * (this.heat * breathe + flash * 2.6)
    light.monitor.level = MIX.monitor * (0.75 * breathe + this.focus.gpu * 1.5)
    light.key.level = MIX.key
    light.neon.level = MIX.neon
    light.pc.level = MIX.pc * (0.8 + this.focus.net * 2)
    light.lightning.level = this.wanted ? Math.exp(-this.power * 2.4) * 0.9 : 0
    machineLights.sync(t)
    const level = {
      decor: breathe,
      lamp: 0.05 + this.heat * breathe + flash * 2,
      monitor: 0.7 + this.focus.gpu * 1.6,
      pc: 0.8 + this.focus.net * 2,
      lightning: this.wanted ? 0.4 + Math.exp(-this.power * 2) * 2 : 0.4,
    }
    this.manifest.glows.forEach((name, i) => {
      this.levels.value[i] = level[name] ?? 1
    })
    this.ram.value.forEach((module, i) => {
      module.w = damp(module.w, this.focus.ram === i ? 1 : 0, 4, dt)
    })

    // ---- touch
    machineUniforms.uRipple.value.forEach((ripple) => {
      ripple.z = Math.min(9, ripple.z + dt)
    })
    const c = machineUniforms.uCursor.value
    if (cursor) {
      c.x = damp(c.x, cursor.x, 14, dt)
      c.y = damp(c.y, cursor.z, 14, dt)
    }
    c.z = damp(c.z, cursor && settled > 0.3 ? 1.5 : 0, 5, dt)

    // ---- skill chips
    this.chips.forEach((chip, i) => {
      if (t >= chip.due) {
        chip.due = Infinity
        chip.lit = 1.3
        chip.height.velocity = -0.9
        currents.fireChip(i)
      }
      const on = i === this.active || i === this.hover || skills[i].category === this.group
      chip.height.target = i === this.hover ? 0.045 : i === this.active ? 0.018 : 0
      chip.lit = damp(chip.lit, on ? 1 : 0, on ? 12 : 5, dt)
      this.labels.lit[i] = chip.lit
      const y = Math.max(-0.045, chip.height.step(dt))
      machineUniforms.uPart.value[chip.index]?.copy(this.matrix.makeTranslation(0, y, 0))
    })

    this.backdrop.update(this.ambient, height)
  }

  dispose() {
    this.cube?.dispose()
    this.solid.children.forEach((mesh) => {
      mesh.geometry.dispose()
      mesh.material.dispose()
    })
    ;[this.labels, this.currents, this.arcs, this.fibre, this.backdrop].forEach((part) => part.dispose())
  }
}
