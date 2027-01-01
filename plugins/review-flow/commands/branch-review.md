---
description: Pre-PR review gate for the current branch. Dispatches focused reviewer agents plus the built-in security review; produces one ranked report in chat. Report-only — never modifies files.
argument-hint: [base-branch]
---

<!-- Text between shared:NAME markers is generated from shared/: edit the source there and run scripts/sync-shared.py. Other rules that several review-flow commands state are kept in step by hand. -->

Run a report-only review of the current branch. Never modify a git-tracked file, commit or push. The one exception is the probe pass in step 4, run by you alone and reverted at once. The only files you write are the two in step 5, both inside the git-excluded `.claude/reviews/`, plus throwaway PoC files in the session's scratch directory, deleted afterwards. Findings are reported; fixing them is the user's separate decision.

Three rules hold throughout:

- **Dispatching the agents this flow names is part of running it.** Do not ask before each one, and do not do a reviewer's work inline instead.
- **A check that was not run is reported as not run.** Never write "verified", "passing" or "confirmed" for something you did not execute and cannot quote. Say what was skipped and why.
- **A report marked partial is not a finished check.** Send that agent one `SendMessage` to continue. If it stops again or cannot be continued, keep what it reported and name the check as not finished: never as clean, never as a verdict on what it did not reach.

## 1. Establish the diff and the requirement

- Base branch: `$ARGUMENTS` if given; otherwise the repo's default integration branch (`git remote show origin` HEAD, preferring `develop` over `main`/`master` when both exist).
- No commits ahead of base and no uncommitted work in scope: say there is nothing to review and stop.
- The scope has two parts, and agents get both:
  - **Committed work** — `git diff <base>...HEAD`, file list from `git diff --name-only <base>...HEAD`.
  - **Uncommitted work** — `git diff HEAD`, plus untracked files that belong to the branch's work. The three-dot diff shows none of this. When the tree is dirty, say so in the report.
- **An untracked file belongs** when changed code refers to it, it is the test or companion of a changed file, the requirement names it, or you cannot tell. Any other untracked file is out of scope: no agent gets it, and the report and the handoff's `checks skipped:` line name it as not reviewed.

### May this code run here?

Settle this before anything executes, because tests and builds run the author's code with this user's files and keys:

```bash
gh pr view --json isCrossRepository,headRepositoryOwner \
  | python3 "${CLAUDE_PLUGIN_ROOT}/scripts/execution-trust.py" --viewer "$(gh api user -q .login)"
```

`trusted`, or `gh` answers that there is no pull request or no remote: carry on. Any other result means **execution is off**.

**When execution is off, first read `${CLAUDE_PLUGIN_ROOT}/references/branch-review-execution-off.md` and follow it.**

### Resolve the requirement

Stop at the first that resolves:

1. **A plan** in `docs/plans/`, then `docs/plans/archive/` (a single `.md` file or a folder holding `plan.md`), matching the branch or its subject. From `<frozen-after-approval>` sections take the Global Constraints and the Intent / Ask First / I/O matrix of the tasks this diff touches.
2. **A ticket** — an issue key (`ABC-1234`) in the branch name or commit subjects; fetch its description and acceptance criteria.
3. **Nothing** — proceed, and say in the report: *"no plan or ticket resolved — reviewers checked internal consistency only."*

**Extract only the contract: Intent, constraints, Ask First, the I/O matrix.** Never the Code Map, the implementation steps, a summary of what was built, or anything from this conversation: a reviewer holding those inherits the implementer's framing.

## 2. Dispatch focused reviewer agents (parallel, background)

<!-- shared:roster -->
From the agent types available in this session, select every reviewer-style agent whose declared trigger matches this diff. No hardcoded roster: project-level agents count too.

- A test-coverage reviewer marked "use on every review" → always.
- **A security-focused reviewer → always, trigger or no trigger.** If none declares a matching trigger, dispatch the closest one with an explicit brief to review this diff for security consequences, and say in the report which one and that it was off-trigger.
- A separate comment/documentation reviewer → only when comments or docs are a substantial part of the diff.

