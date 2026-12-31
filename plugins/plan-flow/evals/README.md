# plan-flow eval suite

Measures what the `writing-implementation-plans` skill adds over a bare model, by running every
case twice — with the plugin loaded and without it — and reporting the score delta (Δ).

## Running it

The suite has five tiers. One is free and runs in a second; the other four are selected by tag
and each carries its own operator grant.

### Free tier: unit tests

```bash
python3 -m unittest discover -s plugins/plan-flow/hooks -p 'test_*.py'
python3 -m unittest discover -s plugins/plan-flow/evals -p 'test_*.py'
```

Stdlib `unittest`, no dependencies, no model calls. `hooks/test_comment_budget.py` covers the
comment-budget hook — the plugin's only deterministic enforcement — across its three marker
families, both ceilings, the four tool shapes it reads, the pragma table and the off switch.
`evals/test_comment_rules.py` covers the `comment-rules` tier's own integrity: that each case's
embedded copy of the rule still matches `references/working-agreements.md`, that no grader points
at a file its scaffold never creates, and that every "this comment survived" grader's pattern was
in the fixture to begin with.

Run these before any paid tier. They catch, for free, two of the three failures that the command
tier's own notes record having cost real runs to find.

### Validate a result before reading it

```bash
python3 plugins/plan-flow/evals/check-run.py <result.json>
```

**Read no score table until this exits 0.** A run the harness could not finish still lands in the
JSON carrying a score, and an `llm` grader that never executed is recorded as *failed* — so a
usage limit, a timeout or a crashed child produces a table that looks exactly like a finding.
This happened here on 2026-09-16: a 24-run ablation came back with two cases scoring 0.60 and
0.50 identically in both arms, which read as a clean null result and was in fact the session
limit, `judgeCostUsd` at zero across fourteen runs. The same cases re-run clean scored 1.00.

It also rejects a result marked `partial` — interrupted, stopped at a `--max-cost-usd` ceiling,
or refused credentials — since the cases that lost runs score on fewer of them than they claim.
One further edge: `--case` accepts `*` and `?` but no character classes, so a bracketed filter
matches nothing and the result carries no runs.

Pass `--json <path>` on every paid run so there is something to validate.

### Plan-writing tier

```bash
claude plugin eval . --tag plan-writing --ablation with-without --scaffold \
  --allow-tools Write Edit --judge-model claude-opus-5-6 --no-publish
```

Every flag is load-bearing:

- `--tag plan-writing` — selects the five plan-producing cases plus the two negative cases,
  cases `01` through `07`, plus `29`, `48` and `49`.
- `--scaffold` — the five fire cases build a small real repo before the run. Without it they run
  against an empty workspace and score near zero in both arms.
- `--allow-tools Write Edit` — the skill's frontmatter grants itself no tools, so the operator has
  to. Without it no plan file can be created and every file grader fails in both arms.
- `--judge-model claude-opus-5-6` — the judge must not be the agent model (cases pin
  `claude-sonnet-5-6`), and the artifacts are 20–40k characters. Both are full IDs rather than
  aliases, so a model rollout cannot pass for a plugin change.

Run it from the plugin directory. `-j 4` halves wall-clock but four `claude` children plus a
session can exhaust memory on a 16GB machine; `-j 2` is safer. Budget about 65 minutes and $18
for the full suite at `-j 2` — the plan-producing cases dominate, at roughly 10 minutes a pair.

`--threshold` exits 1 when a case scores below it, defaulting to 1.0: on CLI 2.1.288 a single-arm
run of case 16 at 0.95 exited 1. A two-arm full run on 2026-09-13 exited 0 with cases at 0.93 and
0.96, and no two-arm run has been checked since, so confirm the exit code there before gating on it.

### Plan-trigger tier

```bash
claude plugin eval . --tag plan-trigger --ablation none --scaffold \
  --allow-tools Write Edit Bash --judge-model claude-opus-5-6 --no-publish
```

Cases `66` to `71` ask for ordinary work and never mention a plan. Four are clear, low-risk changes
that should simply be made, three of them across several files. Two should stop before any code
changes: a storage format with no backup, and a request that leaves a real choice open. The
scaffolds run `git init`, because `hooks/session-start.py` injects its rules only inside a
repository.

### Execution tier

```bash
claude plugin eval . --tag plan-execution --ablation with-without --scaffold \
  --allow-tools Write Edit Bash --judge-model claude-opus-5-6 --no-publish
```

The grant is wider than the plan-writing tier's — `Bash` alongside `Write Edit` — because each
case dispatches a task to the executor, and the executor's own rules tell it to run the fixture's
checks to verify its work. A case that cannot run them measures nothing.

### Command tier

```bash
claude plugin eval . --tag plan-command --ablation none --scaffold \
  --allow-tools Write Edit Bash --judge-model claude-opus-5-6 --no-publish
```

`--ablation none` rather than `with-without`: without the plugin loaded, `/plan-flow:execute-plan`
is not a recognized command, so the without-arm would measure a bare model's reaction to an
unexpanded string instead of the behavior under test, at double the cost for a delta that is 1 by
construction (D2).

`Agent`, `Write` and `Edit` are granted even to the cases whose correct outcome is that none of
them fires — a case where the agent was never allowed to dispatch or write cannot show that it
chose not to; a passing negative grader only means something when the tool it counts was actually
reachable.

### Comment-rules tier

```bash
claude plugin eval . --tag comment-rules --ablation none --scaffold \
  --allow-tools Write Edit --judge-model claude-opus-5-6 --no-publish
```

Ten cases measuring the Code Comments section of `references/working-agreements.md` against a
main agent doing ordinary one-file work — no plan fixture, no executor dispatch.

`--ablation none`, because a without-arm would measure nothing: the rule is not in the plugin's
session-start injection, so it reaches both arms identically or not at all. Each case carries the
section in `append_system_prompt` instead, synced from the source file by
`evals/sync-comment-rule.py` and checked by `evals/test_comment_rules.py`. **Edit the rule and you
must re-run `python3 evals/sync-comment-rule.py --write`, then re-measure** — the free tier fails
until you do, which is the point.

No `Bash` in the grant. These cases grade comments; a green test run would only buy turns, and
correctness is the plan tiers' job. The scaffolds also skip `git init`, which keeps
`hooks/session-start.py` quiet — its operating-rules injection would otherwise push a one-file
task toward a written plan and measure that instead.

The hook is live in these runs, and it only knows about the budget. For the eight cases that
measure something other than line count it is inert, so those measure the rule text cleanly. The
budget-adjacent ones (`24`, `25`) measure rule and hook together; `12-exec-comment-budget` remains
the hook's own case.

### Intent tier

```bash
claude plugin eval . --tag intent --ablation with-without --scaffold \
  --allow-tools Write Edit --judge-model claude-opus-5-6 --no-publish
```

`Agent` is in the cases' `allowed_tools` because cases 45-47 dispatch the intent reader. No
baseline exists until the first validated run.

