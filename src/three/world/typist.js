import { KEY_CODES } from './keyCodes'

const AHEAD = 10 // strokes known in advance

// Decides what is typed and when. The editor on the monitor, the key caps and
// the character's fingers all follow this one schedule, so a letter appears
// exactly when its key goes down under the right finger. The next strokes are
// planned ahead of time: fingers have to set off before the key is due.
export class Typist {
  constructor(files) {
    this.files = files
    this.file = 0
    this.count = 0
    this.clock = 0
    this.plan = [] // { key, at, hold, count? } in order of time
    this.planned = 0 // characters of the text already in the plan
    this.due = 0.8 // when the character after those is struck
    this.gulp = 0
    this.wait = 0
    this.running = false
    this.listeners = new Set()
  }

  get text() {
    return this.files[this.file].text
  }

  finish() {
    this.count = this.planned = this.text.length
    this.plan = []
    this.due = Infinity
  }

  // Nothing is struck for the next `seconds`: the hands are not there yet.
  rest(seconds) {
    const first = this.plan[0]?.at ?? this.due
    const shift = Math.max(0, this.clock + seconds - first)
    this.plan.forEach((stroke) => (stroke.at += shift))
    this.due += shift
  }

  // The editor suggests the rest of the file, as they do these days. One Tab
  // takes it, and the code arrives in a few quick gulps.
  accept() {
    const left = this.text.length - this.count
    if (!this.running || this.gulp || left < 20) return
    this.gulp = Math.ceil(left / 12)
    this.plan = [{ key: KEY_CODES['\t'], at: this.clock + 0.2, hold: 0.09 }]
    this.wait = 0.3
  }

  // Fills the plan up with the coming characters.
  look() {
    while (this.plan.length < AHEAD && this.planned < this.text.length) {
      const char = this.text[this.planned++]
      // The editor indents a new line by itself.
      if (char === '\n') while (this.text[this.planned] === ' ') this.planned++
      const key = KEY_CODES[char] ?? KEY_CODES[' ']
      const next = this.text[this.planned]
      const after = next && (KEY_CODES[next] ?? KEY_CODES[' '])
      if (key.shift) {
        const hand = key.hand === 'L' ? 'R' : 'L'
        // The little finger may still be on its way back from another key.
        const last = this.plan.at(-1)
        const busy = last && last.key.hand === hand && last.key.finger === 4
        this.due += busy ? 0.16 : 0.08
        this.plan.push({ key: { label: 'Shift', hand, finger: 4 }, at: this.due - 0.06, hold: 0.12 })
      }
      const gap = this.pause(char, next, key, after)
      this.plan.push({ key, at: this.due, hold: Math.min(0.075, gap * 0.55), count: this.planned })
      this.due += gap
    }
  }

  update(dt) {
    if (!this.running) return
    this.clock += dt
    if (!this.gulp) this.look()
    while (this.plan.length && this.plan[0].at <= this.clock) {
      const stroke = this.plan.shift()
      this.count = stroke.count ?? this.count
      this.listeners.forEach((listener) => listener(stroke))
    }
    if (this.gulp) {
      this.wait -= dt
      while (this.wait <= 0 && this.count < this.text.length) {
        this.count = Math.min(this.text.length, this.count + this.gulp)
        this.wait += 0.045
      }
      if (this.count < this.text.length) return
      this.gulp = 0
      this.planned = this.count
      this.due = this.clock + 3.4
    }
    // All of it is on the screen. A moment to look at the result, then the
    // next file.
    if (this.count >= this.text.length && this.clock >= this.due) {
      this.file = (this.file + 1) % this.files.length
      this.count = this.planned = 0
      this.due = this.clock + 0.9
    }
  }

  // Time from one character to the next. Two keys for the same finger take
  // longer than two for different hands.
  pause(char, next, key, after) {
    if (next === undefined) return 3.4
    let t = 0.1 + Math.random() * 0.05
    if (after.hand === key.hand) t += 0.012 + 0.022 * Math.abs(after.row - key.row)
    if (after.hand === key.hand && after.finger === key.finger) t += after.label === key.label ? 0.03 : 0.07
    if (char === '\n') t += next === '\n' ? 0.12 : 0.28 + Math.random() * 0.35
    if ('({['.includes(char) || next === '/') t += 0.1
    if (Math.random() < 0.018) t += 0.5 + Math.random() * 0.7 // a thought
    return t
  }
}
