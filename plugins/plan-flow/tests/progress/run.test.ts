import { describe, expect, test } from 'claude-code/testing'

import type { PlanTask } from '../../hooks/progress/plan'
import {
  executorFinished,
  executorMatched,
  executorSpawned,
  mainCommitted,
  newRun,
  withPlan,
} from '../../hooks/progress/run'

const pt = (number: number, title = `T${number}`): PlanTask => ({ number, title, startLine: 1, endLine: 2 })
const plan = [pt(1), pt(2), pt(3)]
const base = () => newRun('plan.md', plan, 0)
const task = (r: ReturnType<typeof base>, n: number) => r.tasks.find(t => t.number === n)!
const review = (paths: string[]) => ({ kind: 'review' as const, readyPaths: paths })

describe('run reducer', () => {
  test('new run: all pending', async () => {
    expect(base().tasks.map(t => t.status)).toEqual(['pending', 'pending', 'pending'])
  })

  test('dispatch executes the task', async () => {
    const run = executorSpawned(base(), 'a1', 2, 5)
    expect(task(run, 2)).toMatchObject({ status: 'executing', executorId: 'a1', startedAt: 5 })
  })

  test('dispatch not matched is tracked in unmatched', async () => {
    const run = executorSpawned(base(), 'a1', undefined, 5)
    expect(run.unmatched).toEqual({ a1: { startedAt: 5 } })
    expect(run.tasks.map(t => t.status)).toEqual(['pending', 'pending', 'pending'])
  })

  test('late match carries the start time over', async () => {
    let run = executorSpawned(base(), 'a1', undefined, 5)
    run = executorMatched(run, 'a1', 2, 9)
    expect(task(run, 2)).toMatchObject({ status: 'executing', startedAt: 5 })
    expect('a1' in run.unmatched).toBe(false)
  })

  test('a follow-up dispatch naming a committed task leaves it committed', async () => {
    const committed = mainCommitted(executorFinished(executorSpawned(base(), 'a1', 2, 5), 'a1', review([]), 6), 'c2', ['x.ts'], 7)
    const named = executorSpawned(committed, 'fix', 2, 8)
    expect(task(named, 2)).toMatchObject({ status: 'committed', executorId: 'a1', commitSha: 'c2' })
    expect('fix' in named.unmatched).toBe(true)
    const read = executorMatched(executorSpawned(committed, 'fix', undefined, 8), 'fix', 2, 9)
    expect(task(read, 2)).toMatchObject({ status: 'committed', executorId: 'a1' })
  })

  test('unknown agent returns the same object', async () => {
    const run = executorSpawned(base(), 'a1', 2, 5)
    expect(executorFinished(run, 'zz', review([]), 6) === run).toBe(true)
    expect(executorMatched(run, 'zz', 2, 6) === run).toBe(true)
  })

  test('finish to review stores paths and finish time', async () => {
    const run = executorFinished(executorSpawned(base(), 'a1', 2, 5), 'a1', review(['a.ts']), 9)
    expect(task(run, 2)).toMatchObject({ status: 'review', finishedAt: 9, readyPaths: ['a.ts'] })
  })

  test('finish to halted stores the reason', async () => {
    const run = executorFinished(
      executorSpawned(base(), 'a1', 2, 5), 'a1', { kind: 'halted', reason: 'frozen', readyPaths: [] }, 9)
    expect(task(run, 2)).toMatchObject({ status: 'halted', reason: 'frozen' })
  })

  test('finish twice returns the same object', async () => {
    const done = executorFinished(executorSpawned(base(), 'a1', 2, 5), 'a1', review([]), 9)
    expect(executorFinished(done, 'a1', review([]), 10) === done).toBe(true)
  })

  test('unmatched executor finishing is removed without task changes', async () => {
    const run = executorFinished(executorSpawned(base(), 'a1', undefined, 5), 'a1', review([]), 9)
    expect(run.unmatched).toEqual({})
    expect(run.tasks.map(t => t.status)).toEqual(['pending', 'pending', 'pending'])
  })

  test('re-dispatch clears the reason', async () => {
    let run = executorSpawned(base(), 'a1', 2, 5)
    run = executorFinished(run, 'a1', { kind: 'halted', reason: 'r', readyPaths: [] }, 7)
    run = executorSpawned(run, 'a2', 2, 8)
    expect(task(run, 2)).toMatchObject({ status: 'executing', executorId: 'a2', reason: undefined })
  })

  test('commit with one task in review commits it', async () => {
    const run = mainCommitted(executorFinished(executorSpawned(base(), 'a1', 2, 5), 'a1', review(['a.ts']), 6), 'abc1234def', ['a.ts', 'b.ts'], 8)
    expect(task(run, 2)).toMatchObject({ status: 'committed', commitSha: 'abc1234def' })
  })

  const twoInReview = () => {
    let run = executorFinished(executorSpawned(base(), 'a2', 2, 1), 'a2', review(['two.ts', 'shared.json']), 2)
    run = executorFinished(executorSpawned(run, 'a3', 3, 3), 'a3', review(['./three.ts', 'shared.json']), 4)
    return run
  }

  test('commit with two in review: files decide', async () => {
    const run = mainCommitted(twoInReview(), 'sha3', ['three.ts'], 6)
    expect(task(run, 3).status).toBe('committed')
    expect(task(run, 2).status).toBe('review')
  })

  test('commit with two in review: the task whose every ready path it holds wins over a shared file', async () => {
    const run = mainCommitted(twoInReview(), 'sha2', ['two.ts', 'shared.json'], 6)
    expect([task(run, 2).status, task(run, 3).status]).toEqual(['committed', 'review'])
  })

  test('commit with two in review: ambiguous or unrelated files are unassigned', async () => {
    const both = mainCommitted(twoInReview(), 's', ['shared.json'], 6)
    expect([task(both, 2).status, task(both, 3).status]).toEqual(['review', 'review'])
    expect(both.unassignedCommits).toEqual(['s'])
    const neither = mainCommitted(twoInReview(), 's', ['x.ts'], 6)
    expect([task(neither, 2).status, task(neither, 3).status]).toEqual(['review', 'review'])
    expect(neither.unassignedCommits).toEqual(['s'])
  })

  test('a ready directory or `.` covers the files beneath it', async () => {
    const dir = executorFinished(executorSpawned(base(), 'a1', 2, 1), 'a1', review(['packages/dash/test/']), 2)
    expect(task(mainCommitted(dir, 's', ['packages/dash/test/a.test.ts'], 3), 2).status).toBe('committed')
    expect(task(mainCommitted(dir, 's', ['packages/dash/testing.ts'], 3), 2).status).toBe('review')
    const all = executorFinished(executorSpawned(base(), 'a1', 2, 1), 'a1', review(['.']), 2)
    expect(task(mainCommitted(all, 's', ['any/file.ts'], 3), 2).status).toBe('committed')
  })

  test('the only task in review takes an unclaimed commit only when its report named no paths', async () => {
    const unnamed = executorFinished(executorSpawned(base(), 'a1', 2, 1), 'a1', review([]), 2)
    expect(task(mainCommitted(unnamed, 's', ['x.ts'], 3), 2).status).toBe('committed')
    const named = executorFinished(executorSpawned(base(), 'a1', 2, 1), 'a1', review(['a.ts']), 2)
    expect(task(mainCommitted(named, 's', ['x.ts'], 3), 2).status).toBe('review')
  })

  test('commit with none in review is unassigned', async () => {
    const run = mainCommitted(base(), 'abc', [], 1)
    expect(run.unassignedCommits).toEqual(['abc'])
  })

  test('plan amended: add, retitle, drop pending, keep executing as not in plan', async () => {
    let run = executorSpawned(newRun('p.md', [pt(1), pt(2), pt(3)], 0), 'a1', 1, 1)
    run = withPlan(run, [pt(2, 'New title'), pt(4)], 2)
    expect(run.tasks.map(t => t.number).sort()).toEqual([1, 2, 4])
    expect(task(run, 4).status).toBe('pending')
    expect(task(run, 2).title).toBe('New title')
    expect(run.tasks.some(t => t.number === 3)).toBe(false)
    expect(task(run, 1)).toMatchObject({ status: 'executing', inPlan: false })
  })
})