**Cap the roster by the number of changed files:**

- **≤10 files → 3 slots:** test coverage, security, and the one remaining agent whose trigger the diff satisfies most strongly. When the error-handling and type triggers are satisfied equally, take the type reviewer. The logic reviewer is not a candidate here.
- **11-30 files → up to 5.** The logic reviewer takes a slot only if the other matched agents leave one free.
- **>30 files → the full matched set**, the logic reviewer included when its trigger matches.

Over the cap, drop the agents whose subject the diff touches least; never the security or test-coverage reviewer. **Say in the report which matched agents you dropped and why.**

**The deletion check is a standing dispatch outside the cap, at any size.** Dispatch it when the change removes or replaces meaningful code (not pure renames, moves or whitespace), or leaves comments, docstrings or docs standing next to code it rewrote. Use an agent whose description declares removed or replaced code as its subject. Give it the same read path, diff scope and gate result, but **not the requirement or the author's intent**: it has to judge the removal independently. If the session has no such agent, send a general one this brief:
<!-- /shared:roster -->

<!-- shared:deletion-check-brief -->

> For each chunk of removed or replaced code, ask one question: did it carry behavior or a contract that this change neither re-established elsewhere nor intentionally retired? Report the resulting regression, orphaned reference, or newly-dead code. Removed code that was genuinely dead, or whose behavior is demonstrably re-established elsewhere in the diff, is not a finding — say where it was re-established. Then check the comments and docs the change left *unchanged* around the code it touched: a surviving claim the change invalidated is the same blind spot in a second form. Return findings in the same shape as every other reviewer, and do not assign severity.

<!-- /shared:deletion-check-brief -->

### Run the gate once, before dispatching

Unless execution is off, run the repo's own check/test gate yourself, once, and give every agent the result as a fact ("the gate passes at this head: <suites/tests>, tsc clean, lint 0 errors"). If it fails, pass the failure to the agents and put it first in the report's verification section. **A failure the branch caused is also a finding**: `scope: introduced`, `evidence: verified: <the command> — <the failing lines>`, one per cause, never rated Low.

Take a `git status --porcelain` snapshot now and another once every agent has reported. If they differ, name the paths in the report and say that findings from that window were read from a tree somebody changed. **Do not restore the tree yourself**: you cannot tell an agent's edit from the user's work.

### The brief

**Open every prompt except the deletion check's with an assignment you write for that reviewer**, from the diff and the code around it. Name the concrete things within its subject to check: the functions, states, fields and messages the change touches; the callers and screens they reach; what the libraries involved really return; every variant of each, not one example. Write what to check, never what you expect to find or that something is right, and close with: "These are starting points. Report whatever else you find."

**Send all dispatches in one message, as parallel calls.** Give each agent the base branch, the branch name, the gate result, the requirement when one resolved (not to the deletion check), both parts of the scope, and this block verbatim, with the runnable path filled in. Here that is almost always the repository root at `HEAD`; write `none` only when execution is off or the tree is too dirty for a run to measure the branch.

