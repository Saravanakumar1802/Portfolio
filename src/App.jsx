import { useEffect, useRef } from 'react'
import Chrome from './components/layout/Chrome'
import Footer from './components/layout/Footer'
import Hero from './components/sections/Hero'
import About from './components/sections/About'
import Experience from './components/sections/Experience'
import Projects from './components/sections/Projects'
import Skills from './components/sections/Skills'
import Contact from './components/sections/Contact'
import Waypoint from './components/ui/Waypoint'
import WorldLayer from './components/world/WorldLayer'
import { useReducedMotion } from './hooks/useMediaQuery'
import { restOffscreen } from './lib/restOffscreen'

export default function App() {
  const reducedMotion = useReducedMotion()
  const main = useRef(null)
  useEffect(() => restOffscreen(main.current), [])
  return (
    <>
      <a
        href="#main"
        className="sr-only-focusable fixed left-4 top-4 z-[200] rounded-lg bg-ink px-4 py-2 font-semibold text-midnight"
      >
        Skip to content
      </a>
      <WorldLayer reducedMotion={reducedMotion} />
      <Chrome />
      {/* Clicks between the sections reach the 3D world behind the page. */}
      <main
        ref={main}
        id="main"
        className="pointer-events-none relative z-10 [&>section:not(#home)]:pointer-events-auto"
      >
        <Hero />
        <Waypoint to="about" className="h-[55svh]" />
        <About />
        <Waypoint to="experience" />
        <Experience />
        <Waypoint to="work" />
        <Projects />
        <Waypoint to="skills" />
        <Skills />
        <Waypoint to="contact" />
        <Contact />
      </main>
      <Footer />
    </>
  )
}