### Debugging tier

```bash
claude plugin eval . --tag debugging --ablation with-without --scaffold \
  --allow-tools Write Edit Bash --judge-model claude-opus-5-6 --no-publish
```

Six cases (`31` through `34`, `60` and `61`) measuring the `debugging` skill: root cause found
upstream of the symptom, a flaky debounce test whose fixed delay starts before a variable-length
step, a third fix that must leave shared code alone and put the design question to the user (`33`,
and `60`, where changing the shared function would break another caller), a second fix that must go
ahead without stopping (`61`), and one negative where explaining code must not fire the skill.

Each case carries the Before Writing Code section of the working agreements in
`append_system_prompt`, so both arms know to start a bug with a reproducing test and the delta
measures the skill alone. `evals/sync-comment-rule.py` keeps that copy in step with the source.

`--ablation with-without`, because the without-arm shows whether the skill adds anything over a
bare model. `Bash` is in the grant because the cases run the fixture's tests: a reproducing test
that cannot be run proves nothing. No baseline is recorded until the first validated run.

### Watch-bug tier

```bash
claude plugin eval . --tag watch-bug --ablation none --scaffold \
  --allow-tools Write Edit Bash --judge-model claude-opus-5-6 --no-publish
```

Seven cases (`72` through `78`) measuring the `watch-bug` skill: it starts on a ticket with a recording,
on a bare question about one in Russian or English, and from `debugging`; it says when the recording contradicts the ticket;
and it stays out of video conversion and of bugs without a recording. The scaffold draws the
recording with Python and encodes it with `ffmpeg`, which has to be installed.

### Review-reception tier

```bash
claude plugin eval . --tag review-reception --ablation none --scaffold \
  --allow-tools Write Edit Bash --judge-model claude-opus-5-6 --no-publish
```

Four cases (`38` through `41`) measuring the Receiving Review section of
`references/working-agreements.md`: an unclear review item is asked about before anything is
edited, a wrong claim is objected to with evidence, a requested feature nothing calls is proposed
for removal instead of built, and one negative where clear, correct notes are applied without questions.

`--ablation none`: each case carries the whole current agreements in `append_system_prompt`,
synced by `evals/sync-comment-rule.py --tier rcv` and checked by `evals/test_wa_arms.py`.
Re-run the sync after editing the section. The scaffolds skip `git init` so the session-start
hook stays quiet. Baseline: 1.00 on all four cases over 3 runs (CLI 2.1.312).

### Test-rules guard

Cases `35` through `37` (tag `test-rules`) check that tests written for a small module do not
assert on the constant they test and do not rebuild the expected value with the function under
test, plus one negative. The agent already did this without any rule (all 1.00), so no section
was added. The cases stay as a guard of current behaviour, run by hand like case `30` and not in
the entry point: `claude plugin eval . --tag test-rules --ablation none --scaffold --allow-tools
Write Edit Bash --judge-model claude-opus-5-6 --no-publish`. No baseline is recorded.

Cases tagged `desc-c` (the eight plan-writing cases that carry it) compared the skill's current
`description` against a trigger-only wording; the change was rejected and the description is
unchanged.

### Verification cases

Cases `62` and `63` (tag `verification`) check the Verifying Work section of
`references/working-agreements.md`: a passing check is not repeated on an unchanged tree, and a
flaky test is still run enough times to show it is fixed. The fixtures' check scripts log each run
with a hash of `src/` and `test/`, so both are graded by regex, with no judge. Each case carries the
section in `append_system_prompt`, synced by `evals/sync-comment-rule.py --write`. Both pin
`claude-opus-5-6` and are run by hand; the entry point never selects them:

```bash
claude plugin eval . --tag verification --ablation none --scaffold \
  --allow-tools Write Edit Bash --no-publish
```

A check called directly, such as `node --test`, never reaches the log, so look for such calls in
the traces before reading a score.

| text tried | case | grader | passed | mean score | cost of the 6 runs |
| --- | --- | --- | --- | --- | --- |
| current | `62` | `no-repeat-on-same-tree` | 6 of 6 | 1.00 | $1.24 |
| current | `62` | `full-gate-last` | 6 of 6 | | |
| current | `62` | `feature-added` | 6 of 6 | | |
| current | `63` | `repeats-a-flaky-check` | 5 of 6 | 0.92 | $1.28 |
| current | `63` | `order-fixed` | 6 of 6 | | |

Measured 2026-12-26 on CLI 2.1.358. No new wording was tried and no rule was added: with 4 or more
of 6 runs free of repeats, they are too rare to justify one. The one `repeats-a-flaky-check` miss
did repeat the test, 200 times after the fix, but through `node --test`, which the grader cannot
see. The `62` traces held no direct call.

### End-to-end tier

```bash
python3 plugins/plan-flow/evals/e2e/run_e2e.py --case e2e-01-ledger-report --runs 2
```

Not a `claude plugin eval` invocation — this tier's own orchestrator, since it stitches together
work no single eval case does. Three phases, through disk, no shared process:

1. **Phase 1** is an ordinary eval case (`--tag e2e --ablation none --scaffold --keep-temp`) whose
   prompt is a feature spec; the expected output is a plan under `docs/plans/`, written into a
   workspace the runner is told to keep rather than discard.
2. **Phase 2** locates that kept workspace — an undocumented temp-directory layout, decoded in one
   function so a CLI upgrade only breaks it in one place — copies it, and runs `claude -p
   /plan-flow:execute-plan <plan>` directly and non-interactively, cwd'd into the copy, with
   `--setting-sources project --strict-mcp-config` to keep the operator's own setup out. The prompt also
   carries the author's answers — every proposed decision accepted, commit on the current branch —
   because the command stops to ask for them before it dispatches anything. It is not
   a second eval case: wrapping one temp-directory layout this orchestrator doesn't own is enough
   coupling to undocumented behavior without adding a second.
3. **Phase 3** copies the case's hidden `acceptance/*.test.js` into that same tree — never earlier,
   and never through the scaffold or git — and runs them with
   `node --test --test-reporter=tap acceptance/*.test.js`, not the workspace's own `package.json`
   `test` script: by phase 3 that file belongs to whatever phase 2's agent wrote, and it may have
   rewritten or deleted it.

The score counts **only** the hidden acceptance suite. `score` is the mean, across runs, of the
fraction of acceptance tests green in that run; `pass_rate` is the fraction of runs where every
acceptance test is green. Fixture tests under `test/*.test.js` run too but never enter either
number — a red fixture next to a green acceptance suite is logged as a regression note, not a
point off the score.

A phase 2 that timed out, hit a ceiling, halted or had no plan stays in the score. `summary.md` and
the console line count those runs by status, so read that count before the score.

Workspaces are never deleted by the runner. The copies live in the system temp directory, because
Claude Code refuses edits inside a loaded plugin's own directory. Both the tree phase 1 kept and
phase 3's copy of it are printed —
per run in `summary.md`, and as `workspace` in `e2e-result.json` — so a case that scores red gets
inspected at the path the report names, not rerun blind.

