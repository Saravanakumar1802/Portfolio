import { canvasTexture, roundRect } from './canvasTexture'

// The main monitor: a code editor that shows exactly what the Typist has
// typed so far, the rest of the file as the assistant's dim suggestion, and a
// terminal that runs each finished file. Everything that does not change
// while typing is painted once per file.

const W = 1280
const H = 550
const SCALE = 1.2 // canvas pixels per layout pixel
const CODE = { x: 296, y: 84, line: 27 }
const PANEL = { x: 930, y: 41 }
const MONO = '"Martian Mono Variable", monospace'
const SANS = '"Onest Variable", sans-serif'

const COLOR = {
  keyword: '#ff6b81',
  call: '#7cc4ff',
  string: '#5ee0a8',
  number: '#ffd166',
  comment: '#66749d',
  plain: '#dfe5f7',
  ghost: '#39456f',
}
const KEYWORDS = /^(import|from|export|async|await|function|const|return|for|in|def|new|if|else)$/
const TOKENS = /(\/\/.*|#.*)|('[^']*')|(\d+(?:\.\d+)?)|([A-Za-z_]\w*)(?=\()|([A-Za-z_]\w*)|(\s+)|([^\sA-Za-z_])/g

function tokenize(line) {
  return Array.from(line.matchAll(TOKENS), ([text, comment, string, number, call, word]) => {
    let kind = 'plain'
    if (comment) kind = 'comment'
    else if (string) kind = 'string'
    else if (number) kind = 'number'
    else if (KEYWORDS.test(word ?? call ?? '')) kind = 'keyword'
    else if (call) kind = 'call'
    return [COLOR[kind], text]
  })
}

// Writes the first `left` characters of a line; returns how many are left for
// the next line and where the caret stands.
function write(ctx, tokens, row, left, ghost) {
  let x = CODE.x
  for (const [color, text] of tokens) {
    if (left <= 0) break
    const part = left < text.length ? text.slice(0, left) : text
    left -= part.length
    ctx.fillStyle = ghost ?? color
    ctx.fillText(part, x, CODE.y + row * CODE.line)
    x += ctx.measureText(part).width
  }
  return [left, x]
}

export function createEditorScreen(typist) {
  const { canvas, ctx, texture } = canvasTexture(W * SCALE, H * SCALE)
  const back = document.createElement('canvas')
  back.width = canvas.width
  back.height = canvas.height
  const base = back.getContext('2d')
  ctx.scale(SCALE, SCALE)
  base.scale(SCALE, SCALE)
  const files = typist.files.map(({ text }) => text.split('\n').map(tokenize))
  let shownFile = -1
  let lastKey = ''
  let blink = 0
  let done = 0

  function paintBase(file) {
    base.fillStyle = '#0d1226'
    base.fillRect(0, 0, W, H)
    base.textAlign = 'left'
    // Activity bar and file tree.
    base.fillStyle = '#080c1b'
    base.fillRect(0, 0, 44, H)
    base.fillStyle = '#0a0f20'
    base.fillRect(44, 0, 190, H)
    ;['#eef1fb', '#4b5784', '#4b5784', '#4b5784'].forEach((color, i) => {
      base.strokeStyle = color
      base.lineWidth = 2
      base.beginPath()
      base.roundRect(13, 18 + i * 42, 18, 18, i === 2 ? 9 : 4)
      base.stroke()
    })
    base.font = `600 13px ${SANS}`
    base.fillStyle = '#66749d'
    base.fillText('AFTER-HOURS', 60, 28)
    const tree = [
      ['src', 0],
      ['ai', 1],
      ...typist.files.map(({ name }) => [name, 2]),
      ['tests', 1],
      ['package.json', 0],
      ['README.md', 0],
    ]
    tree.forEach(([name, depth], i) => {
      const y = 56 + i * 28
      const open = name === typist.files[file].name
      if (open) {
        base.fillStyle = 'rgba(124,196,255,0.14)'
        base.fillRect(44, y - 19, 190, 28)
      }
      base.fillStyle = open ? '#eef1fb' : '#9aa6cb'
      base.fillText(name, 62 + depth * 14, y)
    })
    // Tabs.
    base.fillStyle = '#0a0e1e'
    base.fillRect(234, 0, W - 234, 40)
    let x = 234
    typist.files.forEach(({ name }, i) => {
      base.font = `600 14px ${SANS}`
      const w = base.measureText(name).width + 44
      if (i === file) {
        base.fillStyle = '#0d1226'
        base.fillRect(x, 0, w, 40)
        base.fillStyle = '#e8364f'
        base.fillRect(x, 0, w, 3)
      }
      base.fillStyle = i === file ? '#eef1fb' : '#66749d'
      base.fillText(name, x + 20, 26)
      x += w
    })
    // Terminal.
    base.fillStyle = '#090d1c'
    base.fillRect(PANEL.x, PANEL.y, W - PANEL.x, H - PANEL.y)
    base.fillStyle = '#1b2447'
    base.fillRect(PANEL.x, PANEL.y, 1, H - PANEL.y)
    base.font = `600 13px ${SANS}`
    base.fillStyle = '#66749d'
    base.fillText('TERMINAL', PANEL.x + 20, PANEL.y + 28)
    // Line numbers.
    base.font = `500 16px ${MONO}`
    base.textAlign = 'right'
    base.fillStyle = '#3c4670'
    files[file].forEach((_, row) => base.fillText(String(row + 1), CODE.x - 24, CODE.y + row * CODE.line))
    base.textAlign = 'left'
    base.font = `500 18px ${MONO}`
    files[file].forEach((tokens, row) => write(base, tokens, row, Infinity, COLOR.ghost))
    base.textAlign = 'right'
    // Status bar.
    base.fillStyle = '#e8364f'
    base.fillRect(0, H - 28, W, 28)
    base.fillStyle = '#ffffff'
    base.font = `600 13px ${SANS}`
    base.fillText('Prettier   UTF-8   saravana@studio', W - 16, H - 9)
    base.textAlign = 'left'
    base.fillText('main   0 errors', 16, H - 9)
  }

  function paint(file, count, caret, run) {
    const lines = files[file]
    ctx.drawImage(back, 0, 0, W, H)
    ctx.font = `500 18px ${MONO}`
    let left = count
    let row = 0
    let x = CODE.x
    for (; row < lines.length; row++) {
      ;[left, x] = write(ctx, lines[row], row, left)
      if (left <= 0) break
      left -= 1 // the line break itself
      if (left <= 0 && row < lines.length - 1) {
        row += 1
        x = CODE.x
        break
      }
    }
    row = Math.min(row, lines.length - 1)
    ctx.fillStyle = 'rgba(124,196,255,0.05)'
    ctx.fillRect(234, CODE.y + row * CODE.line - 20, PANEL.x - 234, CODE.line)
    if (caret) {
      ctx.fillStyle = '#ff5c72'
      ctx.fillRect(x + 1, CODE.y + row * CODE.line - 17, 3, 23)
    }
    // Test run, one line at a time.
    ctx.font = `500 14px ${MONO}`
    typist.files[file].run.slice(0, run).forEach((entry, i) => {
      const y = PANEL.y + 62 + i * 27
      if (Array.isArray(entry)) {
        ctx.fillStyle = COLOR.string
        ctx.fillText(entry[0], PANEL.x + 20, y)
        ctx.fillStyle = '#b9c4e6'
        ctx.font = `500 14px ${SANS}`
        ctx.fillText(entry[1], PANEL.x + 42, y)
        ctx.font = `500 14px ${MONO}`
        return
      }
      const last = i === typist.files[file].run.length - 1
      if (last) {
        ctx.fillStyle = COLOR.string
        roundRect(ctx, PANEL.x + 20, y - 17, ctx.measureText(entry).width + 24, 25, 6)
      }
      ctx.fillStyle = last ? '#06140d' : COLOR.plain
      ctx.fillText(entry, PANEL.x + (last ? 32 : 20), y)
    })
  }

  return {
    texture,
    update(dt) {
      const { file, count, text } = typist
      if (file !== shownFile) {
        shownFile = file
        done = 0
        paintBase(file)
      }
      const complete = count >= text.length
      done = complete ? done + dt : 0
      blink += dt
      const caret = !typist.running || blink % 1 < 0.55
      const run = complete ? Math.min(typist.files[file].run.length, Math.floor(done / 0.45)) : 0
      const key = `${file}|${count}|${caret}|${run}`
      if (key === lastKey) return
      lastKey = key
      paint(file, count, caret, run)
      texture.needsUpdate = true
    },
  }
}
