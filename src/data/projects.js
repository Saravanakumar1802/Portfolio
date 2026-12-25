import clipcloudSm from '../assets/optimized/clipcloud-640.webp'
import clipcloudLg from '../assets/optimized/clipcloud-1280.webp'
import openbookSm from '../assets/optimized/openbook-640.webp'
import openbookLg from '../assets/optimized/openbook-1280.webp'
import reviewRockerzSm from '../assets/optimized/review-rockerz-640.webp'
import reviewRockerzLg from '../assets/optimized/review-rockerz-1280.webp'
import todoAppSm from '../assets/optimized/todo-app-640.webp'
import todoAppLg from '../assets/optimized/todo-app-1280.webp'
import portfolioSm from '../assets/optimized/portfolio-640.webp'
import portfolioLg from '../assets/optimized/portfolio-1280.webp'
import weatherApiSm from '../assets/optimized/weather-api-640.webp'
import weatherApiLg from '../assets/optimized/weather-api-1280.webp'
import linkTreeSm from '../assets/optimized/link-tree-640.webp'
import linkTreeLg from '../assets/optimized/link-tree-1280.webp'
import quoteGeneratorSm from '../assets/optimized/quote-generator-640.webp'
import quoteGeneratorLg from '../assets/optimized/quote-generator-1280.webp'
import digitalClockSm from '../assets/optimized/digital-clock-640.webp'
import digitalClockLg from '../assets/optimized/digital-clock-1280.webp'
import todoListSm from '../assets/optimized/todo-list-640.webp'
import todoListLg from '../assets/optimized/todo-list-1280.webp'
import gamingPageSm from '../assets/optimized/gaming-page-640.webp'
import gamingPageLg from '../assets/optimized/gaming-page-1280.webp'

import jobHuntSm from '../assets/optimized/job-hunt-copilot-640.webp'
import jobHuntLg from '../assets/optimized/job-hunt-copilot-1280.webp'
import jhcHowSm from '../assets/optimized/jhc-how-it-works-640.webp'
import jhcHowLg from '../assets/optimized/jhc-how-it-works-1280.webp'
import jhcMatchesSm from '../assets/optimized/jhc-matches-640.webp'
import jhcMatchesLg from '../assets/optimized/jhc-matches-1280.webp'
import jhcDraftSm from '../assets/optimized/jhc-hr-draft-640.webp'
import jhcDraftLg from '../assets/optimized/jhc-hr-draft-1280.webp'
import jhcTrackerSm from '../assets/optimized/jhc-tracker-640.webp'
import jhcTrackerLg from '../assets/optimized/jhc-tracker-1280.webp'
import jhcUsageSm from '../assets/optimized/jhc-usage-640.webp'
import jhcUsageLg from '../assets/optimized/jhc-usage-1280.webp'

import wrapedRealitySm from '../assets/optimized/wrapedreality-640.webp'
import wrapedRealityLg from '../assets/optimized/wrapedreality-1280.webp'
import wrWorldsSm from '../assets/optimized/wr-worlds-640.webp'
import wrWorldsLg from '../assets/optimized/wr-worlds-1280.webp'
import wrConsolesSm from '../assets/optimized/wr-consoles-640.webp'
import wrConsolesLg from '../assets/optimized/wr-consoles-1280.webp'
import wrShelfSm from '../assets/optimized/wr-shelf-640.webp'
import wrShelfLg from '../assets/optimized/wr-shelf-1280.webp'
import wrMomentsSm from '../assets/optimized/wr-moments-640.webp'
import wrMomentsLg from '../assets/optimized/wr-moments-1280.webp'

import daybookSm from '../assets/optimized/daybook-640.webp'
import daybookLg from '../assets/optimized/daybook-1280.webp'
import dbTrackersSm from '../assets/optimized/db-trackers-640.webp'
import dbTrackersLg from '../assets/optimized/db-trackers-1280.webp'
import dbMoneySm from '../assets/optimized/db-money-640.webp'
import dbMoneyLg from '../assets/optimized/db-money-1280.webp'
import dbCalendarSm from '../assets/optimized/db-calendar-640.webp'
import dbCalendarLg from '../assets/optimized/db-calendar-1280.webp'
import dbNightSm from '../assets/optimized/db-night-640.webp'
import dbNightLg from '../assets/optimized/db-night-1280.webp'

