import { useEffect, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import { useCursor } from '@react-three/drei'
import { site } from '../../data/site'
import { frame, studio, useStudio } from '../../lib/store'
import { strum } from '../../lib/strum'
import { rig } from '../character/rig'
import { worlds } from './worlds'

// Clickable volumes around the interactive objects: [centre, size].
const HOTSPOTS = {
  lamp: [
    [0.03, 1.33, -1.34],
    [0.5, 0.36, 0.3],
  ],
  neon: [
    [-0.34, 2.1, -1.55],
    [0.64, 0.36, 0.12],
  ],
  console: [
    [0.185, 0.95, -1.385],
    [0.12, 0.38, 0.24],
  ],
  pad: [
    [0.2, 0.785, -1.05],
    [0.16, 0.065, 0.11],
  ],
  guitar: [
    [2.14, 1.43, -1.555],
    [0.36, 1.04, 0.13],
  ],
  cradle: [
    [0.49, 0.84, -1.255],
    [0.17, 0.16, 0.13],
  ],
  duck: [
    [0.345, 0.8, -1.2],
    [0.1, 0.1, 0.1],
  ],
  mug: [
    [1.385, 0.815, -1.0],
    [0.13, 0.12, 0.11],
  ],
  pc: [
    [2.03, 0.24, -1.06],
    [0.25, 0.48, 0.46],
  ],
  window: [
    [-1.82, 1.6, -1.68],
    [1.8, 1.62, 0.04],
  ],
}

export default function Studio({ stage, reducedMotion }) {
  const lampOn = useStudio((s) => s.lampOn)
  const [hovered, setHovered] = useState(null)
  useCursor(Boolean(hovered))

  useEffect(() => {
    worlds.studio = stage
    if (import.meta.env.DEV) window.__stage = stage
    return () => {
      worlds.studio = null
      stage.dispose()
    }
  }, [stage])

  useEffect(() => {
    stage.on.lamp = lampOn
  }, [stage, lampOn])

  useFrame((_, delta) => {
    if (frame.world !== 'studio') return
    const { phase } = studio.get()
    stage.update(delta, {
      seated: rig.seated,
      calm: reducedMotion || frame.calm,
      feet: worlds.feet,
      talk: phase === 'work' && !reducedMotion,
    })
  })

  const act = {
    lamp: () => studio.set((s) => ({ lampOn: !s.lampOn })),
    neon: () => {
      stage.on.neon = !stage.on.neon
    },
    pc: () => {
      stage.on.pc = !stage.on.pc
    },
    cradle: () => stage.cradle.pull(1 + Math.floor(Math.random() * 2)),
    duck: () => {
      stage.duck.squash.velocity = 9
      stage.duck.hop.velocity = 8
      worlds.answer?.(site.duckLines)
    },
    mug: () => {
      stage.mug.velocity = 14
    },
    console: () => stage.wakeConsole(),
    pad: () => stage.wakeConsole(),
    guitar: () => {
      stage.guitar.velocity = 9
      strum()
    },
    window: () => stage.strikeLightning(),
  }

  return (
    <>
      <primitive object={stage.group} />
      {Object.entries(HOTSPOTS).map(([name, [position, size]]) => (
        <mesh
          key={name}
          position={position}
          visible={false}
          onClick={(event) => {
            event.stopPropagation()
            act[name]()
          }}
          onPointerOver={(event) => {
            event.stopPropagation()
            setHovered(name)
          }}
          onPointerOut={() => setHovered((h) => (h === name ? null : h))}
        >
          <boxGeometry args={size} />
        </mesh>
      ))}
    </>
  )
}