> The repo's full gate has already been run for you; its result is above. Do not run the full test suite, and do not run a whole-project type-check — they are already done and running them again in parallel with the other reviewers will exhaust the machine. Run only *targeted* checks that a specific finding needs: a single test file, a scoped grep, a small standalone probe. When you do invoke the test runner, bound its parallelism — several reviewers are running concurrently and a runner that fans out to one worker per core will take the machine down (on Jest that is `--maxWorkers=2`, plus `--watchman=false` where the file watcher is a known irritant).
>
> **Executable checks may be run only in `<runnable path>`, which is at commit `<sha>`. Run them nowhere else** — not in the directory you happen to start in, and not in a copy of the tree. If that slot says **none**, no test runner can start anywhere this run: settle what you can by reading and mark it `grounded`, never `verified`.
>
> Do not modify, delete, or revert any git-tracked file, even temporarily and even if you intend to restore it. This review runs against the user's real working checkout — there is no scratch copy — and that tree may hold uncommitted work that exists nowhere else, which a stray revert would destroy permanently. You are also one of several reviewers sharing that one checkout: your edit is visible to all of them, and a reviewer running a check against a tree another reviewer has mutated gets a wrong answer and reports it with confidence. If a finding would be proved by a mutation probe — deleting a guard to show no test catches it — do not run it. Describe the exact probe (file, lines, the change, the expected failure) in the finding and mark it `evidence: proposed-probe`. Creating *new* untracked scratch files outside the repo is fine.
>
> Report a finding only if you can name its **observable consequence**: what breaks, for whom, under which input or state. "This is fragile", "this could be clearer", "this might cause problems" are not consequences — if that is all you have, you have not finished investigating, and the finding does not go in. Everything you return is read, ranked, written up and verified downstream, so a finding nobody can act on costs what an actionable one costs and crowds it out. There is no quota in either direction: return forty if forty clear the bar, return none if none do.
>
> Do not assign severity, priority, criticality, confidence, or ranking.
>
> Return findings as records under the keys `file:`, `scope:`, `issue:`, `why:`, `fix:`, `evidence:`. `scope` is `introduced` (the change caused or exposed it) or `pre-existing` (already true before the change). `evidence` is one of:
> - `verified: <check>` — a targeted executable check confirmed it; name the check.
> - `grounded: <paths read>` — you read the cited code beyond the diff hunk.
> - `proposed-probe: <file, lines, change, expected failure>` — it would be proved by mutating the tree.
> - `diff-only` — inferred from the hunk alone.

When a requirement was passed, add, verbatim:

> The requirement is context for judging what you find, never a boundary on what you look for. A bug it never mentions must still be reported. Where the code and the requirement disagree, say which one you believe is wrong and why; do not assume the requirement is stale. Where the diff appears to trip a stated **Ask First** condition without evidence it was asked, report that as a finding.

## 3. Security review fallback

**Skip this step when step 2 dispatched a security-focused reviewer**, and say in the report that the agent was the security coverage. Skip it too when the diff holds no production code (docs, tests, styles, translations or formatter config only).

**Otherwise, with no security-focused agent dispatched, first read `${CLAUDE_PLUGIN_ROOT}/references/branch-review-security-review-fallback.md` and follow it.**

Do not run a general correctness pass yourself.

## 4. Classify

<!-- shared:how-to-wait -->
**Waiting.** Reports arrive on their own; never poll the task list or output files, and never sleep in short steps or in the background.

- In the session the user started: say in one line which agents are still out and end the turn.
- Where ending the turn would end the run (you are a subagent, or the run is non-interactive): dispatch with `run_in_background: false`, all in one message, and the same for every later agent this command sends to the background. Only if a result says the agent went to the background anyway, block with one long `perl -e 'sleep <n>'`, sized to the slowest agent and with a matching tool timeout, as the only call of its turn. When a report cuts it short, stop the leftover timer with `TaskStop` before waiting again or finishing.
<!-- /shared:how-to-wait -->

If an agent fails, note `<name> failed: <reason>` in the report and go on.

**Ground the findings by reading the code they cite.** Do not run the gate again. An agent that gave no `evidence` gets `evidence: unstated`; never infer a level for it.

- The claim and its mechanism hold → raise the `evidence` level.
- The defect is real but part of the explanation is wrong → keep it, **correct the text**, and say what you corrected. A wrong mechanism becomes a wrong patch.
- The claim does not hold → drop it, and name it with the refutation in the report. Doubt alone is not enough, and nothing disappears silently.

**Run each `proposed-probe` yourself**, after every agent has reported and unless execution is off. Check `git status --porcelain --untracked-files=no` first:

- **Empty** → one at a time: apply the mutation, run only the tests it names, revert at once, confirm the command is empty again. Resolve to `verified: <what failed, or that the suite stayed green>` or drop the finding. Do not run a probe that edits an untracked file.
- **Not empty** → run none. Keep `proposed-probe` and say in the report that the tree was dirty and what each probe would have proved.
- **It cannot run for any other reason** → it also stays `proposed-probe`, with the reason in the report.

