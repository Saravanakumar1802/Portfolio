// Character → key cap label and touch-typing finger.
// Fingers: 0 thumb, 1 index, 2 middle, 3 ring, 4 little.
const ROWS = [
  ['1234567890-=', '!@#$%^&*()_+'],
  ['qwertyuiop[]\\', 'QWERTYUIOP{}|'],
  ["asdfghjkl;'", 'ASDFGHJKL:"'],
  ['zxcvbnm,./', 'ZXCVBNM<>?'],
]
const FINGERS = [
  [4, 3, 2, 1, 1, 1, 1, 2, 3, 4, 4, 4],
  [4, 3, 2, 1, 1, 1, 1, 2, 3, 4, 4, 4, 4],
  [4, 3, 2, 1, 1, 1, 1, 2, 3, 4, 4],
  [4, 3, 2, 1, 1, 1, 1, 2, 3, 4],
]
// Index of the first right-hand key in each row.
const RIGHT = [5, 5, 5, 5]

export const KEY_CODES = {
  ' ': { label: 'Space', hand: 'R', finger: 0, row: 4 },
  '\n': { label: 'Enter', hand: 'R', finger: 4, row: 2 },
  '\t': { label: 'Tab', hand: 'L', finger: 4, row: 1 },
}
ROWS.forEach(([plain, shifted], row) => {
  Array.from(plain).forEach((char, i) => {
    const code = { label: char.toUpperCase(), hand: i >= RIGHT[row] ? 'R' : 'L', finger: FINGERS[row][i], row }
    KEY_CODES[char] = code
    KEY_CODES[shifted[i]] = { ...code, shift: true }
  })
})

// Where each finger rests between strokes.
export const HOME_ROW = { L: { 1: 'F', 2: 'D', 3: 'S', 4: 'A' }, R: { 1: 'J', 2: 'K', 3: 'L', 4: ';' } }
