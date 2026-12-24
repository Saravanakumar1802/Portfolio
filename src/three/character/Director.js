import * as THREE from 'three'
import { site } from '../../data/site'
import { frame, studio } from '../../lib/store'
import { CHAIR } from '../layout'
import { bodyShadow } from './avatarMaterials'
import { rig } from './rig'
import { Face } from './Face'
import { Gaze } from './Gaze'
import { Hands } from './Hands'

// Runs the character: plays the recorded take, hands over to the desk loop,
// answers clicks, and layers gaze, face and typing on top. Everything advances
// on the frame clock, so a slow frame slows the scene instead of tearing it.

const damp = THREE.MathUtils.damp
const IDLES = ['think', 'hair']
const say = (speech) => studio.set({ speech })
const setPhase = (phase) => studio.get().phase !== phase && studio.set({ phase })
// A line at random, but never the same one twice in a row.
let last = ''
const oneOf = (lines) => {
  const fresh = lines.filter((line) => line !== last)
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
    say('')
    this.avatar.mixer.stopAllAction()
    this.current = null
    this.play('intro', 0)
    this.cue({
      0: () => setPhase('enter'),
      [e.greet]: () => setPhase('greet'),
      [e.wave - 0.15]: () => this.speak(site.greeting[0]),
      [e.talk - 0.1]: () => this.speak(site.greeting[1]),
      [e.hush]: () => say(''),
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
    say('')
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

  speak(text) {
    say(text)
    this.face.say(text)
  }

  // Answers a click with one of `lines`. At the desk he turns round for it;
  // with motion switched off (`still`) he only says it.
  greet(lines = site.quips, still = false) {
    const { phase } = studio.get()
    if (still) {
      say(oneOf(lines))
      clearTimeout(this.hush)
      this.hush = setTimeout(() => say(''), 4500)
      return
    }
    if (phase === 'enter' || phase === 'greet') {
      this.speak(oneOf(lines))
      return
    }
    if (phase !== 'work' || this.current === 'break') return
    setPhase('break')
    this.typist.running = false
    this.play('break', 0.25)
    const end = this.avatar.actions.break.getClip().duration
    this.cue({
      0.9: () => this.speak(oneOf(lines)),
      [end - 2.1]: () => say(''),
      [end - 0.05]: () => this.work(0.3),
    })
  }

  update(dt, camera) {
    const { avatar, typist } = this
    this.time += dt
    avatar.animate(dt)
    const action = avatar.actions[this.current]
    while (this.cues.length && action.time >= this.cues[0][0]) this.cues.shift()[1]()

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
    else if (phase === 'break') attention = action.time < 4.4 ? 1 : 0
    else if (typing) attention = passing
    if (attention > 0.02) {
      this.target.copy(camera.position)
      this.target.x += frame.pointer.x * 0.35
      this.target.y += frame.pointer.y * 0.2
    } else this.target.copy(this.screen)
    if (passing > 0) quickness = 0.8
    this.gaze.update(dt, this.target, attention, quickness)

    const social = phase === 'greet' || phase === 'break' || passing > 0.3
    this.face.update(dt, { smile: social ? 0.62 : 0.14, focus: typing && !passing ? 1 : 0, glance: this.gaze.jump })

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
  }

  dispose() {
    clearTimeout(this.hush)
    this.typist.listeners.clear()
  }
}