**Rate every finding first** — Critical / High / Medium / Low — by the consequence of leaving it in for whoever uses this software. Judge each on its own; the number of checks that raised it does not matter, and a severity a reviewer returned is ignored. Your doubt is not a severity either: an unproven High is a High whose `evidence` says so. With a resolved requirement, a finding that contradicts the Intent, breaks an **Always**, or trips an **Ask First** nobody asked outranks a matter of taste, and an I/O matrix row with no passing test is a gap in the contract.

**Then drop every Low.** It goes into no file and no part of the report except the count: `N findings rated Low and dropped at classification`, and `low-dropped: <N>` in the handoff header.

**Give every Medium a `consequence:` field**, and no other severity:

- **one sentence naming a user-visible or security effect** — who sees it and under what input or state: wrong data, a dead control, lost work, a misleading message, or anything touching keys, signing, permissions, origin trust or a message boundary;
- **`safety-net — <what it fails to catch>`** — a test that cannot fail (a vacuous assertion, an expectation derived from what it guards, a check for absence);
- **`internal — <why>`** — everything else: a type that could be narrower, an imprecise comment, a duplicated literal, a coverage gap with no named consequence.

If reaching the effect takes three unstated conditions, it is `internal`. Cheap to fix, or doubtful, does not make a finding `internal`.

**Confirm scope.** Correct a reviewer that was working blind: code that merely moved is not introduced; a latent bug the diff newly made reachable is. If you cannot tell, it is `introduced`.

<!-- shared:disagreement-and-noise -->
**Record disagreement.** When one check raised a finding and another examined the same code and cleared it, work out which question the clearing check actually answered. If it answered a narrower or different one, keep the finding and put the disagreement in `contested:`. Drop the finding only if the clearance is on point and correct, and say which check settled it.

**Drop noise**: a finding whose code you have read, that no evidence supports and you are not confident is real. One you doubt but cannot refute stays.
<!-- /shared:disagreement-and-noise -->

**Prove High and Critical security findings**, whichever check raised them. This applies to `introduced` ones whose `evidence` is not yet `verified`; others get no `poc:` line.

**When there is at least one such finding, first read `${CLAUDE_PLUGIN_ROOT}/references/branch-review-security-poc.md` and follow it.**

### Verification gate

This checks whether a *finding* is real; it is not the repo's check/test gate.

Run it after the probes, on every `introduced` Critical or High whose `evidence` is weaker than `verified` and whose probe was not run, **and on every introduced Critical or High security finding, even a `verified` one**. If that set is empty, skip it.

Dispatch one `finding-gate-verifier` over the whole set. Tell it: the tree to read is the repository at the current working directory; whether that tree is clean; that it returns **inconclusive** when settling a claim needs more than that tree. Pass a `poc:` line as an observed result, and for a security finding ask whether real callers can reach the path and whether the behaviour is intended. Do not name a skill or a method, and do not use another agent: this one holds no write tools.

- **TRUE POSITIVE** → **replace** `evidence` with `gated: <file and lines>`, put the reasoning in `gate:`, drop the `⚠ ungrounded` marker. A `verified` finding keeps its `verified` line and only gains `gate:`. Never write `verified` for something the gate only read.
- **CONFIRMED, RATIONALE WRONG** → keep, and rewrite the finding from the corrected basis.
- **FALSE POSITIVE** → write it to the handoff as `verdict: dropped — <reasoning>`.
- **INCONCLUSIVE** → keep, keep `⚠ ungrounded`, and say what was left open.

Every gated finding that stays carries `gate:`: what was confirmed, corrected or left open.

## 5. Findings handoff file

Paths, in the repository root: `.claude/reviews/branch-<slug>-<shortsha>.md` and `.claude/reviews/branch-<slug>-<shortsha>-deferred.md`. `<slug>` is the branch name with `/` replaced by `-`; `<shortsha>` is `git rev-parse --short HEAD`. A handoff file already there for this SHA is overwritten. Before dispatching, if `git check-ignore -q .claude/reviews/` fails, append `.claude/reviews/` to `.git/info/exclude`; never touch a tracked `.gitignore`.

