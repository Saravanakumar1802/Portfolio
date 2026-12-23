// A damped spring: snappy, physical and stable at any frame rate.
export class Spring {
  constructor(value = 0, stiffness = 120, damping = 14) {
    Object.assign(this, { value, velocity: 0, target: value, stiffness, damping })
  }

  step(dt) {
    const n = Math.max(1, Math.ceil(dt / 0.008))
    for (let i = 0; i < n; i++) {
      this.velocity += ((this.target - this.value) * this.stiffness - this.velocity * this.damping) * (dt / n)
      this.value += this.velocity * (dt / n)
    }
    return this.value
  }
}
