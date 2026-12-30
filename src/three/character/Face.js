import * as THREE from 'three'
import { Mouth } from './Mouth'
import { PICTURE } from './Voice'

// Expressions: natural blinks, a mouth that forms the sounds he makes, a smile
// that reaches the eyes.
const damp = THREE.MathUtils.damp
const LIPS = 60 // how fast the lips follow

export class Face {
  constructor(avatar) {
    this.avatar = avatar
    this.values = {}
    this.mouth = new Mouth()
    this.talking = 0
    this.nextBlink = 1.4
    this.blink = -1
    this.double = false
  }

  ease(name, target, speed, dt) {
    this.values[name] = damp(this.values[name] ?? 0, target, speed, dt)
    this.avatar.shape(name, this.values[name])
  }

  // `voice`: what he is saying and how far he has got (Voice.js).
  update(dt, voice, { smile = 0.12, focus = 0, glance = 0 }) {
    // Blink every few seconds, and nearly always on a large glance.
    this.nextBlink -= dt
    if (this.blink < 0 && (this.nextBlink <= 0 || (glance > 0.35 && Math.random() < 0.7))) {
      this.blink = 0
      this.double = Math.random() < 0.14
      this.nextBlink = 2.2 + Math.random() * 3.6
    }
    let lid = 0
    if (this.blink >= 0) {
      this.blink += dt
      // Down fast, up slower.
      lid = this.blink < 0.07 ? this.blink / 0.07 : Math.max(0, 1 - (this.blink - 0.07) / 0.15)
      if (this.blink > 0.22) {
        this.blink = this.double ? 0 : -1
        this.double = false
      }
    }
    const squint = smile * 0.16 + focus * 0.1
    this.avatar.shape('blinkL', Math.min(1, lid + squint))
    this.avatar.shape('blinkR', Math.min(1, lid + squint * 0.95))

    // Speech. The notes already carry the movement; the easing only softens the
    // moment a line breaks off, and is made up for by looking a little ahead.
    const speaking = voice.speaking
    const ahead = 1 / LIPS
    const { smile: spread = 0, ...shapes } = this.mouth.update(
      speaking ? voice.line : null,
      voice.time + PICTURE + ahead,
    )
    Object.entries(shapes).forEach(([name, value]) => this.ease(name, value, speaking ? LIPS : 16, dt))
    this.talking = damp(this.talking, speaking ? 1 : 0, 9, dt)
    const { talking } = this
    const { beat } = this.mouth
    this.ease('smile', smile * (1 - talking * 0.45) + spread, 9, dt)
    this.ease('cheek', smile * 0.65, 5, dt)
    this.ease('browInner', talking * 0.1 + beat * 0.16 + (glance > 0.35 ? 0.15 : 0), 9, dt)
    this.ease('browUp', talking * 0.08 + beat * 0.3 + smile * 0.12, 9, dt)
    this.ease('browDown', focus * 0.28, 3, dt)
  }
}