1. **Decide the blockers and the ready-to-open call now**, by the rules under *Verdict*, so the file and the chat agree.
2. **Dispatch one writer subagent, model Sonnet, in the background.** Its prompt holds the finding set, the header facts, and everything under *What the writer gets*. Author the set once, there; the writer must not invent, re-rank, merge, split or drop anything. It returns only the two paths, the number of findings and the per-severity tally. With no agent tool, write both files yourself and say so.
3. **Compose the chat report from the same set** and send it as one message, after the check below has passed: that message is the last of the run and holds the whole report.

Then verify without reading the body, and compare with your own counts:

```bash
for k in '### F' 'severity:' 'verdict:' 'evidence:' 'found-by:' 'consequence:' 'head SHA:' 'check/test gate:' 'blockers:' 'ready:'; do echo "$k $(grep -c "^$k" <path>)"; done
```

The first five equal the finding count, `consequence:` equals the number of Mediums, and the last four are exactly 1. On a mismatch, re-dispatch naming the missing ids or fields; do not patch the file yourself.

### What the writer gets

Pass this section on literally, with both paths filled in.

*The only files you may create or modify are `<handoff path>` and `<deferred path>`; overwrite the first if it exists. Touch nothing else, and no git-tracked file: this is the user's live checkout. Open every finding with a heading whose first line is exactly `### F<n>` and nothing else. Write every field, header facts included, as `key: value`, one per line, starting at column 0 — not as a list item, not in the heading. One line per key per finding. Use exactly these keys.* Other commands read this file with `grep`, and a field in another shape is invisible to them.

Header:

```
branch: <name>
base: <branch>
head SHA: <full sha>
files changed: <N>
checks that ran: <names>
checks skipped: <names and why>
low-dropped: <N>
check/test gate: <pass | fail | not-run> — <suites and counts, or why it did not run>[; covered by F<n>[, F<n>]*]
blockers: <F<n>[, F<n>]* | none>
ready: <yes | after-blockers | no — F<n>[, F<n>]*>
```

`covered by` ends a `fail` line only when `introduced` findings in this file explain **every** failure. `ready:` carries the Verdict's call: *Ready to open* is `yes`, *Ready once the blockers are addressed* is `after-blockers`, *Not ready yet* is `no` with the ids that need a rewrite or a design call.

Per finding, numbered as in the report:

- `file:`, `severity:`, `scope:`, `issue:`, `why:`, `fix:`, `evidence:` (one line, never two)
- `found-by: <agent>[, <agent>]*` — agent names and commas, nothing else
- `verdict:` — left empty, never `pending`; only a finding the gate refuted starts as `dropped — <reasoning>`
- `consequence:` — every Medium, no other severity
- `poc:`, `contested:`, `gate:` — only where they apply, as recorded; never `none`

Critical, High, and any Medium naming a user-visible, security or safety-net effect are written in full detail. A `consequence: internal` Medium has every field, but one sentence of `issue:`, one of `why:`, one line of `fix:`.

After the findings, this contract, verbatim:

> Findings in this file are **unverified** except where `evidence` reads `verified` (a targeted check was executed) or `gated` (a second reader confirmed the claim against the code, at the lines named). Severity and `scope` were assigned by the main loop: a judgment, not an established fact. `scope: pre-existing` means the branch did not cause it: fixing it here is a choice, not a gate. Resolve each finding to exactly one of `verdict: fixed` / `verdict: rejected — <why it is not real>` / `verdict: deferred — <why>` / `verdict: accepted — <the user's call>`, the last only where the user themselves chose to leave the problem in. `rejected` is an expected outcome: a finding that turns out not to exist must be rejected, never patched into existence. Do not edit code to satisfy a finding you could not confirm.
>
> A finding already carrying `verdict: dropped` was refuted before this file was written and needs no action. One marked `⚠ ungrounded` was not settled either way: confirm it before changing code. One carrying `contested:` had two checks disagree: read what the clearing check answered before you act.
>
> **This file is a fix worklist, not a publishable set.** `/pr-publish` cannot load it; a pull request gets its own review round.

