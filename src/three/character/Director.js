import * as THREE from 'three'
import { site } from '../../data/site'
import { frame, studio } from '../../lib/store'
import { CHAIR } from '../layout'
import { bodyShadow } from './avatarMaterials'
import { rig } from './rig'
import { Face } from './Face'
import { Gaze } from './Gaze'
import { Hands } from './Hands'
import { Voice, lineOf } from './Voice'

// Runs the character: plays the recorded take, hands over to the desk loop,
// answers clicks, and layers gaze, face and typing on top. Everything advances
// on the frame clock, so a slow frame slows the scene instead of tearing it.

const damp = THREE.MathUtils.damp
const IDLES = ['think', 'hair']
const HOLD = 1.1 // seconds a line stays readable after its last word
const TALK_EARLY = 0.58
const say = (speech) => studio.set({ speech })
const setPhase = (phase) => studio.get().phase !== phase && studio.set({ phase })
// A line at random, but never the same one twice in a row.
let last = ''
const oneOf = (lines) => {
  const fresh = lines.length > 1 ? lines.filter((line) => line !== last) : lines
  last = fresh[Math.floor(Math.random() * fresh.length)]
  return last
}

export class Director {
  constructor(avatar, { keys, board, typist, onKey }) {
    this.avatar = avatar
    this.typist = typist
    this.face = new Face(avatar)
    this.gaze = new Gaze(avatar.bones)
    this.hands = new Hands(avatar, keys, board)
    this.voice = new Voice()
    this.voice.load(site.greeting)
    this.typing = 0
    this.time = 0
    this.idleIn = 16
    this.attention = 0
    this.target = new THREE.Vector3(0, 1.5, 4)
    this.screen = new THREE.Vector3(0.78, 1.1, -1.38)
    this.scratch = new THREE.Vector3()
    this.feet = [new THREE.Vector3(), new THREE.Vector3()]
    this.head = new THREE.Vector3(0, 1.6, 0)
    this.current = null
    this.cues = []
    this.stop = typist.listeners.add((stroke) => onKey(this.hands.index(stroke.key), stroke.hold))
    Object.entries(avatar.actions).forEach(([name, action]) => {
      if (name === 'work') return
      action.setLoop(THREE.LoopOnce, 1)
      action.clampWhenFinished = true
    })
  }

  play(name, fade = 0.3, at = 0) {
    const next = this.avatar.actions[name]
    const previous = this.current && this.avatar.actions[this.current]
    next.reset()
    next.time = at
    next.setEffectiveWeight(1).play()
    if (previous && previous !== next) {
      if (fade > 0) previous.crossFadeTo(next, fade, false)
      else previous.stop()
    }
    this.current = name
  }

  // Cues fire as the playing clip's time passes them.
  cue(list) {
    this.cues = Object.entries(list)
      .map(([time, run]) => [Number(time), run])
      .sort((x, y) => x[0] - y[0])
  }

  intro() {
    const e = this.avatar.events
    this.typist.running = false
    rig.seated = 0
    this.hush()
    this.avatar.mixer.stopAllAction()
    this.current = null
    this.play('intro', 0)
    this.cue({
      0: () => setPhase('enter'),
      [e.greet]: () => setPhase('greet'),
      [e.wave - 0.15]: () => this.speak(site.greeting[0]),
      // Just before his hands join in, so that he is done when he turns away.
      [e.talk - TALK_EARLY]: () => this.speak(site.greeting[1]),
      [e.leave]: () => setPhase('toChair'),
      [e.sit]: () => {
        rig.seated = 1
      },
      [e.work]: () => this.work(0.35),
    })
  }

  work(fade = 0.35) {
    rig.seated = 1
    setPhase('work')
    this.play('work', fade)
    this.typist.running = true
    this.typist.rest(0.75)
    this.idleIn = 14 + Math.random() * 12
    this.cue({})
  }

  // Straight to the desk: skipped intro, or visitors who prefer no motion.
  settle(still = false) {
    this.hush()
    this.avatar.mixer.stopAllAction()
    this.current = null
    this.work(0)
    this.typing = 1
    if (still) this.typist.finish()
  }

  // The visitor dives in before he has reached the desk.
  get inTheWay() {
    return ['enter', 'greet', 'toChair'].includes(studio.get().phase) && frame.place > 0.055
  }

  speak(text, still) {
    say(text)
    this.voice.say(text, still)
  }

  hush(fade) {
    clearTimeout(this.quiet)
    this.voice.stop(fade)
    say('')
  }

  // The visitor is somewhere else in the computer now.
  leave() {
    if (this.voice.line) this.hush(0.25)
  }

