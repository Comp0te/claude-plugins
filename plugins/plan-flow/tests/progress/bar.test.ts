import { describe, expect, test } from 'claude-code/testing'

import { session } from '../../hooks/progress/register'
import { newRun, type Run } from '../../hooks/progress/run'
import { parsePlan } from '../../hooks/progress/plan'
import { fromStored, STORE_KEY, toStored } from '../../hooks/progress/store'
import { barLine, progressOf } from '../../hooks/progress/view'
import { CWD, EXECUTOR, PLAN, PLAN_ABS, REPORT_CLEAN, expansion, harnessOf, planText, spawnInput, stop } from './fixtures'

const FILES = { [PLAN]: planText(3) }
const NEXT_PLAN = 'docs/plans/q.md'
const OK = { result: { stdout: 'ok', stderr: '' }, text: 'ok' }

function runOf(statuses: Run['tasks'][number]['status'][], at = 1000, path = PLAN_ABS): Run {
  const run = newRun(path, parsePlan(planText(statuses.length)), at)
  return { ...run, tasks: run.tasks.map((t, i) => ({ ...t, status: statuses[i]! })) }
}
const withStore = (...runs: Run[]) => ({ [STORE_KEY]: toStored(runs) })

describe('progressOf', () => {
  test('counts committed tasks against the plan, rounding down', async () => {
    expect(progressOf(runOf(['committed', 'review', 'pending']))).toEqual({ done: 1, total: 3, percent: 33, halted: false })
  })

  test('a halted task is flagged', async () => {
    expect(progressOf(runOf(['committed', 'halted']))?.halted).toBe(true)
  })

  test('tasks no longer in the plan do not count', async () => {
    const run = runOf(['committed', 'pending'])
    const orphan = { ...run.tasks[1]!, number: 9, inPlan: false, status: 'committed' as const }
    expect(progressOf({ ...run, tasks: [...run.tasks, orphan] })).toMatchObject({ done: 1, total: 2 })
  })

  test('nothing to show: no run or an empty plan', async () => {
    expect(progressOf(undefined)).toBeUndefined()
    expect(progressOf(runOf([]))).toBeUndefined()
  })

  test('every task committed is 100%', async () => {
    expect(progressOf(runOf(['committed', 'committed']))).toEqual({ done: 2, total: 2, percent: 100, halted: false })
  })
})

describe('barLine', () => {
  test('fills the bar in proportion and prints the numbers', async () => {
    expect(barLine({ done: 1, total: 4, percent: 25, halted: false }, 80)).toBe('Plan [█████░░░░░░░░░░░░░░░] 25% · 1/4')
    expect(barLine({ done: 0, total: 9, percent: 0, halted: true }, 80)).toBe('Plan [░░░░░░░░░░░░░░░░░░░░] 0% · 0/9 · halted')
  })

  test('a narrow band keeps the numbers alone', async () => {
    expect(barLine({ done: 1, total: 4, percent: 25, halted: false }, 20)).toBe('25% · 1/4')
  })
})

