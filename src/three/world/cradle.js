// Newton's cradle: five pendulums, integrated in small steps, that trade
// velocity in near-elastic collisions. Pull one ball and one swings out.
const N = 5
const LENGTH = 0.101
const G = 9.81
const DAMPING = 0.028
const RESTITUTION = 0.9965

export function createCradle() {
  const angle = new Float32Array(N)
  const speed = new Float32Array(N)
  let lift = 0 // seconds left of a hand holding the first balls up
  let held = 1
  let clicks = 0

  return {
    angle,
    get clicks() {
      return clicks
    },
    pull(count = 1) {
      held = count
      lift = 0.55
    },
    get moving() {
      return lift > 0 || speed.some((v) => Math.abs(v) > 0.02) || angle.some((a) => Math.abs(a) > 0.01)
    },
    step(delta) {
      let left = Math.min(delta, 0.05)
      while (left > 0) {
        const dt = Math.min(0.001, left)
        left -= dt
        if (lift > 0) lift -= dt
        for (let i = 0; i < N; i++) {
          if (lift > 0 && i < held) {
            // Held by an invisible finger: ease toward the release angle.
            angle[i] += (-0.62 - angle[i]) * Math.min(1, dt * 11)
            speed[i] = 0
            continue
          }
          speed[i] += (-(G / LENGTH) * Math.sin(angle[i]) - DAMPING * speed[i]) * dt
          angle[i] += speed[i] * dt
        }
        // Equal masses: a collision swaps the approaching velocities.
        for (let pass = 0; pass < N; pass++) {
          for (let i = 0; i < N - 1; i++) {
            const overlap = angle[i] - angle[i + 1]
            if (overlap <= 0) continue
            const closing = speed[i] - speed[i + 1]
            if (closing > 0) {
              const mean = (speed[i] + speed[i + 1]) / 2
              speed[i] = mean - (closing / 2) * RESTITUTION
              speed[i + 1] = mean + (closing / 2) * RESTITUTION
              if (closing > 0.6) clicks++
            }
            if (!(lift > 0 && i < held)) angle[i] -= overlap / 2
            angle[i + 1] += overlap / 2
          }
        }
      }
    },
  }
}
