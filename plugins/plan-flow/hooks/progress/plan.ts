/** One `### Task N: Title` section of a plan; line bounds are 1-based and inclusive. */
export type PlanTask = {
  number: number
  title: string
  startLine: number
  endLine: number
}

const HEADING = /^###\s+Task\s+(\d+)\s*:\s*(.+?)\s*$/
const FENCE = /^\s*(```|~~~)/

/** Reads the plan template's task sections; a plan without `### Task N:` headings yields `[]`. */
export function parsePlan(text: string): PlanTask[] {
  const lines = text.split('\n')
  const tasks: PlanTask[] = []
  let current: PlanTask | undefined
  let inFence = false

  lines.forEach((line, i) => {
    const n = i + 1
    if (FENCE.test(line)) inFence = !inFence
    if (inFence) return
    const heading = HEADING.exec(line)
    if (heading && !tasks.some(t => t.number === Number(heading[1]))) {
      if (current) current.endLine = n - 1
      current = { number: Number(heading[1]), title: heading[2]!, startLine: n, endLine: lines.length }
      tasks.push(current)
      return
    }
    if (/^##\s/.test(line) && current) { current.endLine = n - 1; current = undefined }
  })
  return tasks
}