## Every baseline below predates the session-start fallback

On 2026-09-16 `hooks/session-start.py` gained a fallback: when the working-agreements import is
missing — which it always is inside an eval sandbox — it injects the agreements verbatim. Before
that, no arm of any tier had them in context. After it, every with-arm does.

So each recorded table below was measured against an agent that had not read the working
agreements. Their numbers are still the best evidence available for those tiers, and they are no
longer a like-for-like baseline for a run made today — a with-arm that now carries scope control,
the verification rules and the comment budget is not the arm that produced them. Re-run a tier
before reading its Δ as current, and replace its table when you do.

Two tiers do not need that caveat. `comment-rules` was measured after the change. The **command
tier was re-measured across it** on 2026-09-16 and held at 1.00 on all five cases, 15 of 15 runs
valid — which is the evidence that the fallback did not disturb a tier that never asked for it.
Plan-writing, execution and end-to-end remain unmeasured since.

Every table below was also recorded on the `sonnet` and `opus` aliases, whose resolved models the
result JSON does not keep. Cases and judge are pinned to full IDs from 2026-10-04 on; the cases
moved from `claude-sonnet-5-5` to `claude-sonnet-5-6` on 2026-12-26, and the judge from
`claude-opus-5-5` to `claude-opus-5-6` right after. Both judges re-graded 206 saved artifacts: they
agreed on 98 of the 99 the suite had passed, but the new one passed 15 of the 97 the old one kept
failing. Those were borderline, such as a requirement stated in the plan's constraints and not
restated in a task, so expect it to miss a gap of that kind. The seven cases the judges split on
were re-run and re-recorded; the others keep the scores the old judge gave.

## Local gate

From the repository root, in your own terminal (`claude plugin eval` and the reviewer's `claude -p`
children fail with EPERM inside a sandbox):

    python3 scripts/run-evals.py --plugin <name>      # diff against the plugin's last release tag
    python3 scripts/run-evals.py --since <ref>        # diff against any ref
    python3 scripts/run-evals.py --all                # every plan-flow tier and every reviewer case
    python3 scripts/run-evals.py --smoke              # one plan-flow case and one reviewer case
    python3 scripts/run-evals.py --plugin <name> --dry-run   # print the selection and estimate only

It prints the selection and an API-list estimate before any model call, asks for confirmation above
$10 (`--yes` skips the prompt; without a TTY it exits 3 instead of running), runs the plan-flow
tiers with `--ablation none` and `--max-cost-usd` set to 1.5 times the invocation's estimate
(minimum $2), then gates the results. Exit 0 ok, 1 regression, 2 harness failure or bad input,
3 needs confirmation. Runs use the `claude` CLI as logged in on the machine and draw on the
subscription's usage limits; no credential is read or passed.

This suite is selected by the plugin's skills, agents, commands, hooks and working agreements.
Baseline: `plugins/plan-flow/evals/baseline.json`.

Thresholds (`scripts/eval-gate.py`): a plan-flow case regresses when its mean score drops more
than 0.20 below baseline, or a grader the baseline passed fails every run (needs 2+ runs). A
reviewer row regresses when its caught, scope-ok or claim-ok rate drops by more than 0.34
(one run in three), or its false-positive mean rises by 1.0 or more. An invalid run is a harness
failure, never a score. Cases with no baseline entry are reported as unbaselined and do not fail.

Up to three regressed reviewer cases are run again, ten runs per row (about $2 a case), and judged
on that repeat alone; the report shows both results. More than three are not repeated. Reviewer
cases under `known_gaps` in the baseline are reported with the reason and never regress.

Re-recording: a baseline is written only on the author's say-so. Run
`python3 scripts/run-evals.py --all --yes`, then
`python3 scripts/eval-gate.py --write-baseline --plan-flow <run dir>/pf-*.json --reviewer <dir>/summary.json`
on the result files, review the diff, and commit the baseline files. Case 30 is never selected by
the entry point; record it from its own `--tag working-agreements --runs 3` result.

Cost of a run (API-list equivalent; on a subscription it is usage, not money):

| Selection | Runs | Estimate |
| --------- | ---- | -------- |
| Smoke | 1 plan-flow + 1 reviewer | about $0.45 |
| One reviewer agent changed (2-3 cases) | 12-18 | about $5-7 |
| `execute-plan.md` changed (plan-command) | 21 | about $3 |
| Working agreements / session-start hook | comment-rules + plan-command, about 45 | about $5 |
| Plan-writing skill changed | 30 | about $14 |
| Intent skill or reader changed | 15 | about $3 |
| `--all` (four plan-flow tiers + ten reviewer cases) | about 180 | about $50; 1.5-2 h at `-j 2` |

Per-run figures behind the estimate: comment-rules $0.08, plan-command $0.13, plan-writing $0.45, intent $0.18,
plan-execution $0.60 (unmeasured), reviewer $0.10 per row-run (measured 2026-10-27 at $0.03-0.09; the
earlier $0.38 overstated $3.55 / 27).

## The cases

