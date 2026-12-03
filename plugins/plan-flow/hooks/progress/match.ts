import type { PlanTask } from './plan'

/** Attributes a dispatch prompt to a task: the first `Task N` present in the plan, else the one task starting inside its line range. */
export function taskForDispatch(prompt: string, tasks: readonly PlanTask[]): number | undefined {
  const named = /\bTask\s+(\d+)\b/.exec(prompt)
  if (named && tasks.some(t => t.number === Number(named[1]))) return Number(named[1])
  const range = /lines?\s+(\d+)\s*[-–—]\s*(\d+)/i.exec(prompt)
  if (!range) return undefined
  const [a, b] = [Number(range[1]), Number(range[2])]
  const hits = tasks.filter(t => t.startLine >= a && t.startLine <= b)
  return hits.length === 1 ? hits[0]!.number : undefined
}

/** Attributes an executor's read of the plan at `offset` to the task whose lines contain it. */
export function taskForRead(offset: number | undefined, tasks: readonly PlanTask[]): number | undefined {
  if (offset === undefined) return undefined
  return tasks.find(t => offset >= t.startLine && offset <= t.endLine)?.number
}

export const isExecutorType = (type: string | undefined) => type !== undefined && /(^|:)plan-executor$/.test(type)

/** Paths staged by every `git add` in a compound command; flags are dropped and a leading `./` is stripped. */
export function gitAddPaths(command: string): string[] {
  return command.split(/&&|\|\||;|\|/).flatMap(part => {
    const m = /^\s*git\s+add\s+(.*)$/.exec(part)
    if (!m) return []
    const tokens = m[1]!.match(/"[^"]*"|'[^']*'|\S+/g) ?? []
    return tokens
      .map(t => t.replace(/^["']|["']$/g, ''))
      .filter(t => !t.startsWith('-'))
      .map(t => t.replace(/^\.\//, ''))
  })
}

/** The plan path named in a dispatch prompt, preferring one under `plans/`; an intent or spec beside a plan is never it. */
export function planPathIn(prompt: string): string | undefined {
  const paths = (prompt.match(/[\w./~-]+\.md\b/g) ?? []).filter(p => !/(^|\/)(intent|spec)\.md$/.test(p))
  return paths.find(p => p.includes('/plans/') || p.endsWith('/plan.md')) ?? paths[0]
}
