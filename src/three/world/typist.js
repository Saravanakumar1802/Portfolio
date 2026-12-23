import { KEY_CODES } from './keyCodes'

// Decides what is typed and when. The editor on the monitor, the key caps and
// the character's fingers all follow this one schedule, so a letter appears
// exactly when its key goes down under the right finger.
export class Typist {
  constructor(files) {
    this.files = files
    this.file = 0
    this.count = 0
    this.wait = 0.8
    this.gulp = 0
    this.running = false
    this.listeners = new Set()
  }

  get text() {
    return this.files[this.file].text
  }

  // The next key and how long until it is struck, so hands can travel early.
  get next() {
    const char = this.gulp ? undefined : this.text[this.count]
    return char === undefined ? null : { ...(KEY_CODES[char] ?? KEY_CODES[' ']), in: this.wait }
  }

  finish() {
    this.count = this.text.length
    this.wait = 1e9
  }

  // The editor suggests the rest of the file, as they do these days. One Tab
  // takes it, and the code arrives in a few quick gulps.
  accept() {
    const left = this.text.length - this.count
    if (!this.running || this.gulp || left < 20) return
    this.gulp = Math.ceil(left / 12)
    this.wait = 0.1
    this.listeners.forEach((listener) => listener(KEY_CODES['\t'], '\t'))
  }

  update(dt) {
    if (!this.running) return
    this.wait -= dt
    while (this.wait <= 0) {
      if (this.count >= this.text.length) {
        this.file = (this.file + 1) % this.files.length
        this.count = 0
        this.gulp = 0
        this.wait += 0.9
        return
      }
      if (this.gulp) {
        this.count = Math.min(this.text.length, this.count + this.gulp)
        this.wait += this.count < this.text.length ? 0.045 : 3.4
        continue
      }
      const char = this.text[this.count++]
      const key = KEY_CODES[char] ?? KEY_CODES[' ']
      this.listeners.forEach((listener) => listener(key, char))
      this.wait += this.pause(char, this.text[this.count])
    }
  }

  pause(char, next) {
    let t = 0.07 + Math.random() * 0.055
    if (next === undefined) return 3.4
    if (char === '\n') t += next === '\n' ? 0.12 : 0.28 + Math.random() * 0.35
    if (char === ' ' && next === ' ') return 0.035 // indentation
    if ('({['.includes(char) || next === '/') t += 0.12
    if (Math.random() < 0.018) t += 0.5 + Math.random() * 0.7 // a thought
    return t
  }
}
