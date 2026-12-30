// What the mouth does for every sound. The notes of a line say which sound is
// heard when (see Voice.js); here each becomes a target for lips, jaw and tongue
// with a will of its own. Sounds run into each other as in real speech: lips
// round early for a "w", a vowel colours the consonants beside it, but for "m",
// "b" and "p" the lips do close, whatever comes before or after.

const clamp = (v) => Math.min(1, Math.max(0, v))
const smooth = (a, b, x) => {
  const t = clamp((x - a) / (b - a))
  return t * t * (3 - 2 * t)
}

// will: how much it asserts itself against its neighbours · lead, lag: how long
// before and after the sound the mouth is under way (seconds) · firm: it wins the
// lips over gradually, or such a strong will would snap them shut
const CLOSED = { will: 12, lead: 0.095, lag: 0.075, firm: true }
const LIP = { will: 6, lead: 0.085, lag: 0.065, firm: true }
const TEETH = { will: 2.6, lead: 0.065, lag: 0.055 }
const TONGUE = { will: 0.9, lead: 0.05, lag: 0.05 }
const GLIDE = { will: 5, lead: 0.1, lag: 0.055 } // over in a moment, but seen
const ROUND = { will: 2.2, lead: 0.1, lag: 0.07 }
const OPEN = { will: 1.9, lead: 0.085, lag: 0.095, vowel: true }
const WEAK = { will: 0.65, lead: 0.06, lag: 0.07, vowel: true }

const ah = { aa: 0.8, jaw: 0.06 }
const oh = { O: 0.8, pucker: 0.32, jaw: 0.1 }
const oo = { U: 0.4, pucker: 0.85, O: 0.12 }
const ee = { I: 0.85, smile: 0.14 }
const ih = { I: 0.55, jaw: 0.1 }
const eh = { E: 0.8, jaw: 0.2 }

const sounds = {
  p: [CLOSED, { PP: 1 }],
  b: [CLOSED, { PP: 1 }],
  m: [CLOSED, { PP: 1 }],
  f: [LIP, { FF: 0.9 }],
  v: [LIP, { FF: 0.75 }],
  θ: [TEETH, { TH: 0.5, tongueOut: 0.5, jaw: 0.1 }],
  ð: [TEETH, { TH: 0.42, tongueOut: 0.42, jaw: 0.1 }],
  t: [TONGUE, { DD: 0.38, tongueUp: 0.4 }],
  d: [TONGUE, { DD: 0.42, tongueUp: 0.45 }],
  ɾ: [TONGUE, { DD: 0.3, tongueUp: 0.45 }],
  n: [TONGUE, { NN: 0.45, tongueUp: 0.45 }],
  l: [TONGUE, { NN: 0.3, jaw: 0.14, tongueUp: 0.75 }],
  k: [TONGUE, { KK: 0.5, jaw: 0.05 }],
  ɡ: [TONGUE, { KK: 0.45, jaw: 0.05 }],
  ŋ: [TONGUE, { KK: 0.4, jaw: 0.04 }],
  s: [TEETH, { SS: 0.75 }],
  z: [TEETH, { SS: 0.7 }],
  ʃ: [TEETH, { CH: 0.42, pucker: 0.5 }],
  ʒ: [TEETH, { CH: 0.4, pucker: 0.5 }],
  ʧ: [TEETH, { CH: 0.46, pucker: 0.5 }],
  ʤ: [TEETH, { CH: 0.42, pucker: 0.5 }],
  ɹ: [ROUND, { RR: 0.6, pucker: 0.42 }],
  w: [GLIDE, { pucker: 0.9, PP: 0.75 }],
  j: [TONGUE, ih],
  h: [{ ...WEAK, will: 0.2 }, { jaw: 0.12 }],
  ɑ: [OPEN, ah],
  æ: [OPEN, { aa: 0.52, E: 0.5 }],
  ʌ: [OPEN, { aa: 0.54, E: 0.1 }],
  ɔ: [OPEN, { O: 0.6, aa: 0.36, pucker: 0.16 }],
  ɛ: [OPEN, eh],
  ɪ: [OPEN, ih],
  i: [OPEN, ee],
  u: [OPEN, oo],
  ʊ: [OPEN, { U: 0.4, pucker: 0.45, O: 0.25 }],
  ə: [WEAK, { E: 0.28, jaw: 0.18 }],
  // from one vowel into another
  I: [OPEN, ah, ih],
  A: [OPEN, eh, ee],
  O: [OPEN, oh, oo],
  W: [OPEN, ah, oo],
  Y: [OPEN, oh, ee],
  // a pause for breath
  _: [{ will: 1.2, lead: 0.03, lag: 0.05 }, { PP: 0.35 }],
}
// Letters, for a line without a recording (see guess in Voice.js).
Object.entries({ a: 'æ', c: 'k', e: 'ɛ', g: 'ɡ', o: 'ɔ', q: 'k', r: 'ɹ', x: 's', y: 'i' }).forEach(
  ([letter, sound]) => {
    sounds[letter] ??= sounds[sound]
  },
)

const NAMES = [...new Set(Object.values(sounds).flatMap(([, ...poses]) => poses.flatMap(Object.keys)))]
// Between lines the lips rest on each other.
const REST = { PP: 0.55 }
const REST_WILL = 0.18

export class Mouth {
  constructor() {
    this.shapes = Object.fromEntries(NAMES.map((name) => [name, 0]))
    this.line = null
    this.beats = []
    this.beat = 0
  }

  // He underlines stressed words with head and brows, but not every one.
  study(line) {
    this.line = line
    this.beats = []
    line.sounds
      .filter(([, , , , stressed]) => stressed)
      .sort((x, y) => y[3] - x[3] || x[1] - y[1])
      .forEach(([, start, end, loud]) => {
        const at = start + Math.min(0.06, (end - start) / 2)
        if (this.beats.every((beat) => Math.abs(beat.at - at) > 0.5)) this.beats.push({ at, loud })
      })
  }

  // The mouth at one moment of the line; null when he is silent.
  update(line, time) {
    const { shapes } = this
    NAMES.forEach((name) => {
      shapes[name] = 0
    })
    this.beat = 0
    if (!line) {
      Object.assign(shapes, REST)
      return shapes
    }
    if (line !== this.line) this.study(line)
    let total = REST_WILL
    const add = (pose, weight) => {
      for (const name in pose) shapes[name] += pose[name] * weight
    }
    add(REST, REST_WILL)
    for (const [sound, start, end, loud, stressed] of line.sounds) {
      const [manner, pose, next] = sounds[sound] ?? sounds.ə
      const { will, lead, lag, vowel, firm } = manner
      if (time < start - lead || time > end + lag) continue
      const settle = Math.min(0.03, (end - start) * 0.4)
      const grip = smooth(start - lead, start + settle, time) * (1 - smooth(end - settle, end + lag, time))
      const weight = will * (firm ? grip * grip * grip : grip)
      // Loud, stressed vowels open wider.
      const size = vowel ? (0.62 + 0.38 * loud) * (stressed ? 1.1 : 0.94) : 1
      const slide = next ? smooth(start + (end - start) * 0.42, end, time) : 0
      add(pose, weight * size * (1 - slide))
      if (next) add(next, weight * size * slide)
      total += weight
    }
    NAMES.forEach((name) => {
      shapes[name] /= total
    })
    for (const { at, loud } of this.beats) this.beat += loud * Math.exp(-(((time - at) / 0.13) ** 2))
    return shapes
  }
}
