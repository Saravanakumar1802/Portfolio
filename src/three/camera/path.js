// A camera path through fixed poses: smooth in position, aim, lens and light,
// and exact at every key. Keys are [place, position, target, options].
// position, target, field of view, sideways shift, brightness, and how dark
// the side that carries the text gets
const FIELDS = 10

export class Path {
  constructor(keys) {
    this.at = keys.map(([place]) => place)
    this.values = keys.map(([, position, target, { fov = 36, shift = 0, light = 1, shade = 0 } = {}]) => [
      ...position,
      ...target,
      fov,
      shift,
      light,
      shade,
    ])
    this.slopes = this.values.map((_, i) => this.slope(i))
    this.out = new Float64Array(FIELDS)
  }

  slope(i) {
    const { at, values } = this
    const a = Math.max(0, i - 1)
    const b = Math.min(values.length - 1, i + 1)
    if (a === i || b === i) return new Array(FIELDS).fill(0)
    const before = at[i] - at[a]
    const after = at[b] - at[i]
    return values[i].map((v, k) => {
      const l = (v - values[a][k]) / before
      const r = (values[b][k] - v) / after
      // Flat where the direction reverses, so the path never overshoots.
      return l * r <= 0 ? 0 : (l * after + r * before) / (before + after)
    })
  }

  sample(place) {
    const { at, values, slopes, out } = this
    let i = 1
    while (i < at.length - 1 && place > at[i]) i++
    const span = at[i] - at[i - 1]
    const t = Math.min(1, Math.max(0, (place - at[i - 1]) / span))
    const t2 = t * t
    const t3 = t2 * t
    for (let k = 0; k < FIELDS; k++) {
      out[k] =
        (2 * t3 - 3 * t2 + 1) * values[i - 1][k] +
        (t3 - 2 * t2 + t) * span * slopes[i - 1][k] +
        (3 * t2 - 2 * t3) * values[i][k] +
        (t3 - t2) * span * slopes[i][k]
    }
    return out
  }
}
