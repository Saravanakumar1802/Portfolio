import { FiPause, FiPlay } from 'react-icons/fi'
import { setCalm, useStudio } from '../../lib/store'

// Holds everything that moves by itself: the story, the rain, the electricity.
// Scrolling and clicking still work.
export default function MotionToggle({ label = false, className = '', ...props }) {
  const calm = useStudio((s) => s.calm)
  const Icon = calm ? FiPlay : FiPause
  const text = calm ? 'Play motion' : 'Pause motion'
  return (
    <button
      type="button"
      aria-label={label ? undefined : text}
      title={text}
      onClick={() => setCalm(!calm)}
      className={className}
      {...props}
    >
      <Icon aria-hidden="true" />
      {label && text}
    </button>
  )
}
