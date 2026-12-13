import type { AgentSpawnInput, AgentSpawnResult, EngineInterface, Register, ToolCallInput, ToolCallResult } from 'claude-code'

import { isExecutorType, planPathIn, taskForDispatch, taskForRead } from './match'
import { optionsOf, type ProgressOptions } from './options'
import { parsePlan, type PlanTask } from './plan'
import { parseReport } from './report'
import {
  executorFinished,
  executorMatched,
  executorSpawned,
  isKnownExecutor,
  mainCommitted,
  newRun,
  withPlan,
  type Run,
} from './run'
import { STORE_KEY, fromStored, toStored } from './store'
import { barLine, progressOf } from './view'

type Dollar = EngineInterface

/** The observed run, in memory; hooks only write it after the engine's own result is in hand. */
export const session = {
  run: undefined as Run | undefined,
  plan: [] as PlanTask[],
  cwd: '',
  error: undefined as string | undefined,
  /** Runs read from the store at session start, kept current as they are written back. */
  stored: [] as Run[],
  /** Set by the bar's Hide button; starting the plan again clears it. */
  hidden: false,
  persistArmed: false,
  /** The HEAD last seen (`''` in a repository with no commit yet), and the queue that reads it so two reads never overlap. */
  head: undefined as string | undefined,
  headRead: Promise.resolve(),
}

let opts: ProgressOptions = optionsOf({})

/** Asks for the bar to be drawn again, and arms the write of runs to the store when none is pending. */
export const redraw = ($: Dollar) => {
  armPersist($)
  $.ui.invalidate('ui.render')
}

const PERSIST_DELAY_MS = 1000

function armPersist($: Dollar) {
  if (session.persistArmed) return
  session.persistArmed = true
  $.clock.after(PERSIST_DELAY_MS, () => {
    session.persistArmed = false
    if (session.run) save($, session.run)
  })
}

function save($: Dollar, run: Run) {
  const saved = toStored([...session.stored.filter(r => r.planPath !== run.planPath), run])
  session.stored = saved.runs
  $.store.set(STORE_KEY, saved).catch((error: unknown) => {
    session.error = failure(error)
    safeRedraw($)
  })
}

/** Stores the run and lets go of it, so the bar goes and the next plan executed gets a run of its own. */
function closeRun($: Dollar) {
  const run = session.run
  if (!run) return
  save($, run)
  session.run = undefined
  session.plan = []
  session.hidden = false
}

const isComplete = (run: Run | undefined) => {
  const p = progressOf(run)
  return p !== undefined && p.done === p.total
}

/** Room the Hide button and its gap take from the bar's row. */
const HIDE_COLUMNS = 9

const EXECUTE_PLAN = /(^|:)execute-plan$/
const WRITE_PLAN = /(^|:)writing-implementation-plans$/
const HANDBACK = 'SubagentHandback'

type AgentResult = { status?: string; agentId?: string; content?: { text: string }[] }
const recordOf = <T,>(value: unknown) => (typeof value === 'object' && value !== null ? (value as T) : undefined)

