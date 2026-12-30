import { useEffect, useMemo, useRef, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html, useCursor } from '@react-three/drei'
import { site } from '../../data/site'
import { milestone } from '../../lib/sceneLoader'
import { frame, studio, useStudio } from '../../lib/store'
import { worlds } from '../world/worlds'
import { Avatar } from './Avatar'
import { Director } from './Director'
import SpeechBubble from './SpeechBubble'

// Puts the character in the room and connects him to the page: the loader,
// replay and skip buttons, clicks, and the speech bubble above his head.
export default function Character({ world, stage, reducedMotion }) {
  const anchor = useRef(null)
  const body = useRef(null)
  const [hovered, setHovered] = useState(false)
  const revealed = useStudio((s) => s.revealed)
  const replayToken = useStudio((s) => s.replayToken)
  const skipToken = useStudio((s) => s.skipToken)
  const speaking = useStudio((s) => s.speech !== '')
  useCursor(hovered)

  const avatar = useMemo(() => new Avatar(world.avatar, world.textures), [world])
  const director = useMemo(
    () =>
      new Director(avatar, {
        keys: world.manifest.keys,
        board: stage.board,
        typist: stage.typist,
        onKey: (index, hold) => stage.press(index, hold),
      }),
    [avatar, world, stage],
  )

  useEffect(() => {
    // Hold the opening pose until the loader hands over.
    if (reducedMotion) director.settle(true)
    else director.intro()
    director.update(0, { position: { x: 0, y: 1.6, z: 4 } })
    worlds.feet = director.feet
    worlds.answer = (lines) => director.greet(lines, reducedMotion || frame.calm)
    milestone('character', 0.75, `${Object.keys(avatar.bones).length} bones`)
    studio.set({ avatarReady: true })
    if (import.meta.env.DEV) Object.assign(window, { __director: director, __studio: studio })
    return () => {
      director.dispose()
      worlds.feet = null
      worlds.answer = null
    }
  }, [avatar, director, reducedMotion])

  // The other lines can wait until everything that is on screen has arrived.
  useEffect(() => {
    if (!revealed) return undefined
    const id = setTimeout(() => director.voice.load([...site.quips, ...site.duckLines]), 3000)
    return () => clearTimeout(id)
  }, [revealed, director])

  useEffect(() => {
    if (replayToken > 0) director.intro()
  }, [replayToken, director])

  useEffect(() => {
    if (skipToken > 0) director.settle()
  }, [skipToken, director])

  useFrame(({ camera }, delta) => {
    if (!revealed) return
    // A bolt of lightning covers the cut to him sitting at the desk, so the
    // lens never runs into him on its way to the monitor. In a flight to another
    // section the speed hides most of it.
    if (director.inTheWay) {
      if (frame.travel) frame.flash = Math.max(frame.flash, 0.4)
      else if (frame.world === 'studio') {
        stage.strikeLightning()
        frame.flash = 1
      }
      director.settle()
    }
    if (frame.world !== 'studio') {
      director.leave()
      return
    }
    director.update(reducedMotion || frame.calm ? 0 : Math.min(delta, 0.1), camera)
    const { x, y, z } = director.head
    anchor.current.position.set(x, y + 0.36, z)
    body.current.position.set(x, y / 2 + 0.05, z)
    body.current.scale.y = y + 0.25
  })

  return (
    <>
      <primitive object={avatar.root} />
      {/* A simple stand-in catches clicks; testing the skinned mesh is slow. */}
      <mesh
        ref={body}
        visible={false}
        onClick={(event) => {
          event.stopPropagation()
          worlds.answer?.()
        }}
        onPointerOver={(event) => {
          event.stopPropagation()
          setHovered(frame.heroProgress < 0.06)
        }}
        onPointerOut={() => setHovered(false)}
      >
        <cylinderGeometry args={[0.27, 0.27, 1, 8]} />
      </mesh>
      <group ref={anchor}>
        {speaking && (
          <Html center zIndexRange={[20, 10]} style={{ pointerEvents: 'none' }}>
            <SpeechBubble />
          </Html>
        )}
      </group>
    </>
  )
}
