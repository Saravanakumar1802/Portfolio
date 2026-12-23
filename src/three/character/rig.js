import { CHAIR } from '../layout'

// Per-frame values the character writes for the furniture to follow.
export const rig = {
  chairX: CHAIR.x,
  chairZ: CHAIR.workZ,
  chairYaw: -Math.PI,
  // 1 once his weight is on the seat.
  seated: 0,
}
