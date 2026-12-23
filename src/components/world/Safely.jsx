import { Component } from 'react'

// Shows nothing instead of taking the page down when its content fails, for
// example because the 3D code could not be downloaded.
export default class Safely extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error) {
    this.props.onFail?.(error)
  }

  render() {
    return this.state.failed ? null : this.props.children
  }
}
