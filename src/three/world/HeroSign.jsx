import { useEffect, useMemo } from 'react'
import { useFrame } from '@react-three/fiber'
import { frame, useStudio } from '../../lib/store'
import { Sign } from './Sign'
import { worlds } from './worlds'

// The illuminated name in the hero. Mounted after the camera rig, because it
// hangs in front of wherever the camera is.
export default function HeroSign({ world }) {
  const revealed = useStudio((s) => s.revealed)
  const replayToken = useStudio((s) => s.replayToken)
  const sign = useMemo(() => new Sign({ scene: world.sign, light: world.textures['sign-light'] }), [world])

  useEffect(() => {
    worlds.sign = sign
    if (import.meta.env.DEV) window.__sign = sign
    return () => {
      worlds.sign = null
      sign.dispose()
    }
  }, [sign])

  useEffect(() => {
    if (replayToken > 0) sign.open()
  }, [replayToken, sign])

  useFrame(({ camera, size }, delta) => {
    if (frame.world !== 'studio') return
    const storm = worlds.studio?.storm.level ?? 0
    // The loader's photos show the room without it (see ../dev/photograph.js).
    const shown = revealed && !(import.meta.env.DEV && window.__still)
    sign.update(delta, camera, size, { shown, storm, calm: frame.calm })
  })

  return <primitive object={sign.group} />
}
