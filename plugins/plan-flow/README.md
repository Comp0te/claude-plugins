# plan-flow

Write implementation plans with an immutable intent, a tested edge-case matrix and an
annotated code map, then execute them task by task against that frozen contract, in a context
scoped to one task at a time.

## Installing

```bash
claude plugin marketplace add Comp0te/claude-plugins
claude plugin install plan-flow@compote --scope user
```

Then add the one import line described [below](#the-one-line-import-this-plugin-cannot-add-for-you)
to `~/.claude/CLAUDE.md`. Until you do, every session in a git repository opens with a setup
warning.

## How the pieces connect

Rounded nodes are where you decide. Start at whichever step fits: a settled request needs no intent,
and a clear, low-risk change needs no plan.

```mermaid
flowchart TD
  I["/plan-flow:intent"] --> IR[intent-reader reads it cold]
  IR --> A1([Intent approved]):::you
  A1 --> W[writing-implementation-plans]
  W --> A2([You approve the plan and<br/>settle its open decisions]):::you
  A2 --> X["/plan-flow:execute-plan"]
  X --> E[plan-executor implements one task]
  E --> V{Diff review}
  V -->|defect| E
  V -->|accepted| K[Commit]
  K -->|next task| E
  K -->|last task| G[Full gate, plan archived]
  V -->|third defect, or the<br/>contract cannot be met| B([Plan's author]):::you
  G -.->|"/plan-flow:execute-and-review"| RF[review-flow: review-and-fix]
  RF --> UI[Verify the running application]
  classDef you fill:#fde68a,stroke:#b45309,color:#1f2937
```

`/plan-flow:execute-and-review` runs everything from `execute-plan` down. The review loop is drawn in the
[review-flow README](../review-flow/README.md#inside-review-and-fix).

The `watch-bug` and `debugging` skills, the hooks and the working agreements are not steps in this
flow: they work alongside it, and are listed below.

## Components

| Component | Path | What it does | Fires on |
| --- | --- | --- | --- |
| `writing-implementation-plans` skill | `skills/writing-implementation-plans/SKILL.md` | Turns a spec, a ticket, or an agreed approach into a written implementation plan with a frozen intent, tiered constraints, an annotated code map, and a tested edge-case matrix. | Description match — loads when the conversation is turning multi-step work into a plan before code is touched. |
| `intent` skill | `skills/intent/SKILL.md` | Turns a request whose what or why is not settled into an approved `intent.md`: sized first, clarified one question at a time, read by an agent that was not in the conversation, then handed to `writing-implementation-plans`. Writes a `spec.md` beside it only when asked. | Explicit invocation: `/plan-flow:intent <request>`, or the intent's path and who approved it. |
| `intent-reader` agent | `agents/intent-reader.md` | Reads an intent or spec as the planner who cannot ask its author, and returns only the questions where a wrong guess would change the plan. Read-only. | Dispatch — from `intent`, with the document's path only. |
| `debugging` skill | `skills/debugging/SKILL.md` | Finds a bug's cause before fixing it: reproduce, a failing test as the target, one hypothesis per experiment, a fix at the source, a stop after repeated failed fixes. Carries root-cause tracing, condition-based waiting, a hardening checklist and a test-pollution bisection script. | Description match — loads when a bug, failing or flaky test, or build failure needs fixing. |
| `watch-bug` skill | `skills/watch-bug/SKILL.md` | Turns a bug's screen recording and its ticket text into a report — timeline, steps, expected and actual, where the two disagree — then continues into `debugging`. Needs `ffmpeg`. Does not transcribe speech. | Description match — a bug report with a video file. Also `/plan-flow:watch-bug <path>`, and from `debugging`. |
| `bug-video-reader` agent | `agents/bug-video-reader.md` | Watches the recording through contact sheets cut by `skills/watch-bug/scripts/recording.py` and returns text plus paths to a few key frames, so the images stay out of the main conversation. Report-only. | Dispatch — from `watch-bug`. |
| `plan-executor` agent | `agents/plan-executor.md` | Implements one scoped task (or step) of an already-approved plan: reads that task's frozen contract, writes the code, runs the project's checks, and reports back a diff summary. | Dispatch — given the plan path, a task's line range, and which steps are in scope. |
| `/execute-plan` command | `commands/execute-plan.md` | Runs an approved plan task by task, dispatching each task to a scoped `plan-executor` and reviewing the returned diff before moving to the next. | Explicit invocation: `/plan-flow:execute-plan <path-to-plan.md>`. |
| `/execute-and-review` command | `commands/execute-and-review.md` | Runs `/execute-plan`, then `review-flow`'s `review-and-fix` on the branch, and only then verifies the running application. The second half needs `review-flow`; without it the branch is not reviewed and the command says so, then verifies the application. With `--auto` it starts only on a plan with nothing left to settle. | Explicit invocation: `/plan-flow:execute-and-review <path-to-plan.md> [base-branch]`. |
| Working agreements | `references/working-agreements.md` | How code is written: when to ask before coding, comment rules, research before building, scope control, verifying work, receiving review feedback. | Imported into `~/.claude/CLAUDE.md` by the line below. |
| Session-start hook | `hooks/session-start.py` (registered in `hooks/hooks.json`) | Injects a short operating-rules block into the session and warns if the working-agreements import is missing, dangling or stale. When that import is delivering nothing at all, also injects the agreements verbatim, so an unconfigured install still has them in the main conversation. | `SessionStart` session event, matching `startup`, `clear`, or `compact`. |
| Comment-budget hook | `hooks/comment-budget.py` (registered in `hooks/hooks.json`) | Counts the comment block just written against the budget in the working agreements (2 prose lines inline, 4 in a docstring) and says so when it is over. A `/** */` block, a `///` run and a Go comment on a top-level declaration count as docstrings. Reads only what the edit added, so existing comments are never flagged. Silence it with `PLAN_FLOW_COMMENT_BUDGET=off`. | `PostToolUse`, matching `Edit`, `Write`, and `MultiEdit`. |
| Test-lock hook | `hooks/test-lock.py` (registered in `hooks/hooks.json`) | Remembers the test files written in a session. When a test run then fails, those files are locked, and an edit that changes or removes their existing lines asks you first; adding new lines is never blocked. Approving the prompt unlocks that file until the next failing run. Override the file and runner patterns with `PLAN_FLOW_TEST_LOCK_FILES` / `PLAN_FLOW_TEST_LOCK_RUNNERS` (regexes); silence it with `PLAN_FLOW_TEST_LOCK=off`. | `PreToolUse` and `PostToolUse` matching `Edit`, `Write`, `MultiEdit`; `PostToolUseFailure` matching `Bash`. |
| Agent-rules hook | `hooks/agent-rules.py` (registered in `hooks/hooks.json`) | Refuses a git command that changes state (`commit`, `stash`, `checkout`, `add` and the like) when `plan-executor` runs it, also through `timeout`, `xargs`, `sudo`, `eval` or `find -exec`, so your uncommitted work stays where it is. Reading git, `git apply` on plain files, and repositories in a temporary directory are allowed. It does not see git run from inside another script. Holds `bug-video-reader`, which watches files from strangers, to literal, sandboxed calls of `recording.py` and to the images that script writes. | `PreToolUse`, matching `Bash` and `Read`, for those two agents only. |

## Where plans live

Authored plans default to `docs/plans/` in the repository the plan is written for. This is a
default, not a requirement — say so once if your own convention differs, and that stated
preference overrides it.

A plan written from an intent lives beside it: `docs/plans/YYYY-MM-DD-<topic>/` holds
`intent.md`, `spec.md` when there is one, and `plan.md`. The intent is not committed unless you
ask.

When `/plan-flow:execute-plan` finishes a plan — every task committed, the full gate green — it
moves the plan into `archive/` inside the same directory, so what remains there is what is left
to do. The review commands look in both.

## What the session hook does, and what it does not

The hook injects only what has to be true before any skill or agent loads — it is paid on every
session, in every repository, so it stays small. Everything else — the working agreements —
arrives through the import described next.

There is one exception, and it is the case where that import has not happened. If the import is
missing or points at nothing, the agreements are reaching the session from nowhere, so the hook
appends them verbatim after the warning. That costs context only for an install that would
otherwise have none, and it is verbatim because a paraphrase that fits a hook's budget loses
rules.

A **stale** import gets the warning alone. It is still delivering, and a second copy that differs
from the one already loaded is a worse failure than text that is merely old.

The fallback is not a substitute: it covers the main conversation, while a dispatched worker
reads the agreements only through the import. The warning stays until the line is added.

## The one-line import this plugin cannot add for you

There is no manifest field that lets a plugin write into `~/.claude/CLAUDE.md`, so this one line
has to be added by hand, once per machine. Add it to `~/.claude/CLAUDE.md`:

- If you installed this plugin from the **GitHub marketplace**, import the marketplace's own
  clone — its directory is named after the marketplace (`compote`), not this plugin, and carries
  no version in the path:

  ```
  @~/.claude/plugins/marketplaces/compote/plugins/plan-flow/references/working-agreements.md
  ```

- If you added the marketplace from a **local clone** of this repository, import the clone
  directly:

  ```
  @<path to your clone>/plugins/plan-flow/references/working-agreements.md
  ```

The import is what reaches dispatched workers: a `SessionStart` hook's injected context does
not, while an import in `~/.claude/CLAUDE.md` does. [docs/design-notes.md](docs/design-notes.md)
has the measurements behind that.

## Checking that the import worked

The hook's success signal is silence — no warning means the import is fine — so there is nothing
to see unless you ask. Run the hook directly from inside any git repository (it is a no-op
outside one) and pull out its verdict:

```bash
echo '{}' | python3 "<path to this plugin>/hooks/session-start.py" \
  | grep -o 'Setup warning[^"]*' || echo 'No setup warning: the import is healthy.'
```

It can report one of three problems:

- **No import line** — `~/.claude/CLAUDE.md` has no import for the working agreements at all. Add
  one of the two lines from the section above.
- **Import points at a missing file** — the path in the import line does not exist. Fix it to
  point at an existing copy of `references/working-agreements.md`.
- **Import is stale** — the imported file's contents differ from this installed copy. Refresh
  whichever side is out of date so the two match again.

## Development

```bash
python3 -m unittest discover -s plugins/plan-flow/hooks -p 'test_*.py'
python3 -m unittest discover -s plugins/plan-flow/evals -p 'test_*.py'
python3 -m unittest discover -s plugins/plan-flow/skills/debugging/scripts -p 'test_*.py'
python3 -m unittest discover -s plugins/plan-flow/skills/watch-bug/scripts -p 'test_*.py'
```

The two `unittest` runs are stdlib only and take about a second: the first covers the
session-start, comment-budget and test-lock hooks, the second the eval suite's own integrity, including
whether the copy of the Code Comments rule embedded in the `comment-rules` cases still matches
`references/working-agreements.md`. Edit that rule and the second run fails until you run
`python3 plugins/plan-flow/evals/sync-comment-rule.py --write` and re-measure the tier.

The model-graded tiers, what they cost and what they cannot see are in
[evals/README.md](evals/README.md). Why the plugin is shaped the way it is — and which obvious
simplifications were tried and are broken — is in [docs/design-notes.md](docs/design-notes.md).
