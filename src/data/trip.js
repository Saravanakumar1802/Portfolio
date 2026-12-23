// Captions for the ride from the studio into the computer. `from` and `to`
// are shares of the hero's scroll (see lib/journey.js).
export const DIVE = [
  {
    from: 0.1,
    to: 0.33,
    title: 'Over the shoulder',
    line: 'That is real typing: his fingers, the key caps and the code all share one clock.',
  },
  { from: 0.36, to: 0.485, title: 'Into the glass', line: 'Up close, every pixel is three tiny lights.' },
  {
    from: 0.54,
    to: 0.74,
    title: 'Down the cable',
    line: 'Each frame he draws rides these fibres, dozens of times a second.',
  },
  { from: 0.83, to: 0.985, title: 'Onto the board', line: 'The signal reaches the processor, and the lights come on.' },
]

// What the camera heads for on its way to each section.
export const STOPS = {
  about: { part: 'The processor', line: 'Where the thinking happens.' },
  experience: { part: 'The memory', line: 'Four modules, one for each branch of work.' },
  work: { part: 'The graphics chip', line: 'Everything I have shipped, rendered here.' },
  skills: { part: 'The toolkit bank', line: 'Twenty chips, one for each skill. Go ahead, press one.' },
  contact: { part: 'The optical link', line: 'The way out. Your message leaves through this fibre.' },
}
