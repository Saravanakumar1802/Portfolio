// Colours are written to the frame as c / (1 + max(c)) and unpacked before
// bloom and the film curve. Multisampled edges then average the way the eye
// sees them, so a neon tube in front of a dark wall keeps a smooth outline.
export const packHdr = /* glsl */ `
  vec3 packHdr(vec3 c) { c = max(c, 0.0); return c / (1.0 + max(c.r, max(c.g, c.b))); }
`
export const unpackHdr = /* glsl */ `
  vec3 unpackHdr(vec3 c) { return c / max(1.0 - max(c.r, max(c.g, c.b)), 0.005); }
`

// The same for three.js's own materials.
export function packOutput(material) {
  const previous = material.onBeforeCompile
  material.onBeforeCompile = (shader, renderer) => {
    previous?.call(material, shader, renderer)
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${packHdr}`)
      .replace(
        '#include <dithering_fragment>',
        '#include <dithering_fragment>\ngl_FragColor.rgb = packHdr(gl_FragColor.rgb);',
      )
  }
  return material
}
