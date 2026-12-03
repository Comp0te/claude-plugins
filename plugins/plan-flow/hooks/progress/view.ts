import type { Run } from './run'

export type Progress = { done: number; total: number; percent: number; halted: boolean }

/** The run's committed share of its plan; `undefined` once every task is committed, which is what hides the bar. */
export function progressOf(run: Run | undefined): Progress | undefined {
  const tasks = run?.tasks.filter(t => t.inPlan) ?? []
  const done = tasks.filter(t => t.status === 'committed').length
  if (tasks.length === 0 || done === tasks.length) return undefined
  return {
    done,
    total: tasks.length,
    percent: Math.floor((done * 100) / tasks.length),
    halted: tasks.some(t => t.status === 'halted'),
  }
}

const CELLS = 20

/** One row: the bar when it fits in `columns`, else the numbers alone. */
export function barLine(p: Progress, columns: number): string {
  const filled = Math.round((p.percent / 100) * CELLS)
  const numbers = `${p.percent}% · ${p.done}/${p.total}${p.halted ? ' · halted' : ''}`
  const full = `Plan [${'█'.repeat(filled)}${'░'.repeat(CELLS - filled)}] ${numbers}`
  return full.length <= columns ? full : numbers
}
