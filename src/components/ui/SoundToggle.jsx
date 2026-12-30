import { FiVolume2, FiVolumeX } from 'react-icons/fi'
import { site } from '../../data/site'
import { setSound } from '../../lib/sound'
import { frame, useStudio } from '../../lib/store'
import { worlds } from '../../three/world/worlds'

// His voice and the guitar, on or off. Shows what is really heard: a browser may
// keep quiet until the first click even when sound is wanted.
export default function SoundToggle(props) {
  const on = useStudio((s) => s.sound && s.audible)
  const phase = useStudio((s) => s.phase)
  const Icon = on ? FiVolume2 : FiVolumeX
  const text = on ? 'Turn sound off' : 'Turn sound on'
  const toggle = () => {
    setSound(!on)
    // Whoever missed his welcome gets it now.
    if (!on && !frame.heard && phase === 'work') worlds.answer?.(site.greeting.slice(0, 1))
  }
  return (
    <button type="button" aria-label={text} title={text} onClick={toggle} {...props}>
      <Icon aria-hidden="true" />
    </button>
  )
}