import codeRouteSm from '../assets/optimized/coderoute-640.webp'
import codeRouteLg from '../assets/optimized/coderoute-1280.webp'
import crLessonSm from '../assets/optimized/cr-lesson-640.webp'
import crLessonLg from '../assets/optimized/cr-lesson-1280.webp'
import crEditorSm from '../assets/optimized/cr-editor-640.webp'
import crEditorLg from '../assets/optimized/cr-editor-1280.webp'

const shot = (sm, lg) => ({ sm, lg })

// The newest builds, shown as case studies in the carousel above the stacked
// windows. `accent` picks the slide's colour theme and `flow`
// is the short pipeline diagram; its last step is what you get back. A project
// that is not live yet can leave out `preview`, `video`, `demo` and `repo`.
// `serverRepo` is for a project whose API has its own repository.
export const caseStudies = [
  {
    id: 'job-hunt-copilot',
    accent: 'crimson',
    kind: 'AI job-search assistant',
    badge: 'AI agents',
    title: 'Job Hunt Copilot',
    description:
      'Enter a role and your skills, and five agents search live LinkedIn and Naukri postings, score each job against your skills and rank them — then draft the message to HR for you.',
    note: 'Runs entirely on free tiers.',
    image: shot(jobHuntSm, jobHuntLg),
    preview: '/projects/job-hunt-copilot/preview.mp4',
    video: '/projects/job-hunt-copilot/demo.mp4',
    videoLength: '1:50',
    repo: 'https://github.com/Saravanakumar1802/jobhunt-agent',
    demo: 'https://jobhunt-agent-1.onrender.com/',
    stack: ['React 19', 'FastAPI', 'LangGraph', 'LiteLLM', 'MongoDB Atlas', 'Three.js', 'GSAP'],
    flow: {
      label: '5 agents, one search',
      steps: ['Search', 'Pre-filter', 'Analyse', 'Match', 'Rank'],
      output: 'Draft to HR',
    },
    gallery: [
      { image: shot(jhcHowSm, jhcHowLg), caption: 'How it works — search, shortlist, read, rank' },
      { image: shot(jhcMatchesSm, jhcMatchesLg), caption: 'Ranked matches with skill gaps and AI reasoning' },
      { image: shot(jhcDraftSm, jhcDraftLg), caption: 'One click drafts the message to HR' },
      { image: shot(jhcTrackerSm, jhcTrackerLg), caption: 'Save jobs and track every application' },
      { image: shot(jhcUsageSm, jhcUsageLg), caption: 'Free-tier quotas and model usage, tracked live' },
    ],
  },
  {
    id: 'wrapedreality',
    accent: 'sun',
    kind: '3D game journal',
    badge: 'New · 3D + AI search',
    title: 'WrapedReality',
    description:
      'A 3D game journal for a YouTube gaming channel. Every game sits on a shelf as its real PS5, PS4 or PC case — pull one out, open it and take the disc out. AI indexes hours of playthrough video, so searching “final boss fight” lands on the exact second.',
    note: 'Search runs in your browser — nothing you type leaves the page.',
    image: shot(wrapedRealitySm, wrapedRealityLg),
    preview: '/projects/wrapedreality/preview.mp4',
    video: '/projects/wrapedreality/demo.mp4',
    videoLength: '1:42',
    repo: 'https://github.com/Saravanakumar1802/WrapedReality',
    demo: 'https://wrapedreality.netlify.app/',
    stack: ['React 19', 'Three.js', 'React Three Fiber', 'GSAP + Lenis', 'Gemini', 'Transformers.js'],
    flow: {
      label: 'From hours of video to the exact second',
      steps: ['Playthrough', 'Transcript', 'Gemini index', 'In-browser search'],
      output: 'Exact second',
    },
    gallery: [
      { image: shot(wrWorldsSm, wrWorldsLg), caption: 'Fly through a world for every genre' },
      { image: shot(wrConsolesSm, wrConsolesLg), caption: 'Each console modelled in 3D' },
      { image: shot(wrShelfSm, wrShelfLg), caption: 'Open a case on the shelf and take the disc out' },
      { image: shot(wrMomentsSm, wrMomentsLg), caption: 'Search any moment across hours of playthrough' },
    ],
  },
  {
    id: 'daybook',
    accent: 'sky',
    kind: 'Life tracker',
    badge: 'New · Full-stack rebuild',
    title: 'Daybook',
    description:
      'Money, workouts, meals, habits and tasks in one place. Type “250 lunch” or “todo call mom” and Daybook sorts it, then shows what you can still spend today.',
    note: 'The scenery follows your clock, from sunrise to a starry night.',
    image: shot(daybookSm, daybookLg),
    preview: '/projects/daybook/preview.mp4',
    video: '/projects/daybook/demo.mp4',
    videoLength: '0:43',
    repo: 'https://github.com/Saravanakumar1802/Money-Manager-frontend',
    serverRepo: 'https://github.com/Saravanakumar1802/Money-Manager-backend',
    demo: 'https://money-manager-app-saravana.netlify.app/',
    stack: ['React 19', 'TanStack Query', 'Node + Express 5', 'MongoDB', 'Zod', 'Argon2id', 'Playwright'],
    flow: {
      label: 'One typed line, sorted for you',
      steps: ['Type a line', 'Understand', 'Save', 'Add up'],
      output: 'Left to spend',
    },
    gallery: [
      { image: shot(daybookSm, daybookLg), caption: 'Type what happened — sums and categories are worked out for you' },
      { image: shot(dbTrackersSm, dbTrackersLg), caption: 'Workouts, sleep, meals and habits, one tap each' },
      { image: shot(dbMoneySm, dbMoneyLg), caption: 'What is safe to spend, with bills set aside' },
      { image: shot(dbCalendarSm, dbCalendarLg), caption: 'Every day of the month at a glance' },
      { image: shot(dbNightSm, dbNightLg), caption: 'Dark mode at night, with the stars out' },
    ],
  },
  {
    id: 'coderoute',
    accent: 'mint',
    kind: 'DSA learning platform',
    badge: 'New · 3D + code editor',
    title: 'CodeRoute',
    description:
      'Learn data structures and algorithms on a 3D mountain railway. See each idea move in a 3D lesson, then solve 159 problems in a VS Code-style editor. The route has 24 stops, and you can code in JavaScript, TypeScript, Python, Java or C++.',
    note: 'Stuck? You get hints in small steps, never the solution.',
    image: shot(codeRouteSm, codeRouteLg),
    stack: ['React 19', 'TypeScript', 'React Three Fiber', 'Monaco', 'Node + Express', 'MongoDB', 'Blender'],
    flow: {
      label: 'From first look to lasting memory',
      steps: ['3D lesson', 'Quick quiz', 'Solve', 'Review'],
      output: 'Next stop',
    },
    gallery: [
      { image: shot(codeRouteSm, codeRouteLg), caption: 'Ride the 3D route — the map always shows your next stop' },
      { image: shot(crLessonSm, crLessonLg), caption: 'See the idea move before you write any code' },
      { image: shot(crEditorSm, crEditorLg), caption: 'Solve it in a VS Code-style editor with instant tests' },
    ],
  },
]

