// Keeps the frame rate up by rendering fewer pixels when a device struggles.
// Only the internal buffer changes, never the canvas, so nothing flashes.
const STEPS = [1, 0.86, 0.74, 0.62]
const WINDOW = 50 // frames per verdict
const SLOW = 20 // ms: below 50 frames a second
const FAST = 17.4

export class Quality {
  constructor(pipeline, level = 0) {
    this.pipeline = pipeline
    this.level = level
    this.times = []
    this.good = 0
    this.failed = STEPS.length // a level that was too slow is not tried again
    pipeline.scale = STEPS[level]
  }

  apply(level) {
    this.level = level
    this.pipeline.scale = STEPS[level]
    this.times.length = 0
    this.good = 0
  }

  // One call per rendered frame, with the time since the previous one.
  sample(ms) {
    if (ms > 120) return // tab switch or one-off stall
    this.times.push(ms)
    if (this.times.length < WINDOW) return
    const median = this.times.sort((a, b) => a - b)[WINDOW >> 1]
    this.times.length = 0
    if (median > SLOW && this.level < STEPS.length - 1) {
      this.failed = this.level
      this.apply(this.level + 1)
    } else if (median < FAST && this.level > 0 && ++this.good > 14 && this.level - 1 !== this.failed)
      this.apply(this.level - 1)
  }
}
