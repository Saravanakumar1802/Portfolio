// What gets typed on the main monitor. Short enough that a whole file fits on
// screen, in lines of at most 49 letters; each finished file is "run" in the
// terminal beside it.
export const FILES = [
  {
    name: 'analyse.js',
    language: 'js',
    text: `import { extract } from './ai/documents'
import { Contract, isRisky } from './schemas'

// Contract analysis: PDF in, insight out
export async function analyse(pdf) {
  const text = await readPdf(pdf)
  const data = await extract(text, Contract)

  return {
    parties: data.parties,
    renewal: data.renewalDate,
    risks: data.clauses.filter(isRisky),
    summary: await summarise(data),
  }
}`,
    run: [
      '$ npm test',
      ['✓', 'reads a scanned contract'],
      ['✓', 'flags risky clauses'],
      ['✓', 'summary stays under 90 words'],
      '3 passed',
    ],
  },
  {
    name: 'copilot.py',
    language: 'py',
    text: `# Job Hunt Copilot: five agents, one search
graph = StateGraph(JobSearch)

graph.add_node('search', search_postings)
graph.add_node('prefilter', drop_mismatches)
graph.add_node('analyse', read_posting)
graph.add_node('match', score_against_skills)
graph.add_node('rank', rank_by_fit)

for a, b in pairwise(STEPS):
    graph.add_edge(a, b)
copilot = graph.compile()

async def hunt(role, skills):
    wish = {'role': role, 'skills': skills}
    return await copilot.ainvoke(wish)`,
    run: [
      '$ pytest -q',
      ['✓', 'search → rank in order'],
      ['✓', 'no duplicate postings'],
      ['✓', 'draft mentions the skill gap'],
      '3 passed',
    ],
  },
  {
    name: 'Studio.jsx',
    language: 'js',
    text: `// This room, in code
export function Studio({ world }) {
  const stage = useStage(world)

  useFrame(({ camera }, delta) => {
    stage.rain.fall(delta)
    stage.lamp.flicker(delta)
    saravana.lookAt(camera)
  })

  return (
    <group onClick={() => stage.lamp.toggle()}>
      <primitive object={stage.room} />
    </group>
  )
}`,
    run: ['$ npm run build', ['✓', 'room.glb packed'], ['✓', 'light maps packed'], ['✓', 'no layout shift'], 'ready'],
  },
]
