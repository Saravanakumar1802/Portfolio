import { useStudio } from '../lib/store'
import { useReducedMotion } from './useMediaQuery'

// True when the 3D world plays behind the whole page. Without WebGL, or for
// visitors who prefer reduced motion, sections stand on their own background.
export function useLiveWorld() {
  const reducedMotion = useReducedMotion()
  const webgl = useStudio((s) => s.webgl)
  return webgl && !reducedMotion
}
