import { audible, sound, unlock } from '../../lib/sound'
import { frame, studio } from '../../lib/store'
import notes from '../../assets/voice/voice.json'

// His voice. scripts/voice/speak.py recorded every line and wrote down when each
// sound and word is heard; lips and speech bubble read those notes at `time`.
//
// While a recording plays, `time` follows what leaves the loudspeaker, so the
// picture can neither run ahead nor fall behind. With the sound off the same
// notes run on the frame clock: he mouths the line. Sound switched on in the
// middle of a line comes in at the next word.

const files = import.meta.glob('../../assets/voice/*.mp3', { query: '?url', import: 'default', eager: true })
const url = (id) => files[`../../assets/voice/${id}.mp3`]
const { min, max, abs } = Math
// A drawn frame needs about this long to reach the screen.
export const PICTURE = 0.02
const START = 0.03
const WET = 0.09 // how much of the room one hears around him

// A line nobody recorded yet: he mouths it letter by letter.
function guess(text) {
  const words = []
  const sounds = []
  let at = 0.05
  text.split(' ').forEach((word) => {
    const start = at
    Array.from(word.toLowerCase()).forEach((letter) => {
      if (!/[a-z]/.test(letter)) return
      sounds.push([letter, at, (at += 0.075), 0.85, 0])
    })
    words.push([start, at])
    if (/[,.!?:·—]$/.test(word)) sounds.push(['_', at, (at += 0.22), 0, 0])
  })
  return { length: at + 0.1, words, sounds }
}

export const lineOf = (text) => ({ text, ...(notes[text] ?? guess(text)) })

async function fetchClip(id) {
  const response = await fetch(url(id), { priority: 'low' })
  if (!response.ok) throw new Error(`${id}: ${response.status}`)
  return new OfflineAudioContext(1, 1, 48000).decodeAudioData(await response.arrayBuffer())
}

// First moment louder than a tenth of the loudest. MP3 puts a little silence in
// front, and not every browser takes it off again; the notes know where the
// first sound belongs (same rule in speak.py).
function onset(buffer) {
  const wave = buffer.getChannelData(0)
  let top = 0
  for (let i = 0; i < wave.length; i++) top = max(top, abs(wave[i]))
  return wave.findIndex((v) => abs(v) > top * 0.1) / buffer.sampleRate
}

// The studio around him: a short, soft echo from walls full of books and foam.
function room(context) {
  const length = Math.round(context.sampleRate * 0.32)
  const echo = context.createBuffer(2, length, context.sampleRate)
  for (let side = 0; side < 2; side++) {
    const wave = echo.getChannelData(side)
    let soft = 0
    for (let i = 0; i < length; i++) {
      soft += (Math.random() * 2 - 1 - soft) * 0.35
      wave[i] = soft * Math.exp((-6.5 * i) / length) * min(1, i / (context.sampleRate * 0.004))
    }
  }
  return echo
}

export class Voice {
  constructor() {
    this.clips = new Map()
    this.requests = new Map()
    this.line = null
    this.time = 0
    this.latency = 0
  }

  // Downloads and unpacks recordings, so that they start on the dot.
  async load(texts) {
    if (!window.OfflineAudioContext) return
    await Promise.all(
      texts.map(async (text) => {
        const id = notes[text]?.id
        if (import.meta.env.DEV && !id) console.warn(`No recording of “${text}” (scripts/voice)`)
        if (!id || this.clips.has(id)) return
        try {
          this.requests.set(id, this.requests.get(id) ?? fetchClip(id))
          const buffer = await this.requests.get(id)
          this.clips.set(id, { buffer, late: onset(buffer) - notes[text].onset })
        } catch {
          this.requests.delete(id) // he mouths it, and it is fetched again next time
        }
      }),
    )
  }

  // `still`: nothing on screen moves by the visitor's own wish. Then one only
  // hears him, and the bubble shows the whole line at once.
  say(text, still = false) {
    this.stop()
    const line = lineOf(text)
    this.line = line
    this.still = still
    this.time = 0
    const loaded = this.load([text])
    if (still) {
      // No frames to wait on, so he starts when recording and sound are there.
      Promise.all([loaded, studio.get().sound && unlock()]).then(() => this.line === line && this.play())
      this.share()
      return
    }
    if (audible()) {
      // Lips wait for the loudspeaker.
      this.latency = this.delay()
      this.time = -START - this.latency
    }
    this.play()
    this.share()
  }

  delay() {
    const { context } = sound()
    const { outputLatency, baseLatency } = context
    return min(0.5, outputLatency || baseLatency || 0)
  }

  get speaking() {
    return Boolean(this.line) && this.time < this.line.length
  }

  // Seconds since he finished, negative while he speaks.
  get since() {
    return this.line ? this.time - this.line.length : Infinity
  }

  // From the top, or from the next word if he has begun already.
  play() {
    const clip = this.line && this.clips.get(this.line.id)
    if (!clip || !audible()) return
    const { context, output } = sound()
    const soon = this.time + this.latency + 0.012
    const from = this.time <= 0 ? 0 : this.line.words.find(([start]) => start > soon)?.[0]
    if (from === undefined) return
    const now = context.currentTime
    const at = max(now + 0.005, now + from - this.time - this.latency)
    const source = new AudioBufferSourceNode(context, { buffer: clip.buffer })
    const level = new GainNode(context, { gain: from ? 0 : 1 })
    if (from) level.gain.setValueAtTime(0, at).linearRampToValueAtTime(1, at + 0.02)
    this.side ??= new StereoPannerNode(context)
    if (!this.echo) {
      this.echo = new ConvolverNode(context, { buffer: room(context) })
      this.side.connect(output)
      this.side
        .connect(this.echo)
        .connect(new GainNode(context, { gain: WET }))
        .connect(output)
    }
    source.connect(level).connect(this.side)
    source.start(at, max(0, from + clip.late))
    source.onended = () => level.disconnect()
    this.playing = { source, level, zero: at - from }
    frame.heard = true
  }

  // `side` is where he is in the picture, -1 left … 1 right.
  update(dt, side = 0) {
    if (!this.line || this.still) return
    if (dt === 0) {
      // Everything stands still, so he pauses too.
      this.silence()
      return
    }
    // Should the picture stop coming (a dialog opens), he does not talk on.
    clearTimeout(this.watch)
    if (this.speaking) this.watch = setTimeout(() => this.silence(), 600)
    this.time += dt
    if (this.playing) {
      const { context } = sound()
      this.latency += (this.delay() - this.latency) * min(1, dt * 4)
      const heard = context.currentTime - this.latency - this.playing.zero
      const gap = heard - this.time
      // Small drifts are eased out, a stutter of the page is caught up at once.
      if (context.state === 'running') this.time += abs(gap) > 0.06 ? gap : gap * min(1, dt * 10)
      this.side.pan.value = side * 0.28
    } else if (this.speaking) this.play()
    this.share()
  }

  share() {
    frame.line = this.still ? null : this.line
    frame.spoken = this.time + PICTURE
  }

  silence(fade = 0.05) {
    clearTimeout(this.watch)
    if (!this.playing) return
    const { source, level } = this.playing
    const { currentTime } = level.context
    level.gain.cancelScheduledValues(currentTime)
    level.gain.setTargetAtTime(0, currentTime, fade / 3)
    source.stop(currentTime + fade * 1.5)
    this.playing = null
  }

  stop(fade) {
    this.silence(fade)
    this.line = null
    frame.line = null
  }

  dispose() {
    this.stop()
    this.side?.disconnect()
    this.echo?.disconnect()
  }
}
