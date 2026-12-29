# review-flow

Review of a GitHub pull request or the current branch, from both sides. The reviewer commands
dispatch focused reviewer agents matched to the diff, run the built-in passes in the main loop
while they work, verify findings against the source, and produce one ranked report in chat; they
are read-only. Two commands edit code: `address-review`, the author's side of a pull request, and
`review-and-fix`, which also commits locally, without asking first. Nothing is posted or pushed
without explicit approval of the exact payload.

## Commands

| Command | What it does |
| --- | --- |
| `/review-flow:branch-review [base-branch]` | Pre-PR review of the current branch. Report-only — never modifies tracked files, never commits or pushes. |
| `/review-flow:branch-recheck [handoff-file]` | After fixes to a `branch-review` handoff: judges which findings the new code closed, reviews the incremental diff, and updates the handoff. Report-only — never modifies tracked files. |
| `/review-flow:review-and-fix [base-branch]` | Reviews the current branch, has `finding-fixer` agents fix what the review found and re-checks the fixes: at most two fix passes, each committed locally. Never pushes. With `--auto` it asks nothing. |
| `/review-flow:pr-review <pr-number\|pr-url>` | Read-only review of a GitHub PR. Never posts anything. |
| `/review-flow:pr-publish <pr-number>` | Publishes a subset of a `pr-review`'s findings as inline PR comments. Re-verifies every finding against the PR's source, unless an earlier gate already confirmed it or its claim is exactly what a check printed, shows the exact payload, and posts only after approval. |
| `/review-flow:pr-recheck <pr-number>` | After the PR's author pushes in response to published comments: judges which findings the new commits closed, reviews the incremental diff, and updates the handoff. Separates the author's work from a base branch that moved underneath a stacked PR. Never posts anything. |
| `/review-flow:address-review <pr-number>` | Author side: collects review comments and failing checks still waiting on you, resolves conflicts with the base, tells base failures from the PR's own, verifies each comment against the code, fixes the justified ones locally and drafts replies for the rest. Can re-request review. Commits, pushes, replies, re-runs and re-requests only after you approve the exact payload. |

