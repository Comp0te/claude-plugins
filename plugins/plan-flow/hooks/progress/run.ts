import type { PlanTask } from './plan'
import type { ExecutorOutcome } from './report'

export type TaskStatus = 'pending' | 'executing' | 'review' | 'committed' | 'halted'

export type TaskRun = {
  number: number
  title: string
  inPlan: boolean
  status: TaskStatus
  executorId?: string
  startedAt?: number
  finishedAt?: number
  reason?: string
  readyPaths: string[]
  commitSha?: string
}

export type Run = {
  planPath: string
  tasks: TaskRun[]
  /** Executors whose dispatch named no task yet, by agent id. */
  unmatched: Record<string, { startedAt: number }>
  unassignedCommits: string[]
  updatedAt: number
}

const touch = (run: Run, now: number, patch: Partial<Run>): Run => ({ ...run, ...patch, updatedAt: now })
const mapTask = (run: Run, n: number, fn: (t: TaskRun) => TaskRun) => run.tasks.map(t => (t.number === n ? fn(t) : t))
const taskOf = (run: Run, agentId: string) => run.tasks.find(t => t.executorId === agentId && t.status === 'executing')
const strip = (p: string) => p.replace(/^\.\//, '')
const fresh = (p: PlanTask): TaskRun => ({
  number: p.number, title: p.title, inPlan: true, status: 'pending', readyPaths: [],
})

export const isKnownExecutor = (run: Run, agentId: string) =>
  taskOf(run, agentId) !== undefined || agentId in run.unmatched

export const newRun = (planPath: string, plan: readonly PlanTask[], now: number): Run =>
  ({ planPath, tasks: plan.map(fresh), unmatched: {}, unassignedCommits: [], updatedAt: now })

export function withPlan(run: Run, plan: readonly PlanTask[], now: number): Run {
  const kept = plan.map(p => {
    const old = run.tasks.find(t => t.number === p.number)
    return old ? { ...old, title: p.title, inPlan: true } : fresh(p)
  })
  const orphans = run.tasks
    .filter(t => !plan.some(p => p.number === t.number) && t.status !== 'pending')
    .map(t => ({ ...t, inPlan: false }))
  return touch(run, now, { tasks: [...kept, ...orphans] })
}

/** A committed task is never started again: a later executor naming it is a follow-up, tracked as unmatched. */
const startable = (run: Run, n: number) => run.tasks.some(t => t.number === n && t.status !== 'committed')

const start = (t: TaskRun, agentId: string, startedAt: number): TaskRun => ({
  ...t, status: 'executing', executorId: agentId, startedAt, finishedAt: undefined, reason: undefined,
})

export function executorSpawned(run: Run, agentId: string, task: number | undefined, now: number): Run {
  if (task === undefined || !startable(run, task)) {
    return touch(run, now, { unmatched: { ...run.unmatched, [agentId]: { startedAt: now } } })
  }
  return touch(run, now, { tasks: mapTask(run, task, t => start(t, agentId, now)) })
}

export function executorMatched(run: Run, agentId: string, task: number, now: number): Run {
  const early = run.unmatched[agentId]
  if (!early || !startable(run, task)) return run
  const { [agentId]: _, ...unmatched } = run.unmatched
  return touch(run, now, { unmatched, tasks: mapTask(run, task, t => start(t, agentId, early.startedAt)) })
}

export function executorFinished(run: Run, agentId: string, outcome: ExecutorOutcome, now: number): Run {
  const task = taskOf(run, agentId)
  if (!task) {
    if (!(agentId in run.unmatched)) return run
    const { [agentId]: _, ...unmatched } = run.unmatched
    return touch(run, now, { unmatched })
  }
  const reason = outcome.kind === 'review' ? undefined : outcome.reason
  return touch(run, now, {
    tasks: mapTask(run, task.number, t => ({ ...t, status: outcome.kind, reason, readyPaths: outcome.readyPaths, finishedAt: now })),
  })
}

const covers = (ready: string, file: string) => {
  const p = ready.replace(/\/\.?$/, '')
  return p === '' || p === '.' || file === p || file.startsWith(`${p}/`)
}

/**
 * Credits a main-loop commit to the task in review whose ready paths its files cover: every ready path when that
 * singles one out, else any. The only task in review takes it unclaimed only when its report named no paths.
 * `resolve` puts a ready path in the same form as `files`.
 */
export function mainCommitted(run: Run, sha: string, files: readonly string[], now: number, resolve = (p: string) => p): Run {
  const inReview = run.tasks.filter(t => t.status === 'review')
  const touched = (p: string) => files.some(f => covers(resolve(strip(p)), f))
  const any = inReview.filter(t => t.readyPaths.some(touched))
  const all = any.filter(t => t.readyPaths.every(touched))
  const unnamed = inReview.length === 1 && inReview[0]!.readyPaths.length === 0 ? inReview[0] : undefined
  const target = all.length === 1 ? all[0] : any.length === 1 ? any[0] : any.length === 0 ? unnamed : undefined
  if (!target) return touch(run, now, { unassignedCommits: [...run.unassignedCommits, sha] })
  return touch(run, now, { tasks: mapTask(run, target.number, t => ({ ...t, status: 'committed', commitSha: sha })) })
}
