import * as THREE from 'three'
import { sceneUniforms } from './bakedMaterial'
import { MIRROR_LAYER } from './buildRoom'

// Half-resolution planar reflection for the parquet (floor plane y = 0).
// The mirror stores each point's height in alpha and carries mipmaps, so the
// floor shader can blur reflections more the further they are from contact.
export class FloorMirror {
  constructor(scale = 0.5) {
    this.scale = scale
    this.camera = new THREE.PerspectiveCamera()
    this.camera.layers.set(MIRROR_LAYER)
    this.target = new THREE.WebGLRenderTarget(4, 4, {
      type: THREE.HalfFloatType,
      generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter,
      depthBuffer: true,
      samples: 4, // thin neon would crawl without it
    })
    this.uniforms = {
      tMirror: { value: this.target.texture },
      uMirrorMatrix: { value: new THREE.Matrix4() },
    }
    this.scratch = {
      position: new THREE.Vector3(),
      rotation: new THREE.Matrix4(),
      target: new THREE.Vector3(),
      plane: new THREE.Plane(),
      clip: new THREE.Vector4(),
      q: new THREE.Vector4(),
    }
  }

  // True if the size changed, which wipes the picture.
  resize(width, height) {
    const w = Math.max(2, Math.floor(width * this.scale))
    const h = Math.max(2, Math.floor(height * this.scale))
    if (this.target.width === w && this.target.height === h) return false
    this.target.setSize(w, h)
    return true
  }

  render(renderer, scene, camera) {
    const { position, rotation, target, plane, clip, q } = this.scratch
    const mirror = this.camera
    camera.updateMatrixWorld()
    position.setFromMatrixPosition(camera.matrixWorld)
    if (position.y <= 0) return
    rotation.extractRotation(camera.matrixWorld)
    target.set(0, 0, -1).applyMatrix4(rotation).add(position)

    mirror.position.set(position.x, -position.y, position.z)
    mirror.up.set(0, 1, 0).applyMatrix4(rotation)
    mirror.up.y *= -1
    mirror.lookAt(target.x, -target.y, target.z)
    mirror.updateMatrixWorld()
    mirror.projectionMatrix.copy(camera.projectionMatrix)

    this.uniforms.uMirrorMatrix.value
      .set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1)
      .multiply(mirror.projectionMatrix)
      .multiply(mirror.matrixWorldInverse)

    // Tilt the near plane onto the floor so nothing below it is reflected.
    plane.setComponents(0, 1, 0, 0.004).applyMatrix4(mirror.matrixWorldInverse)
    clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant)
    const e = mirror.projectionMatrix.elements
    q.set((Math.sign(clip.x) + e[8]) / e[0], (Math.sign(clip.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14])
    clip.multiplyScalar(2 / clip.dot(q))
    e[2] = clip.x
    e[6] = clip.y
    e[10] = clip.z + 1
    e[14] = clip.w
    mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert()

    sceneUniforms.uMirrorPass.value = 1
    const shadows = renderer.shadowMap.autoUpdate
    renderer.shadowMap.autoUpdate = false
    renderer.setRenderTarget(this.target)
    renderer.clear()
    renderer.render(scene, mirror)
    renderer.shadowMap.autoUpdate = shadows
    sceneUniforms.uMirrorPass.value = 0
  }

  dispose() {
    this.target.dispose()
  }
}