export const projects = {
  featured: [
    {
      id: 'clipcloud',
      tier: 'flagship',
      kind: 'Video platform',
      title: 'ClipCloud',
      description:
        'A full-stack video workflow that brings publishing, discovery, and Firebase services into one connected product.',
      image: shot(clipcloudSm, clipcloudLg),
      repo: 'https://github.com/Saravanakumar1802/Youtube-Clone-Frontend',
      serverRepo: 'https://github.com/Saravanakumar1802/Youtube-Clone-Backend',
      demo: 'https://youtube-clone-saravana.netlify.app/',
      stack: ['React', 'Node.js', 'Express', 'MongoDB', 'Firebase'],
    },
    {
      id: 'openbook',
      tier: 'flagship',
      kind: 'Book platform',
      title: 'OpenBook',
      description:
        'A MERN book platform with Firebase authentication, built as independent client and server applications.',
      image: shot(openbookSm, openbookLg),
      repo: 'https://github.com/Saravanakumar1802/OpenBook-App-Client',
      serverRepo: 'https://github.com/Saravanakumar1802/OpenBook-App-Server',
      demo: 'https://openbook-app-saravana.netlify.app/',
      stack: ['MERN', 'Firebase Auth'],
    },
    {
      id: 'review-rockerz',
      tier: 'flagship',
      kind: 'Movie interface',
      title: 'Review Rockerz',
      description: 'A focused React movie-review experience shaped with hooks and Material UI.',
      image: shot(reviewRockerzSm, reviewRockerzLg),
      repo: 'https://github.com/Saravanakumar1802/Movie-Site',
      demo: 'https://movie-site-saravana.netlify.app/',
      stack: ['React', 'Hooks', 'Material-UI'],
    },
    {
      id: 'todo-app',
      tier: 'lab',
      kind: 'Task manager',
      title: 'TODO App',
      description: 'A full-stack task manager for organizing and maintaining everyday work.',
      image: shot(todoAppSm, todoAppLg),
      repo: 'https://github.com/Saravanakumar1802/Fullstack-ToDo-App-Frontend',
      serverRepo: 'https://github.com/Saravanakumar1802/Fullstack-ToDo-backend',
      demo: 'https://mern-todo-app-saravana.netlify.app/',
      stack: ['MongoDB', 'Express', 'React', 'Node.js'],
    },
    {
      id: 'portfolio',
      tier: 'lab',
      kind: 'Creative development',
      title: 'My Portfolio',
      description:
        'This site — a hand-built 3D studio in React Three Fiber with a procedural character, GSAP choreography and an OS-style interface.',
      image: shot(portfolioSm, portfolioLg),
      repo: 'https://github.com/Saravanakumar1802/Portfolio',
      demo: 'https://portfolio-saravana.netlify.app/',
      stack: ['React', 'Three.js', 'R3F', 'GSAP'],
    },
    {
      id: 'weather-api',
      tier: 'lab',
      kind: 'API experiment',
      title: 'Weather API',
      description: 'A lightweight weather lookup powered by live API data and vanilla JavaScript.',
      image: shot(weatherApiSm, weatherApiLg),
      repo: 'https://github.com/Saravanakumar1802/Weather_API',
      demo: 'https://weather-api-saravana.netlify.app/',
      stack: ['HTML', 'CSS', 'JavaScript'],
    },
    {
      id: 'link-tree',
      tier: 'lab',
      kind: 'Identity page',
      title: 'Link-Tree',
      description: 'A compact link-in-bio page that brings personal destinations into one focused interface.',
      image: shot(linkTreeSm, linkTreeLg),
      repo: 'https://github.com/Saravanakumar1802/Link-tree',
      demo: 'https://link-tree-saravana.netlify.app/',
      stack: ['HTML5', 'CSS', 'JavaScript'],
    },
    {
      id: 'quote-generator',
      tier: 'lab',
      kind: 'JavaScript experiment',
      title: 'Quote Generator',
      description: 'A small JavaScript experiment that presents a fresh random quote on demand.',
      image: shot(quoteGeneratorSm, quoteGeneratorLg),
      repo: 'https://github.com/Saravanakumar1802/Random_Quote_Generator',
      demo: 'https://quote-generator-api-saravana.netlify.app/',
      stack: ['HTML', 'CSS', 'JavaScript'],
    },
  ],
  mini: [
    {
      id: 'digital-clock',
      tier: 'lab',
      kind: 'Time utility',
      title: 'Digital Clock',
      description: 'A real-time clock built with foundational HTML, CSS, and JavaScript.',
      image: shot(digitalClockSm, digitalClockLg),
      repo: 'https://github.com/Saravanakumar1802/Digital-Clock',
      demo: 'https://digital-clock-saravana.netlify.app/',
      stack: ['HTML', 'CSS', 'JavaScript'],
    },
    {
      id: 'todo-list',
      tier: 'lab',
      kind: 'Local utility',
      title: 'Todo List',
      description: 'A lightweight task list with localStorage-backed persistence.',
      image: shot(todoListSm, todoListLg),
      repo: 'https://github.com/Saravanakumar1802/Todo-List',
      demo: 'https://todo-list-localstorage-saravana.netlify.app/',
      stack: ['JavaScript', 'localStorage'],
    },
    {
      id: 'gaming-page',
      tier: 'lab',
      kind: 'Landing page',
      title: 'Gaming Page',
      description: 'A gaming-themed landing page composed with HTML and CSS.',
      image: shot(gamingPageSm, gamingPageLg),
      repo: 'https://github.com/Saravanakumar1802/Gaming-webpage',
      demo: 'https://gaming-page-saravana.netlify.app/',
      stack: ['HTML', 'CSS'],
    },
  ],
}
