import * as THREE from 'three'

// Expressions: natural blinks, mouth shapes read off the words he is saying,
// a smile that reaches the eyes.
const VISEMES = {
  a: 'aa',
  i: 'E',
  e: 'E',
  y: 'E',
  o: 'O',
  u: 'O',
  w: 'O',
  p: 'PP',
  b: 'PP',
  m: 'PP',
  f: 'FF',
  v: 'FF',
}
const STRENGTH = { aa: 0.5, E: 0.55, O: 0.55, PP: 0.85, FF: 0.5 }
const RATE = 13 // letters per second, a relaxed speaking pace
const damp = THREE.MathUtils.damp

export class Face {
  constructor(avatar) {
    this.avatar = avatar
    this.values = {}
    this.words = ''
    this.at = 0
    this.nextBlink = 1.4
    this.blink = -1
    this.double = false
  }

  say(text) {
    this.words = text.toLowerCase().replace(/[^\p{L}\s,.!?·—]/gu, '')
    this.at = 0
  }

  get speaking() {
    return this.at < this.words.length / RATE
  }

  ease(name, target, speed, dt) {
    this.values[name] = damp(this.values[name] ?? 0, target, speed, dt)
    this.avatar.shape(name, this.values[name])
  }

  update(dt, { smile = 0.12, focus = 0, glance = 0 }) {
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

    // Speech.
    const shapes = { aa: 0, E: 0, O: 0, PP: 0, FF: 0 }
    let open = 0
    if (this.speaking) {
      this.at += dt
      const letter = this.words[Math.floor(this.at * RATE)] ?? ' '
      const viseme = VISEMES[letter]
      if (viseme) shapes[viseme] = STRENGTH[viseme]
      open = /[\s,.!?·—]/.test(letter) ? 0 : viseme === 'PP' ? 0 : 0.2
    }
    // Between lines the lips rest on each other.
    if (!this.speaking) shapes.PP = 0.55
    Object.entries(shapes).forEach(([name, value]) => this.ease(name, value, 20, dt))
    this.ease('jaw', open, 18, dt)
    const talking = this.speaking ? 1 : 0
    this.ease('smile', smile * (1 - talking * 0.35), 5, dt)
    this.ease('cheek', smile * 0.65, 5, dt)
    this.ease('browInner', talking * 0.16 + (glance > 0.35 ? 0.15 : 0), 6, dt)
    this.ease('browUp', talking * (0.12 + 0.12 * Math.sin(this.at * 3.1)) + smile * 0.12, 6, dt)
    this.ease('browDown', focus * 0.28, 3, dt)
  }
}
