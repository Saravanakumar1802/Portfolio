import { memo, useCallback, useEffect, useState } from 'react'
import { Canvas, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { studio, useStudio } from '../lib/store'
import { initialQuality } from '../lib/device'
import { milestone, progress } from '../lib/sceneLoader'
import { SHOTS } from './layout'
import Character from './character/Character'
import CameraRig, { Trip } from './camera/CameraRig'
import ContextGuard from './world/ContextGuard'
import HeroSign from './world/HeroSign'
import { FloorMirror } from './world/FloorMirror'
import RenderLoop from './world/RenderLoop'
import Studio from './world/Studio'
import { StudioStage } from './world/StudioStage'
import { FILES } from './world/files'
import { loadWorld } from './world/loadWorld'
import { compile, nextFrame, shadowCasters, upload } from './world/prepare'
import { unpacker } from './world/roomLight'
import { setMachine, worlds } from './world/worlds'

// What each device class starts with; quality.js adjusts from there.
const TIERS = {
  high: { dpr: 1.5, mirror: true, samples: 4, focus: true, level: 0 },
  mid: { dpr: 1.5, mirror: false, samples: 4, focus: false, level: 1 },
}

milestone('engine', 0.25, `three.js r${THREE.REVISION}`)

const compact = new Intl.NumberFormat('en', { notation: 'compact' })
function countTriangles(...scenes) {
  let corners = 0
  scenes.forEach((scene) => scene.traverse(({ geometry }) => (corners += geometry?.index?.count ?? 0)))
  return `${compact.format(corners / 3)} triangles`
}

// A browser may still refuse a context (no GPU, too many tabs): the page then
// falls back to its flat version.
function createRenderer(defaults) {
  try {
    return new THREE.WebGLRenderer({ ...defaults, antialias: false, stencil: false })
  } catch {
    studio.set({ webgl: false })
    return new Promise(() => {})
  }
}

// The canvas does not render while the loader is up: the studio is prepared
// and two real frames are drawn first, so the reveal is smooth.
function WarmUp({ onWarm }) {
  const gl = useThree((s) => s.gl)
  const scene = useThree((s) => s.scene)
  const camera = useThree((s) => s.camera)
  const advance = useThree((s) => s.advance)
  const get = useThree((s) => s.get)
  const avatarReady = useStudio((s) => s.avatarReady)

  // The picture's own passes need nothing from the network: their shaders
  // compile while the room is still downloading.
  useEffect(() => {
    compile(gl, worlds.pipeline.passes)
  }, [gl])

  useEffect(() => {
    if (!avatarReady) return undefined
    let cancelled = false
    ;(async () => {
      const { studio: stage, pipeline } = worlds
      // The driver compiles on threads of its own; meanwhile this one sends
      // the textures.
      const compiled = compile(gl, [
        { scene, camera },
        { scene: shadowCasters(scene), camera, lights: scene },
        { scene: unpacker },
        ...stage.rain.passes,
        ...pipeline.passes,
      ])
      await upload(gl, scene)
      progress(0.85)
      await compiled
      if (cancelled) return
      progress(0.96)
      stage.light(gl)
      // Meshes and shadows reach the GPU with the first two frames.
      for (let i = 0; i < 2; i++) {
        advance(performance.now())
        await nextFrame()
        if (cancelled) return
      }
      milestone('ready', 1, `${gl.info.programs.length} shaders`)
      onWarm()
      if (import.meta.env.DEV) import('./dev/photograph').then((tool) => tool.installPhotographer(get, worlds))
    })()
    return () => {
      cancelled = true
    }
  }, [avatarReady, gl, scene, camera, advance, get, onWarm])

  return null
}

// The cable and the motherboard: downloaded while the studio warms up, sent to
// the GPU once it is on screen.
function Inside() {
  const gl = useThree((s) => s.gl)
  const revealed = useStudio((s) => s.revealed)
  const [kit, setKit] = useState(null)

  useEffect(() => {
    let alive = true
    import('./machine')
      .then(async (module) => ({ ...module, data: await module.loadMachine() }))
      .then((next) => alive && setKit(next))
      // Offline or blocked: the trip simply stays in the cable.
      .catch((error) => import.meta.env.DEV && console.error(error))
    return () => {
      alive = false
    }
  }, [])

  useEffect(() => {
    if (!kit || !revealed) return undefined
    const { Flight, MachineStage, Tunnel, data } = kit
    let alive = true
    ;(async () => {
      const tunnel = new Tunnel(FILES)
      await compile(gl, [tunnel])
      await upload(gl, tunnel.scene)
      if (!alive) return
      worlds.tunnel = tunnel
      await nextFrame()
      const machine = new MachineStage(data, worlds.studio?.cube.texture)
      const flight = new Flight()
      await compile(gl, [{ scene: machine.scene, camera: flight.camera }])
      await upload(gl, machine.scene)
      if (!alive) return
      machine.light(gl)
      worlds.flight = flight
      setMachine(machine)
      if (import.meta.env.DEV) window.__worlds = worlds
    })()
    return () => {
      alive = false
      worlds.tunnel?.dispose()
      worlds.machine?.dispose()
      Object.assign(worlds, { tunnel: null, flight: null })
      setMachine(null)
    }
  }, [gl, kit, revealed])

  return null
}

function World({ active, reducedMotion }) {
  const [tier] = useState(() => TIERS[initialQuality()])
  const [warm, setWarm] = useState(false)
  const [room, setRoom] = useState(null)
  const [mirror] = useState(() => (tier.mirror ? new FloorMirror(0.5) : null))
  const revealed = useStudio((s) => s.revealed)

  useEffect(() => {
    let live = true
    loadWorld((value) => progress(0.25 + value * 0.45)).then((world) => {
      if (!live) return
      milestone('room', 0.7, countTriangles(world.room, world.chair, world.avatar.scene))
      setRoom({ world, stage: new StudioStage(world, { mirror }) })
    })
    return () => {
      live = false
    }
  }, [mirror])

  const onWarm = useCallback(() => {
    setWarm(true)
    studio.set({ sceneReady: true })
  }, [])

  return (
    <Canvas
      shadows="percentage"
      dpr={[1, tier.dpr]}
      // Paused while the loader is up, so its animation has the GPU to itself.
      frameloop={warm && revealed && active ? 'always' : 'never'}
      camera={{ fov: 36, near: 0.04, far: 40, position: SHOTS.intro.position }}
      gl={createRenderer}
      onCreated={({ gl }) => {
        // The render pipeline applies its own film curve.
        gl.toneMapping = THREE.NoToneMapping
        gl.setClearColor('#05070f', 1)
        // Checking each program forces a synchronous wait on the GPU driver.
        gl.debug.checkShaderErrors = import.meta.env.DEV
      }}
    >
      <Trip reducedMotion={reducedMotion} />
      {room && <Studio stage={room.stage} reducedMotion={reducedMotion} />}
      {room && <Character world={room.world} stage={room.stage} reducedMotion={reducedMotion} />}
      <CameraRig reducedMotion={reducedMotion} />
      {room && !reducedMotion && <HeroSign world={room.world} />}
      <RenderLoop
        mirror={mirror}
        samples={tier.samples}
        focus={tier.focus}
        level={tier.level}
        reducedMotion={reducedMotion}
      />
      <ContextGuard />
      {!warm && <WarmUp onWarm={onWarm} />}
      {warm && !reducedMotion && <Inside />}
    </Canvas>
  )
}

export default memo(World)
