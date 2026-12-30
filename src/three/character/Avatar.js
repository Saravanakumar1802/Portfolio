import * as THREE from 'three'
import { MIRROR_LAYER } from '../world/buildRoom'
import { eyeMaterial, hairMaterial, humanMaterial } from './avatarMaterials'
import { Drape } from './Drape'

// Beard, moustache and brows follow the skin they grow from. The file only says
// which point that is; the movements themselves are copied here.
function growBristles(geometry) {
  const { _root: root } = geometry.attributes
  if (!root) return
  geometry.deleteAttribute('_root')
  for (let i = 0; i < root.count; i++) {
    const from = root.getX(i)
    if (from === i) continue
    geometry.morphAttributes.position.forEach((move) => {
      move.setXYZ(i, move.getX(from), move.getY(from), move.getZ(from))
    })
  }
}

// The character model: meshes, materials, bones and clips from avatar.glb
// (built by scripts/avatar). Behaviour lives in Director.js.
export class Avatar {
  constructor(gltf, textures) {
    this.root = gltf.scene
    this.root.name = 'avatar'
    const materials = {
      body: humanMaterial({ map: textures['av-body'], packed: textures['av-body-n'], weave: textures['linen-n'] }),
      head: humanMaterial({ map: textures['av-head'], packed: textures['av-head-n'], matt: 0.7, mouth: true }),
      eyes: eyeMaterial(textures['av-head']),
      hair: hairMaterial(),
    }
    this.materials = materials
    this.meshes = {}
    this.bones = {}
    this.root.traverse((node) => {
      if (node.isBone || node.name.startsWith('Bip01')) this.bones[node.name.replace('Bip01_', '')] = node
      if (!node.isMesh) return
      const material = materials[node.name]
      if (!material) return
      node.material = material
      node.frustumCulled = false // bounds do not follow the pose
      node.castShadow = node.name === 'body' || node.name === 'head'
      node.receiveShadow = node.name !== 'hair'
      if (node.name !== 'hair') node.layers.enable(MIRROR_LAYER)
      this.meshes[node.name] = node
    })
    this.chair = this.root.getObjectByName('chairTrack')
    this.events = this.chair.userData.events
    this.mixer = new THREE.AnimationMixer(this.root)
    this.actions = Object.fromEntries(gltf.animations.map((clip) => [clip.name, this.mixer.clipAction(clip)]))
    this.shapes = this.meshes.head.morphTargetDictionary
    growBristles(this.meshes.head.geometry)
    this.drape = new Drape(this.meshes.body, this.bones)
    // The mixer skips bones whose value did not change since last frame, so
    // anything layered on top must be undone first or it would pile up.
    this.layered = Object.entries(this.bones)
      .filter(([name]) => /Neck|Head$|Eye|UpperArm|Forearm|Hand|Finger/.test(name))
      .map(([, bone]) => ({ bone, pose: bone.quaternion.clone() }))
  }

  animate(dt) {
    this.layered.forEach(({ bone, pose }) => bone.quaternion.copy(pose))
    this.mixer.update(dt)
    this.layered.forEach(({ bone, pose }) => pose.copy(bone.quaternion))
  }

  shape(name, value) {
    this.meshes.head.morphTargetInfluences[this.shapes[name]] = value
  }

  dispose() {
    this.mixer.stopAllAction()
    Object.values(this.meshes).forEach((mesh) => mesh.geometry.dispose())
    this.materials.hair.map.dispose()
    Object.values(this.materials).forEach((material) => material.dispose())
  }
}
