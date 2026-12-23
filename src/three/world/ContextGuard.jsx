import { useEffect } from 'react'
import { useThree } from '@react-three/fiber'
import { flushSync } from 'react-dom'
import { holdPlace } from '../../lib/navigation'
import { studio } from '../../lib/store'
import { nextFrame } from './prepare'
import { worlds } from './worlds'

const PATIENCE = 4000 // ms without graphics before the page goes on without them

const goFlat = () => holdPlace(() => flushSync(() => studio.set({ webgl: false })))

// The system may take the graphics memory away: phones do so to pages in the
// background, computers when their driver restarts. It usually comes back, and
// three.js then sends everything again except what was drawn only once, the
// reflections. If it stays away, the page carries on without the 3D worlds.
export default function ContextGuard() {
  const gl = useThree((s) => s.gl)

  useEffect(() => {
    const canvas = gl.domElement
    let timer = 0
    // Only counts while someone is looking: pages in the background are given
    // their memory back once they are opened again.
    const wait = () => {
      clearTimeout(timer)
      if (!document.hidden && gl.getContext().isContextLost()) timer = setTimeout(goFlat, PATIENCE)
    }
    const lost = () => {
      canvas.style.visibility = 'hidden' // some browsers paint it white
      wait()
    }
    const restored = async () => {
      clearTimeout(timer)
      worlds.studio?.light(gl)
      worlds.machine?.light(gl)
      await nextFrame()
      await nextFrame()
      canvas.style.visibility = ''
    }
    canvas.addEventListener('webglcontextlost', lost)
    canvas.addEventListener('webglcontextrestored', restored)
    document.addEventListener('visibilitychange', wait)
    return () => {
      clearTimeout(timer)
      canvas.removeEventListener('webglcontextlost', lost)
      canvas.removeEventListener('webglcontextrestored', restored)
      document.removeEventListener('visibilitychange', wait)
    }
  }, [gl])

  return null
}
