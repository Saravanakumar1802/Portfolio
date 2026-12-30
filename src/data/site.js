import { FaGithub, FaLinkedinIn, FaXTwitter, FaWhatsapp } from 'react-icons/fa6'
import { SiLeetcode } from 'react-icons/si'

export const site = {
  name: 'Saravanakumar',
  firstName: 'Saravana',
  displayName: 'Saravana Kumar',
  location: 'Tamil Nadu, India',
  timeZone: 'Asia/Kolkata',
  roles: ['Full-stack developer', 'Web designer', 'AI app builder'],
  experienceYears: 2.3,
  tagline:
    'I design interfaces, build the systems behind them, and ship AI-powered web apps — from agents that hunt down jobs to search that finds the exact second in hours of video.',
  // What the character says out loud. After changing a line, change it in
  // scripts/voice/lines.json too and record it again (see README.md); until then
  // he only mouths it.
  greeting: ['Hi, I’m Saravana 👋', 'I’m a full-stack developer, web designer and AI app builder.'],
  // Random lines when he is clicked.
  quips: [
    'Shipping something new tonight.',
    'Coffee count: 3. Bugs: 0. Probably.',
    'Want to build something together?',
    'React on the front, Node at the back.',
    'Prompt engineering is just API design with feelings.',
    'This whole room is built in code.',
  ],
  // … and when someone clicks his rubber duck.
  duckLines: [
    'I explain every bug to the duck. Usually the duck finds it.',
    'Careful, that’s my senior reviewer.',
    'That duck has read every line of this site.',
  ],
  about: {
    file: 'about.txt',
    heading: 'Designer’s eye, engineer’s hands.',
    paragraphs: [
      'I’m Saravanakumar — a full-stack developer and web designer based in India. I spend my days between Figma frames, React components, Node services and the database that ties them together.',
      'Over 2.3 years at Mavdero Tech Services I’ve shipped features end to end — interface, API and LLM pipelines for PDFs and contracts. On my own I build complete AI web apps, from agents to in-browser AI search.',
      'I care about the details people feel but rarely notice — motion that explains, layouts that breathe, and systems that stay fast.',
    ],
    now: [
      { label: 'Building', value: 'AI web apps — agents, semantic search, LLM pipelines' },
      { label: 'Learning', value: 'WebGL & creative 3D on the web' },
      { label: 'Stack', value: 'React · Node · MongoDB' },
    ],
  },
  roleCards: [
    {
      title: 'Full-stack dev',
      note: 'React + Node + Mongo, shipped as one product.',
      copy: 'React interfaces, Node and Express APIs, MongoDB and MySQL data — built and shipped as one product.',
    },
    {
      title: 'Web design',
      note: 'Clear layouts and motion that explains.',
      copy: 'Visual systems, responsive layouts and motion that make interfaces clear and memorable.',
    },
    {
      title: 'AI web apps',
      note: 'Agents, AI search & LLM pipelines — built as real apps.',
      copy: 'Complete AI products, not bolt-ons: multi-agent job search, in-browser semantic video search, and LLM pipelines for PDFs and contracts.',
    },
  ],
  experience: {
    company: 'Mavdero Tech Services',
    title: 'Full Stack Developer',
    period: '2024 — Present',
    summary:
      'Working across the whole product: interface design, React front ends, Node and Express services, data modelling, and LLM-powered document workflows.',
    // Each branch is drawn as a lane in the commit graph.
    branches: [
      {
        id: 'interface',
        label: 'feat/interface',
        title: 'Interface & design',
        copy: 'Turned product requirements into responsive, animated React experiences with a consistent visual system.',
        commits: ['Design system tokens', 'Responsive dashboards', 'Motion & micro-interactions'],
      },
      {
        id: 'systems',
        label: 'feat/systems',
        title: 'APIs & data',
        copy: 'Built Node and Express services, REST APIs and the MongoDB / MySQL models behind them.',
        commits: ['Auth & roles', 'REST endpoints', 'Query optimisation'],
      },
      {
        id: 'ai',
        label: 'feat/ai',
        title: 'AI features',
        copy: 'Built LLM features into document workflows — extracting structured data from PDFs and analysing contracts for key terms, dates and risks.',
        commits: ['AI data extraction from PDFs', 'Contract analysis pipeline', 'Structured output + validation'],
      },
      {
        id: 'shipping',
        label: 'release/main',
        title: 'Shipping',
        copy: 'Followed features from first sketch to deployment so screen, API and database arrive together.',
        commits: ['Code review', 'Deploy pipelines', 'Production support'],
      },
    ],
  },
  education: {
    status: 'Graduated',
    degree: 'B.E. Computer Science & Engineering',
    school: 'Mookambigai College of Engineering',
    summary:
      'The computer-science foundation behind my web work — algorithms, databases and networks — that led me into full-stack development.',
  },
  stats: [
    { value: 2.3, decimals: 1, suffix: ' yrs', unit: 'yrs', label: 'Building professionally', short: 'Experience' },
    { value: 12, decimals: 0, suffix: '+', unit: '+', label: 'Projects shipped', short: 'Projects' },
    {
      value: 3,
      decimals: 0,
      suffix: '',
      label: 'Disciplines — dev, design, AI apps',
      short: 'Dev · Design · AI',
    },
  ],
  email: 'saravana1802kumar@gmail.com',
  whatsapp: { label: '+91 82484 63245', href: 'https://wa.me/918248463245', icon: FaWhatsapp },
  resumeUrl: '/Saravana-Cv.pdf',
  emailjs: {
    serviceId: 'service_i4w2usm',
    templateId: 'template_kunr1eo',
    publicKey: 'HvKK0Z6FbhX-0Fsu5',
  },
  socials: [
    { name: 'GitHub', handle: '@Saravanakumar1802', href: 'https://github.com/Saravanakumar1802', icon: FaGithub },
    {
      name: 'LeetCode',
      handle: '@Saravanakumar1802',
      href: 'https://leetcode.com/u/Saravanakumar1802/',
      icon: SiLeetcode,
    },
    {
      name: 'LinkedIn',
      handle: 's-saravanakumar',
      href: 'https://www.linkedin.com/in/s-saravanakumar-27aa78268/',
      icon: FaLinkedinIn,
    },
    { name: 'X', handle: '@SKLOGAN5', href: 'https://twitter.com/SKLOGAN5', icon: FaXTwitter },
  ],
}
