import { canvasTexture, roundRect } from './canvasTexture'

// The side monitor: a team #dev-help channel cycling through coding questions
// and Saravana's answers, with inline code.
const THREADS = [
  [
    { who: 'Arun', text: 'useEffect fires twice on mount 😵 bug?' },
    { who: 'Saravana', text: 'StrictMode in dev — it mounts twice to surface side effects. Return a cleanup:' },
    { who: 'Saravana', code: 'return () => controller.abort()' },
    { who: 'Arun', text: 'Cleanup fixed it 🙌' },
  ],
  [
    { who: 'Priya', text: 'CORS error calling /api/login from the client' },
    { who: 'Saravana', text: 'Allow the client origin on the Express app:' },
    { who: 'Saravana', code: 'app.use(cors({ origin: CLIENT_URL }))' },
    { who: 'Priya', text: 'Works now, thanks!' },
  ],
  [
    { who: 'Dev', text: 'Orders query is slow on 1M docs 🐢' },
    { who: 'Saravana', text: 'Add a compound index for that filter + sort:' },
    { who: 'Saravana', code: 'createIndex({ userId: 1, createdAt: -1 })' },
    { who: 'Dev', text: '1.2s → 4ms. Wow.' },
  ],
]
const PEOPLE = { Saravana: '#e8364f', Arun: '#7cc4ff', Priya: '#5ee0a8', Dev: '#ffd166' }
const STEP = 2.4

export function createChatScreen() {
  const W = 360
  const H = 600
  const { ctx, texture } = canvasTexture(W, H)
  let timer = 0
  let lastKey = ''

  function wrap(text, max) {
    const words = text.split(' ')
    const lines = []
    let line = ''
    for (const word of words) {
      const next = line ? `${line} ${word}` : word
      if (ctx.measureText(next).width > max && line) {
        lines.push(line)
        line = word
      } else line = next
    }
    lines.push(line)
    return lines
  }

  function paint(thread, count, typing) {
    ctx.fillStyle = '#0d1226'
    ctx.fillRect(0, 0, W, H)
    // Channel header.
    ctx.fillStyle = '#10162e'
    ctx.fillRect(0, 0, W, 58)
    ctx.fillStyle = '#eef1fb'
    ctx.font = '700 19px "Syne Variable", sans-serif'
    ctx.textAlign = 'left'
    ctx.fillText('# dev-help', 18, 30)
    ctx.font = '500 12px "Onest Variable", sans-serif'
    ctx.fillStyle = '#5ee0a8'
    ctx.beginPath()
    ctx.arc(22, 45, 4, 0, Math.PI * 2)
    ctx.fill()
    ctx.fillStyle = '#8f9bbd'
    ctx.fillText('4 online · coding questions', 32, 49)

    let y = 78
    let previous = null
    thread.slice(0, count).forEach((message) => {
      const colour = PEOPLE[message.who]
      if (message.who !== previous) {
        ctx.fillStyle = colour
        ctx.beginPath()
        ctx.arc(30, y + 14, 13, 0, Math.PI * 2)
        ctx.fill()
        ctx.fillStyle = '#0b1020'
        ctx.font = '700 13px "Onest Variable", sans-serif'
        ctx.textAlign = 'center'
        ctx.fillText(message.who[0], 30, y + 19)
        ctx.textAlign = 'left'
        ctx.fillStyle = colour
        ctx.font = '700 14px "Onest Variable", sans-serif'
        ctx.fillText(message.who, 52, y + 12)
        y += 20
      }
      if (message.code) {
        ctx.font = '500 11px "Martian Mono Variable", monospace'
        const lines = wrap(message.code, W - 90)
        const h = lines.length * 17 + 14
        ctx.fillStyle = '#060a18'
        roundRect(ctx, 52, y + 2, W - 68, h, 8)
        ctx.fillStyle = '#e8364f'
        ctx.fillRect(52, y + 2, 3, h)
        ctx.fillStyle = '#5ee0a8'
        lines.forEach((l, i) => ctx.fillText(l, 64, y + 20 + i * 17))
        y += h + 10
      } else {
        ctx.font = '500 14px "Onest Variable", sans-serif'
        ctx.fillStyle = '#dfe5f7'
        const lines = wrap(message.text, W - 74)
        lines.forEach((l, i) => ctx.fillText(l, 52, y + 14 + i * 19))
        y += lines.length * 19 + 10
      }
      previous = message.who
    })
    if (typing) {
      ctx.fillStyle = '#8f9bbd'
      ctx.font = 'italic 500 12px "Onest Variable", sans-serif'
      ctx.fillText(`${typing} is typing…`, 18, H - 78)
    }
    // Composer.
    ctx.fillStyle = '#141a30'
    roundRect(ctx, 14, H - 62, W - 28, 46, 12)
    ctx.fillStyle = '#5d6a90'
    ctx.font = '500 14px "Onest Variable", sans-serif'
    ctx.fillText('Message #dev-help', 30, H - 33)
  }

  paint(THREADS[0], 0, null)

  return {
    texture,
    update(dt) {
      timer += dt
      // Each thread plays message by message, holds, then the next begins.
      const threadTime = THREADS[0].length * STEP + 3
      const index = Math.floor(timer / threadTime) % THREADS.length
      const thread = THREADS[index]
      const t = timer % threadTime
      const count = Math.min(thread.length, Math.floor(t / STEP) + 1)
      const next = thread[count]
      const typing = next && t % STEP > 1.1 ? next.who : null
      const key = `${index}|${count}|${typing}`
      if (key === lastKey) return
      lastKey = key
      paint(thread, count, typing)
      texture.needsUpdate = true
    },
  }
}
