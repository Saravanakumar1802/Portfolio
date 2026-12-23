// Floor plan shared with the Blender build (scripts/machine/layout.py), in
// metres: x right, z toward the viewer, y up.
export const CPU = [-0.6, -0.8]
export const GPU = [1.7, 3.35]
export const BANK = [-3.85, 2.95]
export const OPTIC = [-5.35, -4.05]
export const PORT = [5.75, -4.25]
export const RAM_X = [1.75, 2.2, 3.3, 3.75]
export const CHIP_TOP = 0.161
// Order of the electricity's routes in shader uniforms.
export const FLOWS = ['in', 'ram', 'gpu', 'power', 'chips', 'pch', 'net']