**Deferred-work log.** Every surviving `scope: pre-existing` finding also goes to the deferred file; with none, do not create it. If the file exists, append and change nothing already there. A new file opens with this note:

> Pre-existing problems surfaced by the review of `<branch>` @ `<shortsha>` — code this branch did not cause. This is a worklist, not a tracker: nothing here is scheduled, and promoting an entry to a ticket is a manual decision. Triage it and delete the file.

```markdown
- source: branch-review <branch> @ <shortsha> — F<n>
  date: YYYY-MM-DD
  summary: <one sentence>
  evidence: <why it is real, and why this branch did not cause it>
```

## 6. Report

One report in chat, from the set you authored; do not read the handoff back. In this order, each fact once:

1. **Verification** — the gate result with its real numbers, a real failure told apart from an environment artifact; which security coverage ran; reviewers dropped by the cap; failed or skipped checks; untracked files not reviewed; a tree that was dirty or changed during the review. If no requirement resolved, the line from step 1.
2. **Findings** — `introduced` ones under Critical / High / Medium, numbered continuously. Each: `file:line` — issue — why it matters — fix — `evidence:` — `poc:` if any — which check found it.
   - **Report every finding that survived step 4.** Never omit one because you doubt it. The gate's `dropped` ones are named with their reasoning.
   - Merge several reports of one issue at one location into one entry. `confirmed by N checks` may be noted but is not evidence: the checks are the same model reading the same diff.
   - Medium comes in two parts: a named effect or safety-net first, then `Medium — internal (no user-visible or security consequence)`.
   - Three or more Mediums of one defect shape become one entry at the strongest instance, listing the other `path:line`s and the count. They keep their own records in the file.
   - Above about 15 findings, compress Medium to one line each that still names the mechanism.
   - `⚠ ungrounded` on any finding with `diff-only`, `unstated` (the agent gave no level) or an unrun `proposed-probe`; if the gate was inconclusive, say so.
   - `⚠ invisible-to-gates` on any finding no check in the repository would catch, with why in one clause. It does not change severity.
   - `⚠ contested` on any finding with `contested:`, saying what the clearing check answered.
   - Close with `N findings rated Low and dropped at classification`.
3. **Out of scope** — `pre-existing` findings, same detail, continuing the numbering, named as candidates for their own ticket. Omit when empty.
4. **Footer** — the path of each file written, then the next commands in a fence, plugin-qualified: `/review-flow:review-and-fix` first when there are blockers; `/review-flow:pr-review <N>` only if a pull request exists for this branch, with its number. Never offer `/review-flow:pr-publish` or `/pr-tickets:jira`.
5. **Rule candidates** — see below; usually omitted.
6. **Verdict** — always last.

**Rule candidates** are bug classes worth a static-analysis rule. A finding qualifies only if it is recognizable from code shape or data flow alone, another contributor would plausibly repeat it, and the repo's own static-analysis config (grep it) does not already catch it. With no such config, skip the section. One line each: the class, the finding number, pattern-shaped or taint-shaped, and a note if its evidence is `diff-only`. Do not write the rule.

### Verdict

**Blockers, named one by one**: number, `file:line`, the consequence in a clause. What blocks:

- any `introduced` Critical or High;
- any `introduced` finding that explains a check/test gate failure, at any severity;
- any `introduced` Medium with a user-visible, security or safety-net `consequence:`;
- anything `introduced` that contradicts the requirement: the Intent, an **Always**, an **Ask First** nobody asked, at any severity.

`pre-existing` findings, other `internal` Mediums, and anything still `⚠ ungrounded` do not block; say an ungrounded one needs confirming first. When nothing blocks, write `No blockers.` on its own line.

**Then one line, exactly one of:**

- **Ready to open as a pull request** — nothing blocks; name non-blocking findings as cleanup. If the gate is red for a reason the branch did not cause, say so here.
- **Ready once the blockers are addressed** — each blocker is a patch, not a decision.
- **Not ready yet** — at least one blocker needs a rewrite or a design call.

Say it plainly even when it is unwelcome, and do not withhold **Ready** over a tail of `internal` Mediums.