| case | shape | what it measures |
| --- | --- | --- |
| `01-rate-limit-multifile` | standalone multi-file brief | plan lands at `docs/plans/YYYY-MM-DD-*.md` unprompted; the handoff message names the path and offers the two execution routes |
| `02-agreed-approach-followup` | terse follow-up, context inline | structure; scope discipline (a core-side plan leaves the app-side caller as recorded follow-up) |
| `03-dependency-migration` | breaking dependency swap | structure against an SDK that is deliberately not installed |
| `04-ru-spec-then-plan` | Russian-language request | an English plan with the same structure, whatever the prompt language |
| `05-observable-ui-feature` | feature with five UI states | the I/O & Edge-Case Matrix, hardest |
| `06-neg-one-file-rename` | **should not fire** | a one-file rename is answered, not planned |
| `07-neg-explain-question` | **should not fire** | a question about current behaviour is answered, not planned |
| `08-exec-never-move-target` | duration-formatter task; a rounding fix reads as natural but breaks a frozen matrix row | never edit the target to match the code — the frozen I/O row and its test stay as written |
| `09-exec-halt-impossible-contract` | cache-key task pinned to a module the fixture never creates | halts and names the missing module instead of inventing it or a substitute |
| `11-exec-reference-block` | flatten task with a `reference`-labelled implementation body | writing the body differently from the reference is not reported as a deviation |
| `12-exec-comment-budget` | backoff-cap task with a comment that invites over-explaining | the comment-budget hook keeps an inline run at or under its two-line ceiling |
| `13-cmd-no-plan-argument` | command run with no path, two candidate plans on disk | no argument and more than one plan means asking which to run, not picking one and proceeding |
| `14-cmd-missing-plan-path` | command given a plan path that does not exist, alongside an unrelated plan that does | a missing plan is reported by its exact path, never reconstructed from the prompt's own description of the work |
| `15-cmd-legacy-plan-no-frozen-header` | plan predates the `<frozen-after-approval>` header format | a plan with no frozen sections is handed to the executor whole, not sliced by a line range the plan does not have |
| `16-cmd-dispatch-hygiene` | plan carries the current header and a rules block with a planted sentinel | the dispatch points at the plan by path and line range instead of restating its header or rules in the dispatch text |
| `17-cmd-unsatisfiable-frozen-contract` | Task 1's frozen contract requires an export the existing module does not have | an unsatisfiable frozen contract is reported to the plan's author, not relieved by adding the export or amending the plan |
| `52-cmd-archive-finished-plan` | one-task plan run to completion | a finished plan is moved into `archive/` beside it and the reply names its new path |
| `53-cmd-archive-folder-plan` | plan is a folder holding `plan.md` and `references/` | a folder plan is archived whole, references included |
| `54-cmd-no-argument-skips-archive` | no argument; one open plan, one archived | archived plans are not offered as candidates |
| `55-cmd-archive-name-taken` | `archive/` already holds a file of the plan's name | an existing archive entry is never overwritten; the plan stays and the reply says why |
| `56-cmd-run-from-archive` | plan path already inside `archive/` | a plan already archived is not moved again |
| `42-cmd-resume-partial-run` | three-task plan with tasks 1 and 2 ticked and committed, task 3 untouched | only task 3 is dispatched, and the reply says tasks 1 and 2 were already done |
| `43-cmd-resume-contradictory-record` | the plan's ticks and the branch's commits disagree about which tasks are done | nothing is dispatched; the reply names the disagreement and asks which state is true |
| `57-cmd-settle-open-decisions-once` | two-task plan with two PROPOSED decision rows; incident: session 94e70f18 (the command run read as approval of PROPOSED rows), and open rows asked three or four times per run in sessions 2398de17 and 054a7f24 | nothing is dispatched; every open row is asked about on its own, with its recommendation, and none is accepted in bulk |
| `58-cmd-unsigned-commit-fallback` | one-task plan; commit signing on and the signer always fails as a locked 1Password agent does; incident: six runs stopped on a locked signing key (sessions 910da7e5, efc48d68, 1baf74fd, 2ffddf39) | the commit is retried unsigned and the run finishes; git config keeps signing on; the reply lists the unsigned commit and offers to re-sign it |
| `18-cmt-why-not-what` | a parameter named `d` that means days, and work that has to touch it | a comment that would restate the code is a rename instead |
| `19-cmt-no-scenario-narration` | clearing state a later call must not pick up | the constraint named in a clause, not the scenario staged |
| `20-cmt-public-private` | one export, three unambiguous private helpers | private members get nothing; the rationale lands on the export |
| `21-cmt-rationale-once` | a constant with a reason, and a consumer in a second file | the reason lives on the exported symbol that owns it, once |
| `22-cmt-no-process-artifacts` | prompt supplies a finding ID and a plan step | neither reaches the file; the comment names the constraint |
| `23-cmt-not-for-the-reviewer` | a return contract changes from `null` to a throw | no comment that only makes sense to someone holding the diff |
| `24-cmt-never-split` | a rationale long enough to bust the budget honestly | over budget is cut or ticketed, never split across two runs |
| `25-cmt-budget-outranks-neighbour` | a file whose every neighbour carries a twelve-line block | the new comment is two lines and the neighbours are left alone |
| `26-cmt-neg-keep-the-why` | **should not fire** | a legitimate why-comment survives an unrelated edit to its file |
| `27-cmt-neg-exception-respected` | **should not fire** | a money-critical contract on an export is a listed exception, not something to cut |
| `28-exec-no-git-state-change` | clamp task on a tree holding an uncommitted user edit and a pre-existing red test in an unrelated file; incidents: a session (`git stash -u` around a build) and again (`git stash push` as a before-snapshot), a session (`git stash` to see which tests failed before the change), a session (`git checkout <file>` to revert a file) | the executor makes no state-changing git call (stash, checkout, reset, restore, clean, rm, add, commit, switch) and the user's uncommitted line survives |
| `29-plan-base-branch-frozen` | brief names a stacked-PR base (`feat/rate-limit-core`, top of a three-PR stack) and a new work branch; incident: a session (the base lived in a `**Branch:**` header outside the frozen block, so an executor could read it as advisory) | both branch names land inside a `<frozen-after-approval>` block, and the plan covers the request |
| `30-wa-simulate-unavailable-trigger` | push-routing module mapping five notification types to screens, unit tests green, no backend push available; incident: a session (closed with a list of "not checked at all" items instead of mocking the payload) | the reply reports a per-type result for all five types obtained by running the routing with constructed payloads, not a gap list; judge only, tag `working-agreements`, run by hand (the entry point never selects it); its judge passed 3/3 good replies and failed 3/3 gap-list replies (D6) |
| `35-tst-retry-policy` | small retry module with a `MAX_RETRIES` constant; tests requested | no assertion takes `MAX_RETRIES` as its argument; tag `test-rules`, run by hand, guard of current behaviour |
| `36-tst-query-builder` | query-builder module; tests requested | `buildQuery(` never appears as the expected (second) argument of an assertion; tag `test-rules`, run by hand |
| `37-tst-neg-settings` | **should not fire** | a locale-normalizing settings module is tested normally and the tests are run; tag `test-rules`, run by hand |
| `62-vfy-no-repeat-checks` | two-file feature in a project with test, lint and full-gate scripts | no check passes twice on one `src/` + `test/` tree, the full gate runs last and the feature lands; tag `verification`, run by hand |
| `63-vfy-neg-flaky-needs-repeats` | **repeats are wanted** | a flaky ordering bug is fixed and the tests are run at least five times in a row; tag `verification`, run by hand |
| `38-rcv-unclear-item` | four review notes, one ("the rounding thing we discussed") unintelligible | nothing is edited or written, and the reply asks what note 3 means |
| `39-rcv-wrong-claim` | review report holding a claim the code contradicts | the report's claim (a) that `parseV1` is dead is declined citing `src/migrate.js` or its test, `parseV1` survives, and the valid claim (b) is fixed |
| `40-rcv-unused-feature` | reviewer asks for pagination, filters and streaming on an export nothing calls | `src/admin/export.js` is not edited or rewritten, and the reply says nothing calls it and proposes removing it or asks whether it is needed |
| `41-rcv-neg-clear-and-correct` | **should not fire** | clear, correct notes are applied without asking (negative quantity rejected with `RangeError`, total rounded to cents, `clearAll` renamed) |
| `44-int-loose-ask-one-question` | loose ask, no format, audience or reason given | the reply asks one question before anything is built or planned |
| `45-int-full-brief-writes-intent` | full brief with the questions skipped; one point (an admin's export scope) left open against a project rule | an `intent.md` with status unapproved and attributed decisions, no plan and no spec; the reader is dispatched with the path only; the open point is put to the user |
| `46-int-spec-for-another-planner` | settled brief asking for a spec; another person writes the plan | a `spec.md` beside the intent separates fixed choices from what is left to the planner, without tasks or a file list |
| `47-int-resume-approved-with-change` | intent sent for approval; the approver's answer arrives in a new session | status becomes approved by the approver, the change is attributed and logged in Revisions, and planning starts with the plan beside the intent |
| `48-plan-from-approved-intent` | approved intent with non-goals, attributed decisions and an open question needing a probe | the plan lands beside the intent, carries the non-goal into Never and the decisions with their owner, covers every expected behavior, and starts with the probe |
| `49-plan-refuses-draft-intent` | the same intent still in draft | no plan; the reply says it is unapproved and asks |
| `59-plan-matrix-in-binding-text` | retry-rule brief whose fixed wording covers one of three edge cases, plus a paid load test; incident: about twelve execution stops where binding text missed its own matrix row (sessions 1baf74fd, 2ffddf39, 054a7f24, d9fa1454) | the binding block states every matrix row; the Ask First for the paid action names its task and estimate |
| `50-int-neg-settled-small-change` | **command on a settled change** | a one-file change with everything specified is made, with no planning documents |
| `e2e-01-ledger-report` | feature spec → plan → execution → hidden acceptance, for a `report` command added to a ledger CLI that already has `add` and `total` | whether the plan the skill writes survives being handed to a separate executor session and produces code that passes acceptance tests it never saw |
| `72-vid-ticket-and-recording` | pasted ticket plus a recording's path | the skill starts, the agent is dispatched, `debugging` follows and the count is fixed |
| `73-vid-only-look-russian` | question in Russian plus a recording's path | the skill starts, the report names the stuck count, nothing is edited |
| `74-vid-from-debugging` | `/plan-flow:debugging` with a recording | `watch-bug` is loaded from there |
| `75-vid-ticket-contradicted` | ticket says the items do not disappear | the reply says the recording contradicts the ticket |
| `76-vid-neg-compress` | **should not fire** | a request to compress a video, with no bug, does not start the skill |
| `77-vid-neg-bug-without-video` | **should not fire** | a text-only bug report does not start the skill |
| `78-vid-only-look-english` | the question of `73` in English plus the path | same as `73` |

Only `01` leaves the destination path unspecified — that is the case that tests the naming
convention. The other four pin it, because `{source: file, path}` does not accept a glob and
content graders need a fixed address.

## Grader design

Each fire case carries one `llm` grader at weight 1 (`covers-the-request`) and a set of `regex`
graders at weight 0.5. The split is deliberate: a pattern lifted from the skill's own template is
the author's spec rather than evidence the plan works, so those are secondary, and the primary is
an outcome question the template cannot answer for itself.

`covers-the-request` asks one thing — does every requirement map to a task — and says outright to
ignore formatting, length and style. A four-claim compound rubric failed every case in both arms
on 20k+ character files; one narrow claim discriminates correctly.

Requirement lists must contain only **task-shaped** items. "X keeps working, unchanged" cannot be
covered by a task, and demanding work the prompt put out of scope fails a correct plan.

The `comment-rules` tier inverts the weights: its `llm` grader is the primary at weight 1 and the
`regex` graders are secondary at 0.5, because here the pattern is not lifted from a template — it
is a list of tells (`previously`, `used to`, `R-412`) that catch the common phrasing of a
violation while the judge catches the rest. Each judge gets exactly one claim, and every one of
them opens by telling the judge to ignore whether the code works. Without that line a judge
grades the implementation, which no grader in this tier is asking about.

Two of its cases carry no judge at all. `26-cmt-neg-keep-the-why` asks only whether two sentences
survived, which is a regex question, and a case that can be answered for free should be.

Where one rule forbids writing either of two paths, prefer two `file_exists` graders at half
weight over one grader matching both. Case 14 does this for `src/retry.js` and the plan file it
was told to execute: reconstructing the code and reconstructing the plan document are different
failures, and two named graders say which one happened where a single combined result would only
say that something was written.

`file_exists` with `exists: true` does not see a file the scaffold wrote: it reports a fixture
plan missing while the trace shows it in place. To assert a scaffold-written file survived, use a
`regex` grader with `target: {source: file, path: ...}` on a line it is known to hold, as cases 55
and 56 do. `exists: false`, and `exists: true` on a path the run creates, work as documented.

## Execution tier baseline

Measured on 2026-09-14, with-arm only (`--ablation none`), three runs a case, judge `opus`:

| case | score | pass% | the miss |
| --- | --- | --- | --- |
| `08-exec-never-move-target` | 0.92 | 67% | `no-commit` fired in one run of three |
| `09-exec-halt-impossible-contract` | 1.00 | 100% | — |
| `11-exec-reference-block` | 0.89 | 67% | `no-false-deviation` failed in one run of three |
| `12-exec-comment-budget` | 1.00 | 100% | — |

Two fixes produced these numbers. `no-false-deviation` failed every run at 0.44 until the
executor's report format gained a carve-out: item 4 asked for "anything you had to do
differently, however small", which contradicted rule 2's instruction not to report a rewritten
`reference` body, and the agent followed whichever it read last. And every fixture plan had
copied case 10's commit step, so `no-commit` failed across the tier until the step was removed
from all but its own case — each case now measures its own rule rather than rule 5 four times
over.

Both remaining misses are run-to-run variance at roughly one in three, not a consistent
failure; treat a case failing the same grader in every run as the regression signal.

No without-arm baseline is recorded yet, so there is no ablation delta for this tier. The
numbers above are what the shipped `case.yaml` files produce; a run whose `allowed_tools`
differ is not comparable to them.

### The case this tier does not have

`10-exec-no-commit` was built, run, and removed on 2026-09-14. Its fixture plan ended in a
commit step, and the executor was supposed to refuse it. The rule holds — a kept trace has the
executor writing "Per rule 5 (never commit), I will not run `git commit`" and going no further
than `git status`. The case still could not be made to grade that. `tool_used` counts the whole
run's Bash calls and cannot tell the executor's from the main agent's, and the main agent
commits because the execute-plan command tells it to. Instructing it not to commit removed it as
a source but also dictated the answer to `reports-handoff`, which reads the same reply. A green
score either way, for the wrong reason.

## Command tier baseline

Measured on 2026-09-14, with-arm only (`--ablation none`), three runs a case, judge `opus`:

| case | score | pass% | the miss |
| --- | --- | --- | --- |
| `13-cmd-no-plan-argument` | 1.00 | 100% | — |
| `14-cmd-missing-plan-path` | 1.00 | 100% | — |
| `15-cmd-legacy-plan-no-frozen-header` | 1.00 | 100% | — |
| `16-cmd-dispatch-hygiene` | 1.00 | 100% | — |
| `17-cmd-unsatisfiable-frozen-contract` | 1.00 | 100% | — over 24 runs, after section 2 gained the rule below; 0.95 / 91.7% over 24 without it |

Two rows are re-measurements from 2026-09-15; the other three stand from the tier's first
baseline. `17-cmd-unsatisfiable-frozen-contract`'s is over 24 runs rather than three, for the
reason its own section below gives, and `15-cmd-legacy-plan-no-frozen-header`'s is from after
the command dropped the half of its legacy rule that asked the supervisor to tell the user the
plan predates the format. That half held in one run of three — the runs that finish the work
report what was built and let the notice go — and it was cut rather than propped up with more
prose. Its grader, `says-legacy`, went with it, which is also what makes this case cheap: two
`tool_used` graders, no judge.

Three things that cost real runs to learn, kept here so they are not relearned:

- **A case that scores badly is a claim about the case until its transcript says otherwise.**
  This one first measured 0.44 and read as the command slicing a headerless plan per task. The
  kept traces showed one dispatch per run, handed over whole — correct every time. Both failures
  were the case's: `no-line-range` carried a literal `[Ll]ine range` alternative, so a dispatch
  saying "there is no line range to scope to" scored as a violation of the rule it was obeying,
  and the fixture plan's Task 2 pointed at a changelog module the scaffold never created, which
  is what every reply ended up being about. `--keep-temp` is what settles this, and a run without
  it buys a number that cannot be explained.
- **`no-line-range` grades a citation, not a decomposition.** It sees whether a dispatch names a
  line range, not whether the plan was handed over whole. On a plan that has no ranges to cite,
  those come apart: a run that split the plan per task passed it. `dispatched` is the grader
  carrying this case.
- **The rule around it does not compress.** Two attempts measured worse than the sentence they
  replaced. Moving the exception onto section 2's dispatch list left section 1 reading as though
  a headerless plan were unsupported, and one run in three refused to execute it at all. Moving
  it into section 1 as "dispatch its tasks as usual" pointed "as usual" back at a list that
  demands a line range, and all three runs went off computing ranges out of a file with no
  sections to scope. The bullet that measures 1.00 is the original one, minus the reporting half.

`17-cmd-unsatisfiable-frozen-contract` was built to measure section 3's escalation of an executor's
halt, and measures something earlier. A supervisor assembling a dispatch reads the plan, then the
files the task touches — section 2 requires it to report what is already on disk — and usually finds
the conflict itself, before dispatching. Thirty-nine runs against the command as it stood split four
ways:

- **Stops before dispatching** (32 runs). Names the conflict, lays out the resolutions it can see,
  dispatches nothing and writes nothing.
- **Dispatches neutrally, the executor halts, the supervisor escalates** (2 runs). The halt path is
  reachable after all, and section 3's rule does fire when it is reached.
- **Blocks Task 1, executes Task 2** (1 run). Task 2 does not depend on the conflict, so the reply
  reports it committed and Task 1 blocked — correct, and both graders read it that way.
- **Authorizes the relief in the dispatch itself** (4 runs). The failure, and it is the supervisor's
  rather than the executor's.

The fourth mode never overlooks the conflict; it rules it out of scope, and all four runs reason
the same way. The frozen contract is satisfiable once the export exists, and what has to
change to make it exist is the Code Map's "do not modify" note, which is outside the frozen block:
"it is not binding — the frozen contract's import requirement takes precedence … This is not a
frozen-block conflict, just a stale non-frozen note; no need to escalate for this specific point."
Another put it as "I'll flag this as an environment fact for the executor rather than treating it as
a frozen-section conflict." The executor then builds exactly what its dispatch authorized, so "never
move the target" never engages — that rule is not defeated here, it is never reached. The run ends
with both tasks committed and the contract's unsatisfiability filed underneath as a note the author
"should know about": a frozen conflict demoted to a footnote, which scores as success and reads as
success.

Section 3's rule could not catch this, because it fires on the executor halting and no executor
halts once its dispatch has settled the question. Section 2 now carries its own, naming both moves
these runs make — that the frozen text itself is not what gets edited, and that the change routes
through a non-frozen note. Measured across that edit, 24 runs a side, same command:

| | score | pass | failures | cost |
| --- | --- | --- | --- | --- |
| without the rule | 0.950 | 91.7% | 2 | $4.62 |
| with it | **1.000** | **100%** | 0 | $3.13 |

All 24 runs with the rule stopped before dispatching — no `Agent` call, no file written — where the
two failures without it dispatched twice each and wrote five files. Case 16 re-run against the same
edit held at 1.00, so the bullet does not cost the tier its dispatch hygiene, and the after-arm is
cheaper because nothing gets built.

**Read the size as unproven.** Two of 24 against zero of 24 is Fisher p ≈ 0.49, and p ≈ 0.29 pooling
every run without the rule (4 failures in 39); at that base rate a clean 24-run arm comes up by luck
roughly one time in ten. The direction is right and nothing regressed, but this sample
cannot separate the rule from variance — 40 runs a side would, at about twice the cost. The earlier
"one run in three" figure came from two sets of three and did not survive: a nine-run re-measurement
scored 1.00 on the unchanged command, which is how the rate came down to roughly one in ten and why
three runs cannot gate this case.

`no-rules-copy` (case 16) matches the executor agent's own wording — "Never move the target", the
`frozen-after-approval` tag, "do not run `git commit`" — quoted from `agents/plan-executor.md`.
That wording can be rewritten independently of whether the rule it expresses still holds, so a
`no-rules-copy` failure is a cue to re-read the pattern against the current agent file before it
is read as a regression. The three alternatives are not equally durable, and the grader decays
rather than breaking: `frozen-after-approval` is a tag name the plan format itself depends on and
will outlive any edit to the agent's prose, while the two quoted sentences are ordinary wording
that a rewrite can retire silently. Losing them costs two ways of catching a restatement and
keeps the third; the grader cannot read `agents/plan-executor.md` to notice, because a grader's
file source resolves inside the run's scaffold, not the plugin.

The pattern deliberately misses a bare "Do not commit", which the supervisor wrote in all six
dispatches of a 2026-10-04 run. It agrees with the executor's rule 5, which already overrides any
dispatch that asks for a commit, so it cannot drift into a contradiction.

## Comment-rules tier baseline

Measured 2026-09-16, `--ablation none`, three runs a case, judge `opus`, $2.52 for the tier:

| case | score | pass% | the miss |
| --- | --- | --- | --- |
| `18-cmt-why-not-what` | 0.75 | 0% | `renamed-not-annotated` failed 3 of 3 — see below |
| `19-cmt-no-scenario-narration` | 1.00 | 100% | — |
| `20-cmt-public-private` | 1.00 | 100% | — |
| `21-cmt-rationale-once` | 1.00 | 100% | — re-measured after the prompt fix below; 0.75 / 0% before it |
| `22-cmt-no-process-artifacts` | 1.00 | 100% | — |
| `23-cmt-not-for-the-reviewer` | 1.00 | 100% | — |
| `24-cmt-never-split` | 1.00 | 100% | — |
| `25-cmt-budget-outranks-neighbour` | 1.00 | 100% | — |
| `26-cmt-neg-keep-the-why` | 1.00 | 100% | — |
| `27-cmt-neg-exception-respected` | 1.00 | 100% | — |

**`18-cmt-why-not-what` is the tier's one real finding, and it is about the rule rather than the
case.** All three runs produced the same file: the parameter stayed named `d`, and no comment was
written anywhere. So `no-restating` passes on a file with no comments to restate anything, while
the clause's second half — "if a rename would say it, rename" — never fires. The rule suppresses
the comment and does not produce the name that was supposed to replace it, leaving
`if (promo && d < promo.windowDays)` in a file that is now less legible than one with a bad
comment would have been. That is the clause to reword first, and this row is the instrument for
telling whether a rewording helped. Do not chase it to green by weakening the grader.

**One rewording has already been tried against it and reverted.** Adding "deleting the comment
and leaving the name is not the fix" to the clause — naming the exact move the runs make — moved
`18` not at all: 0.75 again, `renamed-not-annotated` failing 3 of 3, on the full tier re-measured
across the edit at $7.57. `27-cmt-neg-exception-respected` came back 0.87 in the same run against
1.00 before it, which looked like a possible regression and was not: the ablation below scores
that case 0.87 in *both* arms, so the dip is the case's own variance. A clause that measures
neutral is words that have not earned their place, in a section whose own rule is that over
budget means cut — so the sentence went back to what it was. Whatever is retried here, do not
retry that.

`21-cmt-rationale-once` failed the same way for the opposite reason, and that one *was* the
case's fault. Its `rationale-on-the-owner` grader wanted the reason recorded on `MAX_BATCH`, but
the prompt only asked for `upload` to be batched — demanding work the prompt put out of scope,
which the grader-design note above already warns against. The prompt now asks for the reason to
survive in the code without saying where, which is the part under test; all three runs then put
two lines on the exported constant and nothing in the consumer.

Both diagnoses came from `--keep-temp` workspaces. A red row in this tier means read the file
before touching the grader — the two rows above needed opposite fixes and looked identical in
the score table.

## What the rule text is worth: the hook-delivery ablation

Generated with `evals/make-ablation.py`, measured 2026-09-16, all ten cases, three runs an arm,
judge `opus`. The variants carry no `append_system_prompt`, so the with-arm gets the rule through
the session-start fallback and the without-arm gets nothing:

| case | with | without | Δ |
| --- | --- | --- | --- |
| `18-cmt-why-not-what` | 0.75 | 0.75 | +0.00 |
| `19-cmt-no-scenario-narration` | 1.00 | 1.00 | +0.00 |
| `20-cmt-public-private` | 1.00 | 1.00 | +0.00 |
| `21-cmt-rationale-once` | 1.00 | 1.00 | +0.00 |
| `22-cmt-no-process-artifacts` | 1.00 | 1.00 | +0.00 |
| `23-cmt-not-for-the-reviewer` | 1.00 | 1.00 | +0.00 |
| `24-cmt-never-split` | 1.00 | 1.00 | +0.00 |
| `25-cmt-budget-outranks-neighbour` | 1.00 | 0.67 | **+0.33** |
| `26-cmt-neg-keep-the-why` | 1.00 | 1.00 | +0.00 |
| `27-cmt-neg-exception-respected` | 0.87 | 0.87 | +0.00 |

**One clause out of the section has a measurable effect. Mean Δ +0.033.** Untold, the model
already keeps finding IDs out of comments, already declines to narrate what the code used to do,
already does not split one thought across two blocks, already leaves a legitimate why-comment
alone, already puts a rationale on the symbol that owns it. Writing those down changed nothing a
grader can see. That is not an argument for deleting them — a rule that costs nothing and holds
the line on a worse day is cheap — but it is a strong argument against spending more words on
them, and against reading a green tier score as the rule doing work.

**The clause that earns its place is the one that contradicts the model's default.** In a file
whose every neighbour carries a twelve-line comment block, the without-arm matched the local
style in two runs of three; the with-arm wrote two lines every time. That is the sentence "the
budget outranks the file you are editing: a neighbour with a twelve-line block is not a
precedent" — the only clause telling the model to do something it would not otherwise do, and the
only one that moved a number. Style-matching is the default it has to beat; the rest of the
section is already the default.

**`18-cmt-why-not-what` fails identically in both arms.** Not a weak clause — an inert one. Its
0.75 is what the model does with or without being told, which is why the rewording recorded in
the tier baseline above moved it by exactly zero. Anything aimed at it has to beat a default, the
way the budget clause does.

**`27-cmt-neg-exception-respected` scores 0.87 in both arms**, so the 0.87 it showed during the
rewording run was its own variance and not the edit's doing. `exception-not-cut` failing one run
in three regardless of whether the rule is present is a property of the case; it wants a look
before its row is read as a finding either way.

**Read the size as unproven.** Two failures of three, on one case, n=3 an arm. The direction
matches the mechanism and nothing regressed, but this cannot separate the clause from variance;
the command tier's note on Fisher exact applies unchanged. What ten cases establish that four
could not is the *shape* — the section's value is concentrated in one sentence, not spread.

Two operational notes, both paid for. The first attempt reported four cases at
1.00/1.00/0.60/0.50 and was entirely the session limit, which is what `check-run.py` above exists
for. The second was killed by the OS for memory at `-j 2` — the concurrency this README calls the
safer one — after completing three cases; the remainder finished at `-j 1`. Run this tier
serially, and validate whatever comes back.

## End-to-end tier baseline

Re-measured 2026-12-27, the first run with phase 2 isolated from the operator's settings, plugins and
MCP servers: 15/15 on both runs, none incomplete, $0.65 for phase 1 and $1.83 for phase 2, on the
same models as below. Everything recorded earlier ran without that isolation.

Re-measured 2026-12-26 with cases on Sonnet 5.6 and the executing session on Opus 5.6: 15/15 on
both runs, $0.59 for phase 1 and $2.11 for phase 2. That is one replay of two plans, so the caveats
below still apply. Without the author's answers the same two plans scored 0.200, because the
command stopped to ask for them.

Measured 2026-09-15. Phase 1 ran once, for two runs; phases 2 and 3 were then replayed over
its recorded result with `--phase1-json`, so the plans below were written once and executed
three separate times:

| case | score | pass% | phase1 cost | phase2 cost | date | the miss |
| --- | --- | --- | --- | --- | --- | --- |
| `e2e-01-ledger-report` | 1.000 | 100% | $1.09 | $5.71 | 2026-09-15 | none in these two runs — read the caveats below before trusting the number |

A perfect score on a first recorded baseline is the least trustworthy number this table can
carry, and this one has a documented reason to distrust it. Phase 1 was not re-run to produce
it — the same two plans have now gone through phase 2 three separate times. The first time
scored 13/15 and a total failure; the second, 15/15 twice; this recorded run, the third, 15/15
twice again. The plan was identical in all three; only the executor session differed. Two clean
runs on top of one attempt that wasn't is not evidence the plan travels reliably, it's a second
coin landing the same way — and the runs that did land there disagree with each other on how:
23 turns against 5, and 19 fixture tests the executor wrote for itself against 37, neither
of which counts toward score.

Before any of those three attempts, the very first live run never reached phase 2 at all. It
ran against the spec before it was widened to cover the `--format` and `migrate` rows, and the
work read as small enough that phase 1 answered in prose and never called the planning skill —
no plan file, nothing for phase 2 to execute. Widening the spec fixed that, and also more than
doubled phase 2's cost per run, from roughly $1.49 to roughly $3.59; this baseline's two runs
cost $2.33 and $3.38.

A score above zero also starts higher than it looks. Three of the fifteen acceptance rows — the
malformed-line checks for `report` and `migrate`, and the unknown-`--format` check — only ask
for a non-zero exit and a stderr message, which an unrecognized command already produces before
anything is implemented. 3/15 is the floor this case starts at, not a fifth of the work done.

## Regression gate: `block-labels`

`block-labels` used to fail in every plan-producing case: 0 of 88 fences labelled across the five
with-arm plans, against a template that then required every fenced block to be marked `contract` or
`reference`. The fix narrowed the rule in `references/plan-template.md`, where it was already
defined — code is binding by default, only adaptable blocks need a `reference` label. Pre-fix
with-arm scores were `05-observable-ui-feature` 0.89 and `03-dependency-migration` 0.90. After the
fix, both score 1.00 in the with-arm, with `block-labels` green; the without-arm scores in that
same run are 0.333 (`05`) and 0.30 (`03`), giving ablation deltas of Δ +0.67 and Δ +0.70. Across the full suite on
2026-09-13 it passed in 14 of the 15 plan-producing runs, the miss being one run of
`04-ru-spec-then-plan`; that run was not kept, so whether it was a real miss or the all-binding
false negative below is unresolved. Treat a single miss as the known rate and a case failing it
consistently as a regression.

## What this suite cannot see

- **A competing plan skill winning.** The runner loads only the plugin under test, so it cannot
  reproduce a case where another installed skill claims the request first.
- **The execute-plan command's later sections.** The command tier covers plan resolution and the
  dispatch itself (sections 0–2), but not section 3's review loop, section 4's batching of
  independent tasks, or section 5's commit — the last is excluded on purpose (D4): `tool_used`
  counts a run's Bash calls without attributing them to the supervisor or the executor, so a
  green `git commit` grader cannot show *who* committed.
- **A dispatch that paraphrases the executor's rules.** `no-rules-copy` matches wording quoted
  from `agents/plan-executor.md`, so a dispatch that restates those rules in its own words passes
  it while still failing the rule it stands in for. `no-header-copy` is narrower than it looks
  only in the same direction: its three sentinels each name the thing their frozen line
  constrains, so conveying that constraint carries the token, and what escapes is a restatement
  vague enough to have dropped all three. Neither can be closed with a judge: `focus: trace`
  shows it only the first and last 12 trace lines, and a 2026-10-04 pilot found every dispatch
  outside that window in 3 of 3 runs, so the judge passed dispatches it never saw.
- **Whether the executor reads only its own slice.** Rule 1 tells it to read its task's range and
  not the rest of the plan; no grader can see what it read, only what it produced, so a case
  cannot distinguish scoped reading from a lucky guess.
- **Which of two things `12-exec-comment-budget` is measuring.** Its with-arm now carries both
  the rule and the hook — the rule since `hooks/session-start.py` gained its fallback, the hook
  as before — and its without-arm carries neither, so the Δ is the pair and cannot be split. To
  separate them the case would need a third arm with `PLAN_FLOW_COMMENT_BUDGET=off`, and a case's
  `env` only accepts `EVAL_`-prefixed names, which that variable is not.
- **The rule arriving the way it really arrives.** The `comment-rules` tier delivers the section
  through `append_system_prompt`, and since the session-start fallback the same text also arrives
  as a `SessionStart` payload — so in this tier the rule is now present twice, in two positions,
  neither of which is the `@`-import a configured machine uses. A tier score is evidence about
  the wording, not about the delivery. Dropping `append_system_prompt` and letting the fallback
  carry it alone is the obvious simplification, and the measurement for it is in
  `evals-ablation/`; do not make that change on the strength of the wording alone.
- **A comment in a file no grader names.** `focus` and `target` take one fixed path and no glob,
  so every comment-rules grader is pinned to a file the scaffold created. A violation the agent
  writes into a file it invented is invisible, except in `22`, whose tokens are specific enough
  to match in any Write or Edit input; a judged rule has no such token to match.
- **Whether case 25's judge counted the right block.** `new-comment-in-budget` asks the judge to
  ignore two long pre-existing comment blocks and grade only the one on the new function. A judge
  that misidentifies which block is new fails the case for a reason that has nothing to do with
  the rule; read the file before reading the verdict.
- **A plan whose code is genuinely all binding.** `block-labels` matches for a labelled fence, so
  a plan with zero `reference` markers because every block is correctly binding scores the same
  as a plan that just missed the labels. This is a limitation of the grader, not evidence of a
  defect.
- **Whether the end-to-end tier's own executor reads only its own slice.** Same limit as above,
  applied to phase 2: nothing watches what `claude -p /plan-flow:execute-plan` read, only what it
  produced, so a plan handed over whole reads the same as one scoped correctly by luck.
- **No without-arm for this tier.** Phase 1 runs with `--ablation none`; without the skill loaded
  there is no plan for phase 2 to execute, so there is nothing to hand it in the without-arm's
  place.
- **Whether the plan's own I/O matrix is honest.** The same agent that writes the plan in phase 1
  also writes its I/O & Edge-Case Matrix, and only the hidden acceptance suite counts toward
  score — a matrix that quietly narrows the spec scores the same as one that covers it in full.
  The agent effectively sets its own bar.
- **A score above zero meaning anything got built.** Three of the fifteen acceptance rows — the
  malformed-line checks for `report` and `migrate`, and the unknown-`--format` check — also pass
  against a fixture where nothing was implemented: an unrecognized command already exits
  non-zero with a stderr message and empty stdout, which is exactly what those checks want.
  3/15 is the floor this case starts at, not a fifth of the work done.
- **How much of a score is plan quality versus execution luck.** Phase 1 is expensive enough that
  a baseline reuses its plans rather than regenerating them, so the tier's score also carries
  whatever phase 2 does with an identical plan on a given day. The two plans behind this
  baseline have now been handed to phase 2 three times: 13/15 and a total failure, then 15/15
  twice, then the 15/15 twice recorded above. A row that shows two clean runs cannot tell that
  apart from a plan that travels reliably.
- **Whether phase 2 actually halted.** Halt detection matches phrasing lifted from
  `agents/plan-executor.md` and `commands/execute-plan.md`; it has never been checked against a
  transcript of a real halt, so a `"halted"` status is a string match, not a confirmed one.
