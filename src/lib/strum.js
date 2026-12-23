// A soft strum for the guitar on the wall: six plucked strings, computed by
// feeding a burst of noise through a short, damped loop (Karplus and Strong).
// Nothing is created before the first click.
const CHORDS = [
  [82.41, 123.47, 164.81, 196.0, 246.94, 329.63], // E minor
  [98.0, 123.47, 146.83, 196.0, 293.66, 392.0], // G
  [130.81, 164.81, 196.0, 246.94, 329.63], // C major seventh
  [146.83, 220.0, 293.66, 329.63, 440.0], // D add 9
]
const SECONDS = 2.6
let context
let next = 0

function pluck(rate, frequency) {
  const length = Math.round(rate / frequency)
  const loop = Float32Array.from({ length }, () => Math.random() * 2 - 1)
  // Fingers are softer than noise: smooth the burst a little.
  for (let k = 0; k < 3; k++) for (let i = 1; i < length; i++) loop[i] = (loop[i] + loop[i - 1]) / 2
  const out = new Float32Array(rate * SECONDS)
  for (let i = 0; i < out.length; i++) {
    const a = i % length
    out[i] = loop[a]
    loop[a] = (loop[a] + loop[(a + 1) % length]) * 0.4985
  }
  return out
}

export function strum() {
  const Context = window.AudioContext ?? window.webkitAudioContext
  if (!Context) return
  context ??= new Context()
  context.resume?.()
  const chord = CHORDS[next++ % CHORDS.length]
  const out = context.createGain()
  const body = context.createBiquadFilter()
  body.type = 'lowpass'
  body.frequency.value = 2600
  out.gain.setValueAtTime(0.16, context.currentTime)
  out.gain.linearRampToValueAtTime(0, context.currentTime + SECONDS)
  body.connect(out).connect(context.destination)
  chord.forEach((frequency, i) => {
    const buffer = context.createBuffer(1, context.sampleRate * SECONDS, context.sampleRate)
    buffer.copyToChannel(pluck(context.sampleRate, frequency), 0)
    const string = context.createBufferSource()
    string.buffer = buffer
    string.connect(body)
    string.start(context.currentTime + i * 0.028)
    if (i === chord.length - 1) string.onended = () => out.disconnect()
  })
}