describe('band', () => {
  test('no run: the hook passes', async () => {
    const h = await harnessOf(FILES)
    expect(await h.render()).toEqual([])
  })

  test('starting a plan shows the bar at 0%', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    expect(await h.render()).toEqual(['Plan [░░░░░░░░░░░░░░░░░░░░] 0% · 0/3 '])
  })

  test('Hide hides the bar until the plan is started again', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    const before = h.invalidations()
    await h.press('Hide')
    expect(h.invalidations()).toBeGreaterThan(before)
    expect(await h.render()).toEqual([])
    await h.call('agent.spawn', spawnInput(EXECUTOR, `Task 1 of ${PLAN}`), { model: 'm', agentId: 'a1' })
    await h.settle()
    expect(await h.render()).toEqual([])
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    expect(await h.render()).toEqual(['Plan [░░░░░░░░░░░░░░░░░░░░] 0% · 0/3 '])
  })

  test('Hide does not carry into the next session', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    await h.press('Hide')
    const next = await harnessOf(FILES)
    await next.call('classic.UserPromptExpansion', expansion(PLAN))
    await next.settle()
    expect(await next.render()).toHaveLength(1)
  })

  test('the bar goes as soon as every task is committed, and gives way to the next plan', async () => {
    const h = await harnessOf({ [PLAN]: planText(1), [NEXT_PLAN]: planText(2) })
    await h.call('agent.spawn', spawnInput(EXECUTOR, `Task 1 of ${PLAN}`), { model: 'm', agentId: 'a1' })
    await h.settle()
    expect(await h.render()).toEqual(['Plan [░░░░░░░░░░░░░░░░░░░░] 0% · 0/1 '])
    await h.call('classic.SubagentStop', stop('a1', REPORT_CLEAN))
    h.commit('abc1234', ['src/a.ts'])
    await h.call('tool.call', { tool: 'Bash', command: 'git commit -am done' }, OK)
    await h.settle()
    expect(session.run).toBeUndefined()
    expect(await h.render()).toEqual([])
    expect(fromStored(h.store.get(STORE_KEY))[0]?.tasks[0]?.status).toBe('committed')
    await h.call('classic.UserPromptExpansion', expansion(NEXT_PLAN))
    await h.settle()
    expect(await h.render()).toEqual(['Plan [░░░░░░░░░░░░░░░░░░░░] 0% · 0/2 '])
  })

  test('a follow-up executor sent after the plan completed does not bring the bar back', async () => {
    const h = await harnessOf({ [PLAN]: planText(1) })
    await h.call('agent.spawn', spawnInput(EXECUTOR, `Task 1 of ${PLAN}`), { model: 'm', agentId: 'a1' })
    await h.settle()
    await h.call('classic.SubagentStop', stop('a1', REPORT_CLEAN))
    h.commit('abc1234', ['src/a.ts'])
    await h.call('tool.call', { tool: 'Bash', command: 'git commit -am done' }, OK)
    await h.settle()
    await h.call('agent.spawn', spawnInput(EXECUTOR, `Plan: ${PLAN}. Fix the bug found in Task 1.`), { model: 'm', agentId: 'fix' })
    await h.settle()
    expect(await h.render()).toEqual([])
    expect(fromStored(h.store.get(STORE_KEY))[0]?.tasks[0]).toMatchObject({ status: 'committed', commitSha: 'abc1234' })
  })

  test('writing a new plan removes the bar of one that stopped partway', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    await h.call('tool.call', { tool: 'Skill', skill: 'plan-flow:writing-implementation-plans', args: '' }, OK)
    await h.settle()
    expect(await h.render()).toEqual([])
    expect(fromStored(h.store.get(STORE_KEY)).map(r => r.planPath)).toEqual([PLAN_ABS])
  })

  test('the plan-writing command removes the bar too', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    await h.call('classic.UserPromptExpansion', expansion('add search', 'plan-flow:writing-implementation-plans'))
    await h.settle()
    expect(await h.render()).toEqual([])
  })

  test('yields to a survey', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    expect(await h.render({ hasSurvey: true })).toEqual([])
  })

  test('a stored run from an earlier session is not drawn', async () => {
    const h = await harnessOf(FILES, {}, false, false, withStore(runOf(['committed', 'pending', 'pending'])))
    expect(await h.render()).toEqual([])
  })

  test('draws the error under the bar', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    session.error = 'boom'
    expect((await h.render()).at(-1)).toBe('plan progress error: boom')
  })

  test('off: nothing drawn', async () => {
    const h = await harnessOf(FILES, { progressBar: 'off' })
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    expect(await h.render()).toEqual([])
  })

  test('a render writes nothing', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    const sets = h.sets()
    const before = JSON.stringify(session)
    await h.render()
    await h.settle()
    expect(h.sets()).toBe(sets)
    expect(JSON.stringify(session)).toBe(before)
  })
})

describe('persistence', () => {
  test('events, then a second of clock, write runs to the store', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    const stored = h.store.get(STORE_KEY) as { version: number; runs: Run[] }
    expect(stored.version).toBe(1)
    expect(stored.runs.map(r => r.planPath)).toEqual([PLAN_ABS])
    expect(h.delays).toContain(1000)
  })

  test('a second redraw inside the second arms no second write', async () => {
    const h = await harnessOf(FILES)
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    const armed = () => h.delays.filter(ms => ms === 1000).length
    const before = armed()
    await h.call('agent.spawn', { subagentType: EXECUTOR, prompt: `Task 1 of ${PLAN}` }, { model: 'm', agentId: 'a1' })
    await h.call('tool.call', { tool: 'Bash', command: 'ls', agentId: 'a1' }, { result: { stdout: '', stderr: '' }, text: '' })
    expect(armed() - before).toBe(1)
  })

  test('bounded: the 7th run leaves the 5 newest', async () => {
    const six = [1, 2, 3, 4, 5, 6].map(n => runOf(['pending'], n * 10, `/old/${n}.md`))
    const h = await harnessOf({ ...FILES, [NEXT_PLAN]: planText(1) }, {}, false, false, withStore(...six))
    await h.call('classic.UserPromptExpansion', expansion(NEXT_PLAN))
    await h.settle()
    const paths = fromStored(h.store.get(STORE_KEY)).map(r => r.planPath)
    expect(paths).toHaveLength(5)
    expect(paths).toContain(`${CWD}/${NEXT_PLAN}`)
    expect(paths).not.toContain('/old/1.md')
  })

  test('a corrupt store is ignored', async () => {
    const h = await harnessOf(FILES, {}, false, false, { [STORE_KEY]: 'x' })
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    expect(session.run?.tasks).toHaveLength(3)
  })

  test('the same plan again resumes its stored run, and the bar starts from it', async () => {
    const h = await harnessOf(FILES, {}, false, false, withStore(runOf(['committed', 'review', 'halted'])))
    await h.call('classic.UserPromptExpansion', expansion(PLAN))
    await h.settle()
    expect(session.run!.tasks.map(t => t.status)).toEqual(['committed', 'review', 'halted'])
    expect(await h.render()).toEqual(['Plan [███████░░░░░░░░░░░░░] 33% · 1/3 · halted '])
  })
})