const resolvePath = (path: string) => {
  const clean = path.replace(/^\.\//, '')
  return clean.startsWith('/') || clean.startsWith('~') || session.cwd === '' ? clean : `${session.cwd.replace(/\/+$/, '')}/${clean}`
}

const safeRedraw = ($: Dollar) => {
  try {
    redraw($)
  } catch {
    // a failed redraw must not reach the hook's caller
  }
}

const failure = (error: unknown) => (error instanceof Error ? error.message : String(error))

/** Redraws after the run changed, closing it first once every task is committed. */
function changed($: Dollar, before: Run | undefined) {
  if (session.run === before) return
  if (isComplete(session.run)) closeRun($)
  safeRedraw($)
}

function watch($: Dollar, observe: () => void) {
  const before = session.run
  try {
    observe()
  } catch (error) {
    session.error = failure(error)
    safeRedraw($)
  }
  changed($, before)
}

function schedule($: Dollar, fn: () => Promise<unknown> | unknown) {
  $.clock.after(0, () => {
    void (async () => {
      const before = session.run
      try {
        await fn()
      } catch (error) {
        session.error = failure(error)
        safeRedraw($)
      }
      changed($, before)
    })()
  })
}

async function startRun($: Dollar, arg: string): Promise<boolean> {
  if (session.hidden) {
    session.hidden = false
    safeRedraw($)
  }
  if (session.run) return true
  const raw = arg.trim().replace(/^["']|["']$/g, '').replace(/^(file:(\/\/)?|@)/, '')
  if (raw === '') return false
  const given = resolvePath(raw)
  const path = /\.md$/i.test(given) ? given : `${given.replace(/\/+$/, '')}/plan.md`
  if (!(await $.fs.exists(path))) return false
  const plan = parsePlan(String(await $.fs.read(path)))
  if (session.run) return true
  const earlier = session.stored.find(r => r.planPath === path)
  session.plan = plan
  session.run = earlier ? withPlan(earlier, plan, Date.now()) : newRun(path, plan, Date.now())
  await readHead($)
  return true
}

async function rereadPlan($: Dollar) {
  const path = session.run?.planPath
  if (path === undefined) return
  const plan = parsePlan(String(await $.fs.read(path)))
  if (!session.run) return
  session.plan = plan
  session.run = withPlan(session.run, plan, Date.now())
}

const COMMITS_READ = 20

async function headOf($: Dollar) {
  const { exitCode, stdout } = await $.process.run(['git', 'rev-parse', '--show-toplevel', 'HEAD'])
  const [root, sha] = stdout.trim().split('\n')
  if (!root || !sha) return undefined
  if (exitCode === 0) return { root, sha }
  // A repository with no commit yet echoes HEAD back unresolved.
  return sha === 'HEAD' ? { root, sha: '' } : undefined
}

/** Credits every commit since the HEAD last seen, all of them when none was; a HEAD that is not a descendant of it only resets the mark. */
function readHead($: Dollar) {
  const read = session.headRead.then(async () => {
    const was = session.head
    const head = await headOf($)
    session.head = head?.sha
    if (was === undefined || head === undefined || head.sha === was || head.sha === '' || !session.run) return
    if (was !== '') {
      const descends = await $.process.run(['git', 'merge-base', '--is-ancestor', was, head.sha])
      if (descends.exitCode !== 0) return
    }
    const range = was === '' ? head.sha : `${was}..${head.sha}`
    const log = await $.process.run(['git', 'log', '--name-only', '--format=@%H', `-n${COMMITS_READ}`, range])
    if (log.exitCode !== 0) return
    const commits = log.stdout.split(/^@/m).filter(c => c.trim() !== '').reverse()
    for (const commit of commits) {
      const [sha, ...files] = commit.split('\n').map(l => l.trim()).filter(l => l !== '')
      const absolute = files.map(f => `${head.root}/${f}`)
      if (session.run) session.run = mainCommitted(session.run, sha!, absolute, Date.now(), resolvePath)
    }
  })
  session.headRead = read.catch(() => {})
  return read
}

function observeToolCall($: Dollar, e: ToolCallInput, r: ToolCallResult) {
  const run = session.run
  const result: unknown = r.result
  if (e.tool === 'Skill' && WRITE_PLAN.test(String(e.skill))) {
    closeRun($)
    return
  }
  if (!run) {
    if (e.tool === 'Skill' && EXECUTE_PLAN.test(String(e.skill))) {
      schedule($, () => startRun($, String(e.args ?? '')))
    }
    return
  }

  if (e.agentId !== undefined) {
    if (!isKnownExecutor(run, e.agentId)) return
    const now = Date.now()
    let next = run
    if (e.tool === 'Read' && resolvePath(e.file_path) === run.planPath) {
      const task = taskForRead(e.offset, session.plan)
      if (task !== undefined && e.agentId in next.unmatched) next = executorMatched(next, e.agentId, task, now)
    }
    // A background executor reports through this call, so neither its Agent result nor its SubagentStop carries the report.
    const handback = (e.tool as string) === HANDBACK ? (e as { message?: unknown }).message : undefined
    if (typeof handback === 'string') next = executorFinished(next, e.agentId, parseReport(handback), now)
    session.run = next
    return
  }

  if (e.tool === 'Bash') {
    // Read after every call, not only `git commit`: heredocs, `-q`, scripts and cherry-picks all move HEAD unseen.
    schedule($, () => readHead($))
  } else if ((e.tool === 'Edit' || e.tool === 'Write') && resolvePath(e.file_path) === run.planPath) {
    schedule($, () => rereadPlan($))
  } else if (e.tool === 'Agent') {
    const agent = recordOf<AgentResult>(result)
    if (agent?.status === 'completed' && agent.agentId !== undefined && isKnownExecutor(run, agent.agentId)) {
      const report = (agent.content ?? []).map(c => c.text).join('\n')
      session.run = executorFinished(run, agent.agentId, parseReport(report), Date.now())
    }
  }
}

function observeSpawn($: Dollar, e: AgentSpawnInput, r: AgentSpawnResult) {
  if (!isExecutorType(e.subagentType) || r.agentId === undefined) return
  const agentId = r.agentId
  const apply = () => {
    if (session.run) session.run = executorSpawned(session.run, agentId, taskForDispatch(e.prompt, session.plan), Date.now())
  }
  if (session.run) {
    apply()
    schedule($, () => rereadPlan($))
    return
  }
  const path = planPathIn(e.prompt)
  if (path === undefined) return
  schedule($, async () => {
    if (await startRun($, path)) apply()
  })
}

function observeStop(e: { agent_id: string; agent_type: string; last_assistant_message?: string }) {
  const run = session.run
  if (!run || !isExecutorType(e.agent_type) || !e.last_assistant_message || !isKnownExecutor(run, e.agent_id)) return
  session.run = executorFinished(run, e.agent_id, parseReport(e.last_assistant_message), Date.now())
}

export const register: Register = (on, options) => {
  opts = optionsOf(options)
  const active = () => opts.enabled

  on('session.start', async ($, e, next) => {
    const result = await next(e)
    session.run = undefined
    session.plan = []
    session.error = undefined
    session.cwd = e.cwd
    session.stored = []
    session.hidden = false
    session.persistArmed = false
    session.head = undefined
    session.headRead = Promise.resolve()
    if (active()) {
      try {
        session.stored = fromStored(await $.store.get(STORE_KEY))
      } catch (error) {
        session.error = failure(error)
      }
    }
    return result
  })

  on('tool.call', async ($, e, next) => {
    const result = await next(e)
    if (active()) watch($, () => observeToolCall($, e, result))
    return result
  })

  on('agent.spawn', async ($, e, next) => {
    const result = await next(e)
    if (active()) watch($, () => observeSpawn($, e, result))
    return result
  })

  on('classic.UserPromptExpansion', async ($, e, next) => {
    const result = await next(e)
    if (active() && EXECUTE_PLAN.test(e.command_name)) {
      if (session.cwd === '') session.cwd = e.cwd
      watch($, () => schedule($, () => startRun($, e.command_args)))
    }
    if (active() && WRITE_PLAN.test(e.command_name)) watch($, () => closeRun($))
    return result
  })

  on('classic.SubagentStop', async ($, e, next) => {
    const result = await next(e)
    if (active()) watch($, () => observeStop(e))
    return result
  })

  on('ui.render', { component: 'AbovePrompt' }, ($, e, next) => {
    const progress = active() && !session.hidden && !e.props.hasSurvey ? progressOf(session.run) : undefined
    if (!progress) return next(e)
    const { Box, Button, Text } = $.ui.resolve(e)
    const hide = () => {
      session.hidden = true
      safeRedraw($)
    }
    return (
      <Box flexDirection="column">
        <Box>
          <Text color={progress.halted ? 'red' : progress.done === progress.total ? 'green' : 'cyan'}>{barLine(progress, e.props.bodyColumns - HIDE_COLUMNS)} </Text>
          <Button key="hide" label="Hide" dimColor onPress={hide} />
        </Box>
        {session.error ? <Text color="red">plan progress error: {session.error}</Text> : null}
      </Box>
    )
  })
}
