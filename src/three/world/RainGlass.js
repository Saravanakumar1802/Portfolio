import * as THREE from 'three'
import { MIRROR_LAYER } from './buildRoom'
import { sceneUniforms } from './bakedMaterial'
import { packHdr } from './hdr'
import { setOf } from './prepare'

// Rain on the studio window. Each drop is a small body with mass: surface
// tension holds little ones in place, heavy ones slide, swallow the drops they
// meet and shed a trail. Drops render as normals into a texture; the glass
// shader refracts the skyline through them.

const COUNT = 260
const GRAVITY = 2.6 // m/s² along the glass, after friction
const HOLD = 0.0056 // radius (m) at which weight beats surface tension
const STEP = 1 / 45
const BACKDROP = { z: -9, x: -2, y: 1.55, w: 9.2, h: 5.175 }

export class RainGlass {
  constructor(window, textures, size = 512) {
    this.w = window.x1 - window.x0
    this.h = window.y1 - window.y0
    // One step in hand: the first update draws the drops even where time stands
    // still (reduced motion).
    this.accumulator = STEP
    this.next = 0
    this.flash = 0
    this.boltX = 0.5
    this.drops = Array.from({ length: COUNT }, () => ({ x: 0, y: 0, r: 0, v: 0, drift: 0, grip: 1, shed: 0 }))
    this.drops.forEach((drop) => this.spawn(drop, true))

    const quad = new THREE.PlaneGeometry(2, 2)
    this.instances = new THREE.InstancedBufferAttribute(new Float32Array(COUNT * 4), 4)
    this.instances.setUsage(THREE.DynamicDrawUsage)
    const geometry = new THREE.InstancedBufferGeometry()
    geometry.index = quad.index
    geometry.setAttribute('position', quad.attributes.position)
    geometry.setAttribute('drop', this.instances)
    geometry.instanceCount = COUNT
    const vertexShader = /* glsl */ `
      attribute vec4 drop; // x, y (0..1), radius (m), stretch
      varying vec2 vP;
      varying float vR;
      uniform vec2 uGlass;
      uniform float uGrow;
      void main() {
        vP = position.xy;
        vR = drop.z;
        vec2 p = position.xy * drop.z * uGrow * vec2(1.0, drop.w) / uGlass;
        gl_Position = vec4((drop.xy + p) * 2.0 - 1.0, 0.0, 1.0);
      }
    `
    const shared = { uGlass: { value: new THREE.Vector2(this.w, this.h) } }
    this.dropMesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        uniforms: { ...shared, uGrow: { value: 1 } },
        vertexShader,
        fragmentShader: /* glsl */ `
          varying vec2 vP;
          varying float vR;
          void main() {
            // Slightly heavier at the bottom, like a real bead of water.
            vec2 p = vP * vec2(1.0 + max(vP.y, 0.0) * 0.35, 1.0);
            float d = dot(p, p);
            if (d > 1.0) discard;
            float edge = smoothstep(1.0, 0.72, d);
            gl_FragColor = vec4(p * 0.5 + 0.5, sqrt(1.0 - d), edge);
          }
        `,
        transparent: true,
        blending: THREE.NormalBlending,
        depthTest: false,
        depthWrite: false,
      }),
    )
    this.dropMesh.frustumCulled = false
    this.wetMesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        uniforms: { ...shared, uGrow: { value: 1.25 } },
        vertexShader,
        fragmentShader: /* glsl */ `
          varying vec2 vP;
          void main() { gl_FragColor = vec4(vec3(smoothstep(1.0, 0.3, length(vP))), 1.0); }
        `,
        blending: THREE.CustomBlending,
        blendEquation: THREE.MaxEquation,
        blendSrc: THREE.OneFactor,
        blendDst: THREE.OneFactor,
        depthTest: false,
        depthWrite: false,
      }),
    )
    this.wetMesh.frustumCulled = false
    // Fog creeps back over wiped glass.
    this.fadeMesh = new THREE.Mesh(
      quad,
      new THREE.ShaderMaterial({
        vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: 'void main() { gl_FragColor = vec4(0.0, 0.0, 0.0, 0.012); }',
        transparent: true,
        depthTest: false,
        depthWrite: false,
      }),
    )
    this.fadeMesh.frustumCulled = false
    const options = { depthBuffer: false, type: THREE.HalfFloatType }
    this.dropTarget = new THREE.WebGLRenderTarget(size, size, { ...options, type: THREE.UnsignedByteType })
    this.wetTarget = new THREE.WebGLRenderTarget(size / 2, size / 2, options)
    this.scene = new THREE.Scene()
    this.camera = new THREE.Camera()

    this.material = new THREE.ShaderMaterial({
      uniforms: {
        tCity: { value: textures.city },
        tDrops: { value: this.dropTarget.texture },
        tWet: { value: this.wetTarget.texture },
        uEnv: sceneUniforms.uEnv,
        uMirrorPass: sceneUniforms.uMirrorPass,
        uTime: sceneUniforms.uTime,
        uFlash: { value: 0 },
        uBolt: { value: new THREE.Vector2(0.5, 0) },
        uBackdrop: { value: new THREE.Vector4(BACKDROP.x, BACKDROP.y, BACKDROP.w, BACKDROP.h) },
        uFar: { value: BACKDROP.z },
        uPower: { value: 1.5 },
      },
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        varying vec3 vWorld;
        void main() {
          vUv = uv;
          vec4 w = modelMatrix * vec4(position, 1.0);
          vWorld = w.xyz;
          gl_Position = projectionMatrix * viewMatrix * w;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform sampler2D tCity, tDrops, tWet;
        uniform samplerCube uEnv;
        uniform vec4 uBackdrop;
        uniform vec2 uBolt;
        uniform float uFar, uFlash, uTime, uMirrorPass, uPower;
        varying vec2 vUv;
        varying vec3 vWorld;
        ${packHdr}

        vec3 city(vec2 uv, float lod) {
          vec3 c = textureLod(tCity, vec2(uv.x, 1.0 - uv.y), lod).rgb;
          float sky = smoothstep(0.25, 1.0, uv.y);
          // Lightning: the clouds light up, then a forked channel.
          c += uFlash * vec3(0.42, 0.5, 0.85) * (0.12 + sky * 0.55);
          float x = uBolt.x + (sin(uv.y * 23.0 + uBolt.y) * 0.5 + sin(uv.y * 57.0 + uBolt.y * 3.0) * 0.28 + sin(uv.y * 131.0) * 0.12) * 0.02;
          float bolt = exp(-abs(uv.x - x) * 900.0) + exp(-abs(uv.x - x) * 60.0) * 0.14;
          c += bolt * smoothstep(0.3, 0.42, uv.y) * step(0.45, uFlash) * vec3(2.4, 2.7, 4.0) * uFlash;
          return c;
        }

        void main() {
          vec3 ray = normalize(vWorld - cameraPosition);
          vec4 drop = texture2D(tDrops, vUv);
          float wet = texture2D(tWet, vUv).r;
          vec3 far = vWorld + ray * ((uFar - vWorld.z) / ray.z);
          vec2 uv = (far.xy - uBackdrop.xy) / uBackdrop.zw + 0.5;
          if (uMirrorPass > 0.5) {
            gl_FragColor = vec4(city(uv, 3.0) * uPower, vWorld.y);
            return;
          }
          // Misted glass blurs the city; wiped trails and beads are clear.
          float mist = (1.0 - wet) * (0.75 + 0.25 * sin(vUv.x * 9.0 + vUv.y * 4.0));
          vec3 color = city(uv, 1.2 + mist * 2.1) * (1.0 + mist * 0.12) + vec3(0.006, 0.008, 0.016) * mist;
          vec2 n = drop.xy * 2.0 - 1.0;
          // A bead is a tiny wide-angle lens: it shows the view upside down.
          vec3 lens = city(uv - n * vec2(0.16, 0.22), 1.6 + dot(n, n) * 1.5);
          float rim = smoothstep(0.35, 1.0, dot(n, n));
          lens = lens * (1.25 - rim * 0.85) + vec3(0.9, 0.95, 1.0) * pow(max(0.0, dot(normalize(vec3(-n, 0.8)), normalize(vec3(-0.4, 0.65, 0.65)))), 40.0) * 0.5;
          color = mix(color, lens, drop.a);

          vec3 r = reflect(ray, normalize(vec3(-n * drop.a * 0.5, 1.0)));
          float f = 0.05 + 0.95 * pow(1.0 - abs(ray.z), 5.0);
          color = color * uPower * (1.0 - f) + textureLod(uEnv, r, 1.5).rgb * f * 0.8;
          gl_FragColor = vec4(packHdr(color), 1.0);
        }
      `,
    })
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(this.w, this.h), this.material)
    this.mesh.position.set((window.x0 + window.x1) / 2, (window.y0 + window.y1) / 2, window.z)
    this.mesh.layers.enable(MIRROR_LAYER)
    this.mesh.name = 'window'
  }

  // What there is to compile besides the pane itself (see prepare.js).
  get passes() {
    const materials = [this.fadeMesh, this.wetMesh, this.dropMesh].map((mesh) => mesh.material)
    return [{ scene: setOf(materials, this.dropMesh.geometry) }]
  }

  spawn(drop, anywhere) {
    drop.x = Math.random() * this.w
    drop.y = anywhere ? Math.random() * this.h : this.h * (0.25 + Math.random() * 0.8)
    // Mostly mist-sized beads, now and then a fat one.
    drop.r = 0.0011 + 0.0066 * Math.random() ** 3.4
    drop.v = 0
    drop.grip = 0.75 + Math.random() * 0.6
    drop.shed = 0
    drop.drift = 0
  }

  step(dt) {
    const { drops, w, h } = this
    for (let i = 0; i < COUNT; i++) {
      const a = drops[i]
      const hold = HOLD * a.grip
      if (a.r > hold) {
        // Weight grows with volume, the clinging edge only with its rim.
        const pull = GRAVITY * (1 - (hold / a.r) ** 2)
        a.v += (pull - a.v * 5.5) * dt
        a.drift += (Math.random() - 0.5) * 0.09 * dt - a.drift * 1.8 * dt
        a.x += a.drift * dt * 8
        a.y -= a.v * dt
        a.shed += a.v * dt
        // Leave a bead behind and lose that much water.
        if (a.shed > 0.018 + a.r * 2.4) {
          a.shed = 0
          const bead = drops[(this.next = (this.next + 7) % COUNT)]
          if (bead !== a && bead.r < 0.0022) {
            const r = a.r * (0.24 + Math.random() * 0.16)
            Object.assign(bead, {
              x: a.x + (Math.random() - 0.5) * a.r * 0.5,
              y: a.y + a.r * 1.6,
              r,
              v: 0,
              drift: 0,
              grip: 1.3,
              shed: 0,
            })
            a.r = Math.cbrt(Math.max(1e-9, a.r ** 3 - r ** 3))
          }
        }
        for (let j = 0; j < COUNT; j++) {
          const b = drops[j]
          if (j === i || b.r > a.r) continue
          const dx = b.x - a.x
          const dy = b.y - a.y
          const reach = (a.r + b.r) * 0.86
          if (dx * dx + dy * dy < reach * reach && b.y < a.y + a.r) {
            a.r = Math.min(0.0105, Math.cbrt(a.r ** 3 + b.r ** 3))
            a.x += dx * 0.25
            this.spawn(b, true)
            b.r *= 0.5
          }
        }
      } else {
        a.v *= 0.8
        a.r += 0.00011 * dt * (0.4 + a.grip) // fresh drizzle feeds every bead
      }
      if (a.y < -a.r * 2 || a.x < -0.01 || a.x > w + 0.01) this.spawn(a, false)
      if (a.y > h) a.y = h
    }
  }

  strike() {
    this.boltX = 0.42 + Math.random() * 0.2
    this.material.uniforms.uBolt.value.set(this.boltX, Math.random() * 40)
  }

  update(renderer, delta) {
    this.material.uniforms.uFlash.value = this.flash
    this.accumulator += Math.min(delta, 0.1)
    if (this.accumulator < STEP) return
    while (this.accumulator >= STEP) {
      this.step(STEP)
      this.accumulator -= STEP
    }
    const { array } = this.instances
    this.drops.forEach((drop, i) => {
      array[i * 4] = drop.x / this.w
      array[i * 4 + 1] = drop.y / this.h
      array[i * 4 + 2] = drop.r
      array[i * 4 + 3] = 1.06 + Math.min(0.7, drop.v * 1.4)
    })
    this.instances.needsUpdate = true
    const { autoClear } = renderer
    const target = renderer.getRenderTarget()
    renderer.autoClear = false
    const draw = (mesh, into, clear) => {
      renderer.setRenderTarget(into)
      if (clear) {
        renderer.setClearColor(0x7f7f00, 0)
        renderer.clear()
        renderer.setClearColor(0x000000, 1)
      }
      this.scene.children[0] = mesh
      renderer.render(this.scene, this.camera)
    }
    draw(this.fadeMesh, this.wetTarget)
    draw(this.wetMesh, this.wetTarget)
    draw(this.dropMesh, this.dropTarget, true)
    renderer.setRenderTarget(target)
    renderer.autoClear = autoClear
  }

  dispose() {
    this.dropTarget.dispose()
    this.wetTarget.dispose()
    ;[this.dropMesh, this.wetMesh, this.fadeMesh, this.mesh].forEach((mesh) => {
      mesh.geometry.dispose()
      mesh.material.dispose()
    })
  }
}
