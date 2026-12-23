import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// React gets its own chunk: otherwise Rollup pulls it into the lazy 3D
// chunks and the entry would have to load them up front.
const vendorChunk = (id) => {
  // Vite/Rollup runtime helpers (e.g. the dynamic-import preloader).
  if (id.startsWith('\0')) return 'runtime'
  if (!id.includes('node_modules')) return undefined
  if (/\/node_modules\/(react|react-dom|scheduler|@babel\/runtime)\//.test(id)) return 'react'
  if (id.includes('/three/')) return 'three'
  if (id.includes('@react-three') || id.includes('three-stdlib')) return 'r3f'
  if (id.includes('/gsap/')) return 'gsap'
  return undefined
}

// The loader in index.html should not wait for the stylesheet, and the 3D code
// should not wait until the page runs and asks for it.
const quickStart = {
  name: 'quick-start',
  apply: 'build',
  transformIndexHtml: {
    order: 'post',
    handler(html, { bundle }) {
      const world = Object.values(bundle).find((chunk) => chunk.isDynamicEntry && chunk.name === 'World')
      const [sheet] = html.match(/ *<link rel="stylesheet"[^>]*>\n/)
      const page = '    <div id="root">'
      return {
        html: html.replace(sheet, '').replace(page, sheet + page),
        tags: [world.fileName, ...world.imports]
          .filter((file) => !html.includes(file))
          .map((file) => ({
            tag: 'link',
            attrs: { rel: 'modulepreload', crossorigin: true, href: `/${file}` },
            injectTo: 'head',
          })),
      }
    },
  },
}

export default defineConfig({
  plugins: [react(), tailwindcss(), quickStart],
  // Meshes, gzipped (see src/three/world/assets.js).
  assetsInclude: ['**/*.glbz'],
  build: {
    target: 'es2022',
    // three.js is ~1 MB minified; it is a lazy chunk fetched behind the loader.
    chunkSizeWarningLimit: 1100,
    rollupOptions: {
      output: { manualChunks: vendorChunk },
    },
  },
})
