// Every skill is a chip on the motherboard, in this order. The board has twenty
// sockets; more would need a rebuilt board (scripts/machine/layout.py).
export const skillCategories = {
  frontend: { label: 'Frontend', color: '#7cc4ff' },
  backend: { label: 'Backend', color: '#e8364f' },
  data: { label: 'Data', color: '#5ee0a8' },
  design: { label: 'Design & motion', color: '#ffd166' },
  tooling: { label: 'Tooling', color: '#b8c2e0' },
}

export const skills = [
  { id: 'react', name: 'React', category: 'frontend', note: 'Component systems, hooks, state' },
  { id: 'redux', name: 'Redux', category: 'frontend', note: 'Predictable app state' },
  {
    id: 'js',
    name: 'JavaScript',
    category: 'frontend',
    note: 'ES2023+, the language of the web',
  },
  { id: 'html', name: 'HTML5', category: 'frontend', note: 'Semantic, accessible markup' },
  { id: 'css', name: 'CSS3', category: 'frontend', note: 'Layout, animation, responsive' },
  { id: 'tailwind', name: 'Tailwind', category: 'design', note: 'Utility-first design systems' },
  { id: 'bootstrap', name: 'Bootstrap', category: 'frontend', note: 'Rapid UI scaffolding' },
  { id: 'node', name: 'Node.js', category: 'backend', note: 'Services and tooling' },
  { id: 'express', name: 'Express', category: 'backend', note: 'REST APIs and middleware' },
  {
    id: 'ai',
    name: 'AI / LLMs',
    category: 'backend',
    note: 'PDF data extraction and contract analysis',
  },
  { id: 'mongodb', name: 'MongoDB', category: 'data', note: 'Document data modelling' },
  { id: 'mysql', name: 'MySQL', category: 'data', note: 'Relational data and queries' },
  { id: 'firebase', name: 'Firebase', category: 'data', note: 'Auth, storage and hosting' },
  { id: 'figma', name: 'Figma', category: 'design', note: 'Interface design and prototyping' },
  { id: 'gsap', name: 'GSAP', category: 'design', note: 'Choreographed motion' },
  { id: 'three', name: 'Three.js', category: 'design', note: 'Real-time 3D on the web' },
  { id: 'python', name: 'Python', category: 'backend', note: 'Scripting, data and AI pipelines' },
  { id: 'git', name: 'Git', category: 'tooling', note: 'Branching, reviews, history' },
  { id: 'vscode', name: 'VS Code', category: 'tooling', note: 'Daily driver' },
  { id: 'vite', name: 'Vite', category: 'tooling', note: 'Fast builds and dev server' },
]
