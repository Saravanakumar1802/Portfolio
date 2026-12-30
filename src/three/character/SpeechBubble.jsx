import { useEffect, useRef } from 'react'
import { frame, useStudio } from '../../lib/store'

// Gap kept between the bubble and the screen edges.
const EDGE = 12
// How close the tail may get to the bubble's rounded corners.
const TAIL_INSET = 18

// The bubble is centred on the character's head, which can sit near the edge
// of a narrow screen. Each frame, slide the bubble back inside the viewport
// and move its tail so it still points at the head.
function useKeepOnScreen(box, tail) {
  useEffect(() => {
    let id
    let shift = 0
    const fit = () => {
      const el = box.current
      if (el) {
        const rect = el.getBoundingClientRect()
        const left = rect.left - shift
        const head = left + rect.width / 2
        const max = document.documentElement.clientWidth - EDGE - rect.width
        const next = Math.round(Math.min(Math.max(left, EDGE), Math.max(max, EDGE)) - left)
        if (next !== shift) {
          shift = next
          el.style.translate = `${shift}px 0`
        }
        const tip = Math.min(Math.max(head - (left + shift), TAIL_INSET), rect.width - TAIL_INSET)
        tail.current.style.left = `${tip}px`
      }
      id = requestAnimationFrame(fit)
    }
    fit()
    return () => cancelAnimationFrame(id)
  }, [box, tail])
}

// How many characters he has said by now, word by word.
function charactersSaid(line, spoken) {
  let from = 0
  let said = 0
  line.text.split(' ').forEach((word, i) => {
    const [start, end] = line.words[i]
    const length = Array.from(word).length
    if (spoken >= start) said = from + Math.ceil(length * Math.min(1, (spoken - start) / Math.max(end - start, 0.01)))
    from += length + 1
  })
  return said
}

// The whole line is there from the start, so the bubble never changes its size;
// the words light up as they are heard.
export default function SpeechBubble() {
  const speech = useStudio((s) => s.speech)
  const box = useRef(null)
  const tail = useRef(null)
  const said = useRef(null)
  const rest = useRef(null)
  useKeepOnScreen(box, tail)

  useEffect(() => {
    const letters = Array.from(speech)
    let id
    let shown = -1
    const follow = () => {
      const { line, spoken } = frame
      const count = line?.text === speech ? charactersSaid(line, spoken) : letters.length
      if (count !== shown) {
        shown = count
        said.current.textContent = letters.slice(0, count).join('')
        rest.current.textContent = letters.slice(count).join('')
      }
      id = requestAnimationFrame(follow)
    }
    follow()
    return () => cancelAnimationFrame(id)
  }, [speech])

  return (
    <div
      ref={box}
      role="status"
      aria-live="polite"
      className="relative w-max max-w-[min(18rem,70vw)] origin-bottom animate-[bubble-in_0.35s_var(--ease-spring)] rounded-[1.4rem] bg-ink px-4 py-3 text-[0.95rem] font-semibold leading-snug text-midnight shadow-[0_18px_40px_-12px_rgb(0_0_0/0.7)]"
    >
      <span aria-hidden="true">
        <span ref={said} />
        <span ref={rest} className="opacity-35" />
      </span>
      <span className="sr-only">{speech}</span>
      <span ref={tail} className="absolute -bottom-2 left-1/2 -ml-2 h-4 w-4 rotate-45 rounded-sm bg-ink" />
    </div>
  )
}
