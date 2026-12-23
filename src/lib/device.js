// Starting render quality; three/world/quality.js adjusts it at runtime.
export function initialQuality() {
  const cores = navigator.hardwareConcurrency || 4
  const memory = navigator.deviceMemory || 4
  const coarse = window.matchMedia('(pointer: coarse)').matches
  if (coarse || cores <= 4 || memory <= 4) return 'mid'
  return 'high'
}