  // Answers a click with one of `lines`. At the desk he turns round for it;
  // with motion switched off (`still`) he only says it.
  greet(lines = site.quips, still = false) {
    const { phase } = studio.get()
    if (still) {
      const line = oneOf(lines)
      this.speak(line, true)
      clearTimeout(this.quiet)
      this.quiet = setTimeout(() => this.hush(), Math.max(4500, lineOf(line).length * 1000 + 900))
      return
    }
    if (phase === 'enter' || phase === 'greet') {
      // He does not interrupt his own welcome: only what fits in before the next
      // part of it.
      const { wave, talk, leave } = this.avatar.events
      const now = this.avatar.actions.intro.time
      const next = [wave - 0.15, talk - TALK_EARLY, leave].find((time) => time > now) ?? 0
      const fitting = lines.filter((line) => now + lineOf(line).length + 0.3 < next)
      if (!this.voice.speaking && fitting.length) this.speak(oneOf(fitting))
      return
    }
    if (phase !== 'work' || this.current === 'break') return
    const line = oneOf(lines)
    this.voice.load([line]) // there by the time he has turned round
    setPhase('break')
    this.typist.running = false
    this.play('break', 0.25)
    const end = this.avatar.actions.break.getClip().duration
    this.cue({
      0.9: () => this.speak(line),
      [end - 0.5]: () => this.hush(),
      [end - 0.05]: () => this.work(0.3),
    })
  }

  update(dt, camera) {
    const { avatar, typist } = this
    this.time += dt
    avatar.animate(dt)
    const action = avatar.actions[this.current]
    while (this.cues.length && action.time >= this.cues[0][0]) this.cues.shift()[1]()
    if (this.voice.line) this.voice.update(dt, this.scratch.copy(this.head).project(camera).x)
    if (this.voice.since > HOLD && !this.voice.still && this.voice.line) this.hush()

    if (this.current === 'work') {
      // Someone leans in to read: he takes the editor's suggestion, so that
      // they dive into a screen full of code.
      if (dt && frame.heroProgress > (frame.busy ? 0.15 : 0.33)) typist.accept()
      this.idleIn -= dt
      const next = typist.plan[0]
      // Take a breather only between thoughts, never mid-word.
      if (this.idleIn < 0 && (!next || next.at - typist.clock > 0.25) && frame.heroProgress < 0.03) {
        const name = IDLES[Math.floor(Math.random() * IDLES.length)]
        typist.running = false
        this.play(name, 0.4)
        this.cue({ [avatar.actions[name].getClip().duration - 0.4]: () => this.work(0.4) })
      }
    }

    // The chair follows the track recorded with the performance.
    const track = avatar.chair.position
    rig.chairX = track.x || CHAIR.x
    rig.chairZ = track.z
    rig.chairYaw = track.y * 10

    avatar.root.updateMatrixWorld(true)

    const { phase } = studio.get()
    const typing = this.current === 'work'
    this.typing = damp(this.typing, typing ? 1 : 0, typing ? 4.5 : 9, dt)
    this.hands.update(dt, THREE.MathUtils.smoothstep(this.typing, 0, 1), this.time, typing ? typist : null)

    // Who or what he attends to.
    const passing =
      THREE.MathUtils.smoothstep(frame.heroProgress, 0.06, 0.13) *
      (1 - THREE.MathUtils.smoothstep(frame.heroProgress, 0.24, 0.31))
    let attention = 0
    let quickness = 1
    if (phase === 'enter') attention = THREE.MathUtils.smoothstep(action.time, 0.9, 2.2) * 0.75
    else if (phase === 'greet') attention = 1
    else if (phase === 'toChair') attention = action.time < avatar.events.leave + 0.5 ? 0.5 : 0
    else if (phase === 'break') attention = action.time < 4.4 || (this.voice.speaking && action.time < 5.1) ? 1 : 0
    else if (typing) attention = passing
    if (attention > 0.02) {
      this.target.copy(camera.position)
      this.target.x += frame.pointer.x * 0.35
      this.target.y += frame.pointer.y * 0.2
    } else this.target.copy(this.screen)
    if (passing > 0) quickness = 0.8
    this.gaze.update(dt, this.target, attention, quickness, this.face.mouth.beat * 0.03)

    const social = phase === 'greet' || phase === 'break' || passing > 0.3
    this.face.update(dt, this.voice, {
      smile: social ? 0.62 : 0.14,
      focus: typing && !passing ? 1 : 0,
      glance: this.gaze.jump,
    })

    avatar.drape.update(dt)

    avatar.bones.L_Toe0.getWorldPosition(this.feet[0])
    avatar.bones.R_Toe0.getWorldPosition(this.feet[1])
    avatar.bones.Head.getWorldPosition(this.head)
    avatar.bones.Spine1.getWorldPosition(this.scratch)
    bodyShadow.uTorso.value.set(this.scratch.x, this.scratch.y + 0.06, this.scratch.z, 0.135)
    // The joint sits at the base of the skull; its up axis points to the crown.
    const e = avatar.bones.Head.matrixWorld.elements
    bodyShadow.uHead.value.set(
      this.head.x + e[0] * 0.1 + e[4] * 0.02,
      this.head.y + e[1] * 0.1 + e[5] * 0.02,
      this.head.z + e[2] * 0.1 + e[6] * 0.02,
      0.096,
    )
    bodyShadow.uFace.value.set(e[4], e[5], e[6]).normalize()
  }

  dispose() {
    clearTimeout(this.quiet)
    this.voice.dispose()
    this.typist.listeners.clear()
  }
}