Rounded nodes are where you decide or act. Cylinders are [handoff files](#handoff-files). Under a
command's name is what checks the code in that step.

On a pull request:

```mermaid
flowchart TD
  PR["<b>Reviewer: pr-review</b><br/>reviewers in parallel,<br/>security review"] --> PH[(PR findings)]
  PH --> PP["<b>Reviewer: pr-publish</b><br/>finding-gate-verifier"]
  PH -->|nothing blocks| DONE([You approve the PR]):::you
  PH -.->|left unposted| T[pr-tickets:jira]
  PP --> OK1([You approve the payload]):::you
  OK1 -->|comments on GitHub| AR["<b>Author: address-review</b><br/>finding-gate-verifier"]
  AR --> OK2([You approve the payload]):::you
  OK2 -->|push and replies| PC["<b>Reviewer: pr-recheck</b><br/>fix-verifier, reviewers<br/>on the new changes"]
  PC --> PH
  classDef you fill:#fde68a,stroke:#b45309,color:#1f2937
```

The usual order on a PR is `pr-review` → `pr-publish` → `pr-recheck`. The author's side is
`address-review`, whose replies `pr-recheck` reads. What the review left
unposted — pre-existing problems and deferred work — is what
[`pr-tickets`](../pr-tickets/README.md) turns into Jira issues.

On a branch with no pull request yet:

```mermaid
flowchart TD
  BR["<b>branch-review</b><br/>reviewers in parallel,<br/>security review,<br/>finding-gate-verifier"] --> BH[(branch handoff)]
  BH <--> RF["<b>review-and-fix</b><br/>drawn below"]
  BH --> OWN([You fix by hand]):::you
  BH -->|no blockers| OPEN([You open a pull request]):::you
  OWN --> BC["<b>branch-recheck</b><br/>fix-verifier, reviewers<br/>on the new changes"]
  BC --> BH
  classDef you fill:#fde68a,stroke:#b45309,color:#1f2937
```

Run `branch-review` and then `review-and-fix`, or
`review-and-fix` alone: a review already written for the current head is reused. The first pass
fixes every finding the branch introduced, the second only the blockers still open.
After the second pass, a new Medium is listed as a follow-up and does not block, unless a fix made
something worse, or the finding explains a failing gate or contradicts the requirement.

- **Your decisions stick:** a finding you choose to leave as it is becomes `verdict: accepted`, stops
  blocking, and is listed as accepted in the report. `--auto` and the fixers never write it.
- **A fix that another input gets past:** the re-check recommends a different approach, such as an
  identifier instead of a text match, not one more case on the list, and asks you.
- **The final report** lists every finding in one plain sentence: fixed, still in the code from this
  branch, and there before it. You do not need the handoff file to follow it.
- **Failing tests:** when the review explains every failure, those findings are fixed first. An
  unexplained failure stops the run.
- **Commit messages** describe the code change only. Which findings a commit closed is recorded in
  the handoff file.
- **Untracked files** unrelated to the branch are not reviewed. The report names them.

### Inside `review-and-fix`

```mermaid
flowchart TD
  S[review-and-fix] --> Q{Review of this<br/>head on disk?}
  Q -->|no| N1[Nested agent runs branch-review]
  N1 --> R[Reviewers in parallel,<br/>picked by the diff]
  N1 --> SEC[Security review]
  R --> G[Classify; finding-gate-verifier checks<br/>ungrounded Critical and High]
  SEC --> G
  G --> H[(branch handoff)]
  Q -->|yes| H
  H --> D([You decide the findings<br/>that need it]):::you
  D -->|nothing to fix| Z[Report]
  D --> F[finding-fixer agents,<br/>one per group of files]
  F --> C{Diff review<br/>and full gate}
  C -->|still failing<br/>after one retry| STOP[Stop, changes left uncommitted]
  C -->|green| K[Local commit]
  K --> N2[Nested agent runs branch-recheck:<br/>fix-verifier, reviewers on the increment]
  N2 -->|blockers left<br/>after pass 1| D
  N2 -->|no blockers, or pass 2 done| Z
  classDef you fill:#fde68a,stroke:#b45309,color:#1f2937
```

With `--auto`, the rounded step takes the recommended option instead of asking, and defers a finding
that has none.

## `--auto`: a run nobody is watching

`/review-flow:review-and-fix --auto [base-branch]` asks nothing.

- **What it decides:** wherever the command would ask and there is an option to recommend, it takes
  that option — a finding that needs a design call, a blocker a fixer deferred, a question from the
  review or the re-check, and whether to start a fresh review when the branch has moved since an
  earlier loop (it does).
- **What it never decides:** a choice that turns on intent neither the code nor the handoff shows,
  and an option that would leave your machine or change the environment — a push, a pull request,
  a new dependency, deleting something the run did not create. Such a finding stays deferred. Stops
  that were never questions, such as an unexplained red gate or pending tracked changes, still end
  the run.
- **Where it is written:** each decision is recorded before it is acted on, as a `decision:` line
  carrying `auto:` under the finding, or an `auto-decision:` line in the handoff header. The report
  is also saved to `.claude/reviews/reports/branch-<slug>-<shortsha>.md`, opening with *Decisions
  taken for you* and *Left for you*.
- **How to undo one:** a fix that rests on such a decision has a commit of its own, named on an
  `auto-fix:` line and in the report. `git revert <sha>` undoes it.

## Requirements

- The [GitHub CLI](https://cli.github.com/) (`gh`), authenticated for the repository under review:
  `brew install gh` (or see its install page), then `gh auth login`.
- `awk` — the PR commands use `scripts/hunk-map.awk` to map cited lines onto the PR's diff.
- `python3` — runs the hook below. Without it, the agents' own instructions are the only guard.

## What the hook refuses

`hooks/agent-rules.py` checks the Bash commands of two agents and leaves everyone else alone.
`finding-fixer` cannot run git commands that change state, so it cannot commit, stash or discard your
work. `anchor-resolver` cannot do that either, and can only read from GitHub. Neither check sees a
command run from inside another script.

## When it runs code

The review commands may run the reviewed code: the repository's check/test gate (on a pull request,
only when CI cannot supply the result), targeted checks by the reviewer agents, probes that break a
line on purpose to see whether a test notices, and, in `branch-review` and `pr-review`, a throwaway
test for High and Critical security findings. All of it runs on your machine, with your files, keys
and tokens.

`pr-review`, `pr-recheck`, `branch-review` and `branch-recheck` therefore check first whose code it
is. A branch in
the base repository, your own fork, and a branch with no pull request are trusted. A fork owned by
anyone else, or one GitHub cannot identify, is read-only until you agree: no gate, tests, probes,
installs or builds. You are asked once, and only when something could run; no clear yes means no.
`address-review` edits and tests the code it works on, so it asks before it starts when the pull
request is someone else's or comes from a fork you do not own, and stops without a clear yes.
`review-and-fix` is for your own branch only: it refuses any other, without asking for consent.

`review-and-fix` runs the review and the re-check in nested agents, which needs a Claude Code
version that lets a subagent spawn its own. Where the nested agent stops early, the command runs
that step in your session instead and says so in its report.

**This is an instruction to the agents, not a sandbox.** They still hold a shell. For code you do
not trust at all, use an isolated machine.

Known limit: `branch-review` looks up the pull request of the current branch, so it may take a
stranger's branch that you fetched by hand, without `gh pr checkout`, for your own.

A `poc:` line on a finding records what the throwaway test did:

- `poc: confirmed` — a control case passed and the claimed effect happened.
- `poc: not reproduced` — the control passed and the code blocked the attempt. The finding and its
  severity stay, since the test may have missed the real path.
- `poc: not run` — with the reason, such as an untrusted fork or a live service being needed.

A confirmed PoC shows that the mechanism works, not that real callers can reach it or that the
behaviour is unintended. A finding with no `poc:` line was not part of this pass.

## Handoff files

The commands pass state through files under `.claude/reviews/` in the reviewed repository:

- `pr-<N>-findings.md` — every finding from `pr-review`, with what was posted and what the
  re-check concluded.
- `pr-<N>-deferred.md` — work the review deferred rather than reported against the PR.
- `pr-<N>-address.md` — `address-review`'s state: what was collected, verified, fixed and replied.
- `branch-<slug>-<shortsha>.md` and `branch-<slug>-<shortsha>-deferred.md` — the same for
  `branch-review`.

Before the first write, a command adds `.claude/reviews/` to `.git/info/exclude` if git does not
already ignore it, so the handoffs never show up as changes to commit.

## The reviewer roster

The plugin ships these reviewers. Each command picks from the available agents by matching their
descriptions against the diff, within a number of slots that grows with the diff's size:

- `deletion-check` — reviews what the diff removed, and whether surviving comments and docs
  still describe the code. Kept context-free, so the author's account of why a removal was safe
  cannot stand in for checking that it was.
- `logic-reviewer` — whether changed code computes the right result: conditions, boundaries, units,
  order of operations and async ordering. Runs on 11 or more changed files, and at 11-30 only when
  the other matched reviewers leave a slot free.
- `pr-test-analyzer` — behavioral test coverage of the diff.
- `silent-failure-hunter` — error handling that can hide a failure.
- `type-design-analyzer` — new or reshaped types, judged on whether illegal states are
  unrepresentable.

It also ships three read-only helpers the commands dispatch themselves: `finding-gate-verifier`,
`fix-verifier` and `anchor-resolver`. `finding-fixer` is not a reviewer: `review-and-fix`
dispatches it to fix findings, and it is the only agent here that edits files.

### Why it fans out

Anthropic's guidance is to keep work in one agent loop when its steps need shared context, and
split it across agents only when they don't. A review falls on the second side on purpose: each
reviewer judges the diff without the implementer's framing, which is what makes a second look
worth running.

### Adding your own reviewers

Selection is dynamic: the commands match each available agent's `description` against the
diff, not by name. A reviewer defined in a repository's own `.claude/agents/`, or shipped by
another plugin such as [`rn-performance-reviewer`](../rn-performance-reviewer/README.md), joins
the roster with nothing to register.

## Write your own security reviewer

`review-flow` deliberately ships no security agent, and both review commands treat Claude
Code's built-in `security-review` as a **fallback**: it runs only when the roster came up with
no security-oriented agent at all. Give a repository its own reviewer in `.claude/agents/` and
the built-in stops running there entirely.

That is not a stylistic preference. The built-in is a fixed prompt with a fixed diff, and two
of its properties work against a specific project:

- **It chooses its own diff.** The skill interpolates `git diff origin/HEAD...` in the
  session's working directory and takes no scope argument, so it reviews whatever those two
  happen to point at. When they point at the wrong thing it does not fail — it reports
  confident findings about code that is not under review. An agent reads the tree you name and
  the diff you hand it.
- **Its exclusions encode a server-side threat model.** It will not report a missing
  permission or authentication check in client-side JS/TS, on the stated grounds that the
  backend validates everything. In a browser extension, a CLI, or any app whose trust boundary
  *is* the client, that rules out the most important class of finding there is. It also
  declines prototype pollution unless confidence is extremely high, treats React and Angular as
  categorically XSS-safe, and excludes anything it reads as resource exhaustion.

A reviewer you write yourself carries your project's boundaries instead: which process is
trusted, which inputs cross a boundary, which of your own guards a finding must be checked
against. Measured over 18 runs in a repository that had both, the built-in was never the sole
finder of anything, while the repository's own agent was the single most productive reviewer
in the roster.

Write the agent with a `description` that declares when it applies, and the dynamic selection
will find it.

## Installing

```bash
claude plugin marketplace add Comp0te/claude-plugins
claude plugin install review-flow@compote --scope user
```
