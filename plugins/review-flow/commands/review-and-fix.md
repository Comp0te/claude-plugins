---
description: Review the current branch, fix what the review found and re-check the fixes — up to two fix passes, each committed locally. The review runs in a nested agent, so only its verdict reaches this session. Never pushes. With --auto it asks nothing: recommended decisions are taken, recorded and reported.
argument-hint: [--auto] [base-branch]
---
<!-- Text between shared:NAME markers is generated from shared/: edit the source there and run scripts/sync-shared.py. -->

Take the current branch from finished to reviewed, fixed and re-checked. You drive the loop from this session: a nested agent runs the review and hands back a verdict, fixers change the code, you run the gate and commit, and a second nested agent re-checks. **This command edits code and commits locally. It never pushes, never opens a pull request, and never amends or rebases.**

`$ARGUMENTS` may carry `--auto`, in any position. What is left is the base branch.

The findings stay on disk, in the handoff file. What reaches this session is the verdict and the blocker list. Keep it that way: do not read the handoff's bodies in bulk, and do not paste one agent's report into another's dispatch.

## Operating assumptions

<!-- shared:operating-assumptions -->

This flow assumes nothing about the session's configuration beyond the tools it names. Three
things it would otherwise inherit from a personal setup are stated here instead, because a
rule that lives outside this file is enforced on one machine and silently absent on every
other one, and the flow looks identical either way.

- **Dispatching the agents this flow names is part of running it.** Do not ask for
  confirmation before each one, and do not substitute doing the work inline to avoid the
  dispatch — the whole point of a separate reviewer is that it reads the code without this
  session's framing.
- **A check that was not run is reported as not run.** Never write "verified", "passing" or
  "confirmed" for something you did not execute and whose output you cannot quote. Where a
  step was skipped, say so and say why. A confident summary of an unrun check is the one
  failure this flow cannot detect in itself.
- **A report marked partial is not a finished check.** An agent that reaches its turn limit still
  comes back as `completed`, with a note that the output is partial. Send it one `SendMessage` to
  continue. If it stops at the limit again, or cannot be continued, keep what it reported and name
  the check as not finished — never as clean, and never as a verdict on what it did not reach.

<!-- /shared:operating-assumptions -->

## 0. Before anything runs

- **No tracked change may be pending.** `git status --porcelain --untracked-files=no` prints anything → stop and ask the user to commit or stash. The loop commits each fix pass, and pending work would be read as part of a fix. Untracked files are left alone: keep the list `git status --porcelain` prints now, so that a file a fixer creates can be told from one that was already there.
- **A detached `HEAD` stops the run.** Fix commits need a branch to land on.
- **This is for the user's own branch.** Run

  ```bash
  gh pr view --json isCrossRepository,headRepositoryOwner \
    | python3 "${CLAUDE_PLUGIN_ROOT}/scripts/execution-trust.py" --viewer "$(gh api user -q .login)"
  ```

  When `gh` answers that there is no pull request, or no remote, the branch is the user's own. Any verdict other than `trusted` stops the run: this command executes and edits the branch's code, and it does not ask for consent to do that to someone else's.
- **Record `start_head`** for the final report: `git rev-parse HEAD`, or the handoff's `head SHA:` when this run picks up a loop that already has a `fix-pass:` or `auto-fix:` line.

### Find where the run stands

Work this out from the handoff file and `git log`, before the first dispatch and again whenever this conversation was compacted or resumed — never from memory of the run. Tracked changes pending on such a re-read are a pass cut short: go on from what the diff and the fixers' reports show is done, and dispatch no finding twice. Where that cannot be told, stop and report. Take the newest `.claude/reviews/branch-<slug>-*.md` of the current branch that is not a `-deferred.md` file, `<slug>` being the branch name with `/` replaced by `-`, and read its header. The first row that matches decides:

| What the header shows | Where the run is |
| --- | --- |
| no file; or no `fix-pass:` or `auto-fix:` line and a `head SHA:` that is not `HEAD` | section 1 |
| no `fix-pass:` or `auto-fix:` line, and `head SHA:` is `HEAD` | section 2 — a review of this exact head already exists, and it is not paid for twice |
| the last `rechecked:` line names `HEAD` | section 5 |
| the last `fix-pass:` or `auto-fix:` line names `HEAD` | section 4 |
| `fix-pass:` or `auto-fix:` lines, and `HEAD` is none of the above | stop and ask whether to start a fresh review: the branch has moved since that loop |

**A reused review stops where a fresh one would.** Before section 2 takes a handoff that already existed, read `check/test gate:` and `ready:` from its header. `fail` is handled as `GATE: fail` is in section 1, but only when the second row matched: after a fix pass that line describes the head that was reviewed, not this one. `no` is handled as `READY: no` is there, for each id it names whose `verdict:` is empty and which has no `decision:` line. A header without these lines stops nothing.

### How to ask

**Every decision this command puts to the user is asked the same way.** Use the session's interactive question tool where it has one; otherwise send a plain message of the same shape.

- **The question stands on its own.** The finding's id, its `file:line` and its consequence are in the question, not in an earlier message the user may not be looking at. This holds for a question that closes the report too: a finding's number never stands without a few words on what the finding is.
- **Two to four concrete options, the recommended one first and marked as recommended,** with one line on why. For a finding, read that one finding's record in the handoff to form it — the suggested fix, the evidence, what the fixer said it needs. A question with no recommendation hands back the judgement the user started this command to get.
- **A finding marked `bypassed: same check, another input` is asked about as a choice of approach.** Recommend the approach that does not depend on listing inputs, as the re-check worked it out, and say what adding one more case would leave open. It never goes to a fixer without a `decision:` line.
- **Questions that are ready at the same moment go out together,** never one per turn.

A stop that is not a decision — pending tracked changes, a red gate, a changed tree — is reported, not asked.

### With `--auto`: nothing waits for the user

`--auto` is for a run nobody is watching. Every point in this command that would ask becomes one of the two things below, and a stop that was never a question stays the stop it was.

**A decision that has a recommendation is taken.** Form the question exactly as *How to ask* says — the options, the recommended one, its reason — then take the recommended option instead of asking. This covers every decision the command asks for: a `NEEDS-DECISION` finding, a blocker a fixer deferred, a question on a nested agent's `QUESTIONS:` line, and whether to start a fresh review when the branch has moved since an earlier loop — start one. The exception is a finding that a red gate's `covered by` names: when it needs a decision, no option is taken and no `decision:` line is written, and the run stops as section 3 says.

**Where nothing can be recommended, nothing is taken.** When the choice turns on intent that neither the code nor the handoff shows, or the recommended option would leave the machine or change the environment — a push, a pull request, a new dependency, deleting something this run did not create — write `verdict: deferred — needs the user: <the question>` on the finding and go on without it. A recommendation invented to keep the run moving is worse than a finding left open.

**`accepted` is never written in this mode.** It says that a person chose to leave the problem in. An auto decision that settles a finding without a code change is `verdict: deferred — <the option taken>` with its `decision:` line, and the finding goes on blocking.

**A change of approach is taken only where it stays inside what the user decided.** For a finding marked `bypassed: same check, another input`, take the recommended approach when it contradicts neither the requirement nor a decision a person made, and removes no protection. Otherwise it is `deferred — needs the user`, as above; do not add the case in its place.

**Record a decision before acting on it**, so that a run cut short still shows what it decided:

- on a finding, directly under its `verdict:` line: `decision: <the option taken> — auto: <why it was recommended>; not taken: <the other options>`;
- for a decision that belongs to no finding, in the handoff header: `auto-decision: <the question> → <the option taken> — <why>`.

`auto:` is what tells a reader of the file that no person made this call. In this mode, never write a `decision:` line without it.

**A fix that rests on an auto decision gets a commit of its own.** Leave such findings out of the pass's groups. Once the pass is committed — or at once, where the pass had nothing else in it — dispatch them one at a time: one `finding-fixer`, its diff reviewed, the full gate run, then one commit for that finding alone, and one line in the handoff header:

```
auto-fix: F<n> @ <full commit sha>
```

That commit is what makes the decision reversible: undoing it is one `git revert`. A blocker a fixer deferred is decided and fixed the same way **before** section 4's re-check is dispatched, so the re-check reads it — after pass 2 as well, where it belongs to that pass and is not a third one. An `auto-fix:` line never counts as a pass.

A defective diff or a red gate on such a fix is handled as in section 3: it goes back to the fixer once, and a second one stops the run. After the last of these commits, go to section 4 even when the pass itself was empty or changed no code.

**A stop ends the run.** Pending tracked changes, a detached `HEAD`, a branch that is not the user's own, a gate that is red before any fix with a failure no finding covers, or whose covering finding needs a decision, a gate still red after its one re-dispatch, a changed tree, a second defective diff, a commit that failed for anything but signing: the report's first line says what stopped the run.

**The report is also written to disk**, at `.claude/reviews/reports/branch-<slug>-<shortsha>.md` — the handoff's file name, one directory down, where nothing that reads handoffs will take it for one. A run stopped before a handoff exists uses the short SHA of `HEAD`, and `detached` as the slug where there is no branch. Before writing, confirm git ignores the directory: if `git check-ignore -q .claude/reviews/` fails, append `.claude/reviews/` to `.git/info/exclude`, never to a tracked `.gitignore`. It opens with two sections, before anything section 6 lists:

- **Decisions taken for you** — per decision: the question, the options, the one taken and why, the commit that carries it or "no code change", and `git revert <sha>` as the way to undo it. `None.` when there were none.
- **Left for you** — what was not decided, and why nothing could be recommended.

## 1. Review, in a nested agent

Dispatch **one** general-purpose agent, in the background, with this brief and nothing else:

> You are running a pre-PR review of the repository at `<absolute path>` from inside a subagent. Invoke the skill `review-flow:branch-review` with the argument `<base branch, or none>` and follow it exactly as written. You are the "main loop" it refers to, and dispatching the agents it names is part of the job.
>
> Four things differ from what the command says:
>
> - **You cannot ask the user anything.** Where the command would ask, take the path it gives for no answer and put the question on the `QUESTIONS:` line of your return, as you would have asked it, with the answer you would recommend and why.
> - **Write no chat report.** The handoff file and the deferred-work log are written as the command says. Your final message is the return below and nothing else.
> - **Waiting.** Dispatch every agent with `run_in_background: false`, the parallel ones in one message, also where the command says background: the reports come back as the results of those calls, and there is nothing to wait for. In a headless run no report cuts a wait short, so a background dispatch there costs the whole timer. Only when a result says the agent was launched in the background anyway, wait. Make a wait the only tool call of its turn. An agent's report arriving cuts the wait short: that is the wake-up, not a failure. The interrupted call moves to the background and its timer keeps running: stop it with `TaskStop`, by the ID its result gives, before you wait again or return. Then wait again if others are still out.
> - **Stop early** if you have no Agent tool, or if dispatching an agent the command names fails. Say which, and do not do the reviewers' work yourself.
>
> Return exactly these lines, then one line per blocker — id, `file:line`, the consequence in a clause:
>
> ```
> READY: yes | after-blockers | no
> BLOCKERS: F<n>[, F<n>]* | none
> NEEDS-DECISION: F<n>[, F<n>]* | none
> TALLY: critical <n>, high <n>, medium <n>, low-dropped <n>
> GATE: pass | fail — <clause>[; covered by F<n>[, F<n>]*]
> TREE: unchanged | changed — <paths>
> NOT-RUN: <check — reason>[; <check — reason>]* | none
> QUESTIONS: <question — recommended: <answer>, <why>>[; <question — recommended: <answer>, <why>>]* | none
> HANDOFF: <absolute path>
> DEFERRED-LOG: <absolute path> | none
> ```

While it runs, do nothing to the tree. Its completion arrives on its own: do not poll for it, and do not open its transcript.

When it returns:

- **It stopped early, or returned no `HANDOFF:` path** → run `/review-flow:branch-review` in this session instead, and say in the final report that the review ran here, and why.
- **`GATE: fail` with `covered by`** → go on. The review already explains every failure, and section 3 fixes those findings before any other.
- **`GATE: fail` without it** → stop and report it. Fixes on top of a failure nobody has explained cannot be told apart from what broke it.
- **`TREE: changed`** → stop and report the paths. Do not restore anything yourself.
- **`READY: no`** → stop before any fix. Show the user each `NEEDS-DECISION` finding — id, `file:line`, the consequence — and ask what they want done with it. An answer that settles it without a code change is recorded as *accepted*, below. An answer that chooses a fix is written directly under its `verdict:` line as `decision: <their call>`, where the fixer reads it. Then continue.
- **Recording what the user accepted.** Only an answer the user gave in this run, to leave the finding as it is, is written as `verdict: accepted — <their call>`. A fixer's `deferred`, a recommendation nobody answered and an auto decision never are. In the same edit take the id off `blockers:` and `ready:`: with no blocker left they read `none` and `yes`, and with blockers left but no id after `no`, `ready:` is `after-blockers`. The exception is a finding that explains a failing gate: accepting it does not turn the gate green, so its id stays on both lines and section 3's rule on covering findings applies.
- **`QUESTIONS:` is anything but `none`** → put each question to the user now, before the next step, with the agent's recommended answer as the recommended option. What the agent skipped for want of an answer is not done, and the report must not read as if it were.
- **Check the file against the return:** `grep '^blockers:' <handoff>` lists the ids that were returned. Where the two differ, the file wins, and the final report says so.

## 2. Choose what this pass fixes

Build the index from the file, without reading the bodies:

```bash
grep -n '^### F\|^file:\|^severity:\|^scope:\|^consequence:\|^verdict:\|^recheck:' <handoff>
```

- **Pass 1** takes every finding with `scope: introduced` and an empty `verdict:` — the blockers, and the findings that do not block as well. A cleanup made while the file is open costs less than the same cleanup as its own change later.
- **Pass 2** takes only the ids on the `blockers:` line that have an empty `verdict:`: what the re-check found still open, and anything blocking that it found new.
- **Never in a pass:** a `scope: pre-existing` finding, which stays in the deferred-work log; a finding whose `verdict:` is `dropped`, `rejected`, `deferred` or `accepted`; a finding still waiting on the user's decision.

A pass with nothing in it → section 6, except where section 3's rule on covering findings stops the run.

## 3. Fix pass

**Group the findings by file.** Findings that cite the same file form one group, and groups with no file in common may run at the same time. A group of more than eight findings is split, and its parts run one after another.

**Dispatch one `finding-fixer` per group — the groups that share no file, in one message.** A dispatch carries exactly this:

1. the handoff path and the group's finding ids;
2. the files that the other groups running now hold;
3. the gate's state at this head, as a fact — on a run resumed after a fix pass it is green, since a pass is committed only then.

**A red gate is repaired first.** When pass 1 starts from a gate that failed with `covered by`, dispatch only the findings it names, grouped by file, with the failing output as the gate's state — for a reused review, from those findings' `evidence:` lines. Review their diff as below, then run the full gate. Green → dispatch the rest of the pass; it all goes into the pass's one commit. Red → the rule for a red gate after a fix pass, below, applies here.

**A covering finding that is `rejected`, `deferred` or `accepted`, before or after that dispatch, stops the run** unless the gate is green. Record only the `rejected` and `deferred` verdicts, and leave any changes uncommitted: a `fixed` is never recorded without its commit. The report says what the finding needs, and that an answer goes into the handoff as `decision: <their call>` under an emptied `verdict:` line, where the next run takes it. Where changes were left in the tree, it adds that stashing them keeps this handoff in use, while committing them makes the next run start a fresh review that does not read it.

Never restate a finding or the fixer's rules: it reads its findings from the file and carries its own contract. **On pass 2, run the fixers on a more capable model** when your tooling lets you choose one.

**When the fixers return, review the diff, not the tree.** `git diff`, plus every untracked file that is new since section 0's list or named in a fixer's report, is the review surface. A defect is any of: a change outside the paths the reports of this pass list; a test weakened, skipped or deleted; a `fixed` with neither a test nor a stated reason for having none; a change for a finding that was not dispatched in this pass. Re-dispatch that group once, naming the defect. A second defective return stops the run, with the changes left in the tree, uncommitted, for the user.

**Run the repository's full gate once, after the last group returns.**

<!-- shared:gate-exit-status -->

**Capture the gate's real exit status.** If you pipe its output through `tail` or `head` to keep the transcript short, the status you see belongs to the pager, not to the gate — a suite that crashed will report success. Do not rely on remembering this. Run it in this shape:

```bash
set -o pipefail
<the repo's own check/test gate command> 2>&1 | tee <scratch>/gate.log | tail -40
echo "GATE EXIT=$?"
```

`tee` keeps the whole log, so when a sub-step fails you can read *which* one without re-running the suite; `pipefail` is what makes `$?` the gate's own status rather than the pager's, since without it a pipeline reports only its last command and `tail` always succeeds.

**Use `$?` with `pipefail`, never `${PIPESTATUS[0]}`.** `PIPESTATUS` is a bash array, and the shell running this may be zsh, where it is simply unset: the line prints `GATE EXIT=` — an empty string, which reads as "nothing to see" rather than as a broken check. Lowercasing it is not the repair either, because zsh's `pipestatus` is 1-indexed, so `${pipestatus[0]}` is empty too and `${pipestatus[1]}` is the value bash calls `[0]`. `pipefail` plus `$?` is identical in both shells and preserves the exact code — measured: a sub-step exiting 2 reports 2, not 1.

The stakes are the reason this is spelled out: the block exists to stop a crashed suite from being read as a pass, and an empty `GATE EXIT=` is the same failure wearing the check's own clothes. If you split the gate into its sub-steps — which is what an environment artifact of the kind below can force — every one of them needs its own `set -o pipefail` and its own `$?` read *immediately* after the pipeline, before any other command overwrites it. A step whose only evidence is *empty output* is reported as "no diagnostics printed", never as "exit 0" — and a step whose exit status came back empty is reported as "status not captured", never as green.

A gate that is red for a reason other than an environment artifact is the result, and the rule after this block says what this command does with it. Environment artifacts — a test runner that needs a flag to start, stale or missing dependencies, a missing native module — are things you can name and re-run past, using that second result. A failure you have merely decided to be relaxed about is not one.

<!-- /shared:gate-exit-status -->

After a fix pass, a red gate goes back once, with the failing output, to the group whose files the failure names or whose change caused it. Still red → stop, leave the changes uncommitted, and report.

**Record the verdicts.** Write each fixer's verdict on its finding's `verdict:` line — `fixed`, `rejected — <why>` or `deferred — <why>` — editing that line in place. One `verdict:` line per finding, always.

**Record what the fixers noticed outside their findings.** Each report ends with *Seen, not touched*. Left there, a problem is lost: no re-check, ticket or report reads it. So take every entry, and anything you noticed yourself while reviewing the diff, before the re-check is dispatched — from then on that agent is editing the file:

- **Check it first.** Read the lines it names. Not real, or already a finding in the file whatever its verdict → leave it out.
- **Classify it** as `/review-flow:branch-review` does. `scope:` is `introduced` only when the branch or one of its fixes caused it: where the code at the base does the same, it is `pre-existing`. Low → leave it out.
- **Append it to the handoff** under the next free `### F<n>`, with the keys and one-key-per-line syntax the file already uses, `evidence: grounded: <the lines you read>`, `found-by: finding-fixer` (or `main loop`) and an empty `verdict:`. A `pre-existing` one also gets an entry in the deferred-work log — the handoff's name with `-deferred` before `.md`, created where there is none — as a list item with the keys `source:` (`review-and-fix <branch> @ <shortsha> — F<n>`), `date:`, `summary:` and `evidence:`.
- **Put its id on `blockers:`**, and turn a `ready: yes` into `after-blockers`, when it is `introduced` and either Critical or High, or a Medium that blocks under *Verdict* in `/review-flow:branch-review` and no `rechecked:` line exists yet. Any other is a follow-up.

It is not fixed in the pass that noticed it. A blocker goes to the next pass, if there is one.

**A pass that changed no code is not a pass.** When every finding came back `rejected` or `deferred`, the verdicts and what the fixers noticed are recorded and nothing else happens: no commit, no `fix-pass:` line, no re-check. Ask about any deferred blocker, as below. Where an answer chose a fix, go back to section 2; otherwise go to section 6.

**Otherwise commit the pass — one commit, local.** Stage the exact paths from the fixers' reports, never `git add -A`. A file that was already untracked before the run is committed whole, so the final report names it. Subject and body say what changed in the code's own terms, in the repository's commit style. **No finding ids, and no mention of a review or of an AI tool**, in this commit or in an `auto-fix:` one: the handoff is not in the repository, so an id there points at nothing. Which findings a commit closed is recorded here instead, as one line appended to the handoff header:

```
fix-pass: <n> @ <full commit sha> — F<n>[, F<n>]*
```

If the commit fails because it could not be signed — its output names gpg, `ssh-keygen -Y sign`, 1Password, or a failure to sign — retry that one commit with `git -c commit.gpgsign=false commit` and go on. Keep its short SHA for the final report. Never change git config to get past it, and never retry unsigned for any other failure: a hook or a rejected message is a stop.

**A blocker a fixer deferred goes to the user at once, not to the final report.** As soon as the pass is committed and section 4's re-check is dispatched — the question does not wait for it — show each finding on the `blockers:` line that came back `deferred`: id, `file:line`, the consequence, and what the fixer says it needs. Ask what they want done with it. **Write the answer to the handoff only once the re-check has returned:** until then that agent is editing the same file.

- **They settle it without a code change** → its `verdict:` line becomes `accepted — <their call>`, recorded as section 1 says.
- **They choose a fix** → empty its `verdict:` line and write `decision: <their call>` directly under it. The next pass takes it, and the fixer reads the decision from the file.
- **After pass 2** the question is still asked and the answer recorded, and the report says it was not applied: there is no third pass.

Ask about a finding once. A second `deferred` on the same finding goes to the report.

## 4. Re-check, in a nested agent

Dispatch one general-purpose agent, in the background, with the brief from section 1 changed in three places: it is re-checking fixes rather than running a review; the skill is `review-flow:branch-recheck`, with the handoff path as its argument; and it is told the gate result you just got at this head, as a fact that is not to be established again. A run resumed here has no such result: run the full gate first, in the shape section 3 gives, and stop if it is red. It returns:

```
RECHECKED: <n>  FIXED: <n>  PARTIAL: <n>  NOT-FIXED: <n>  INCONCLUSIVE: <n>
NEW: <n>  LOW-DROPPED: <n>
READY: yes | after-blockers | no
BLOCKERS: F<n>[, F<n>]* | none
NEEDS-DECISION: F<n>[, F<n>]* | none
TREE: unchanged | changed — <paths>
NOT-RUN: <check — reason>[; <check — reason>]* | none
QUESTIONS: <question — recommended: <answer>, <why>>[; <question — recommended: <answer>, <why>>]* | none
HANDOFF: <absolute path>
```

Handle the return as in section 1, with one difference: an agent that stopped early is replaced by running `/review-flow:branch-recheck` in this session.

## 5. Another pass, or the end

Decide this once the user has answered whatever section 3 put to them and the answers are in the handoff. Count the `fix-pass:` lines in the header.

- **No blocker with an empty `verdict:`** → section 6.
- **Fewer than two passes done, and blockers with an empty `verdict:`** → section 2, the next pass.
- **Two passes done** → section 6, whatever is left. **There is no third pass**, and none is offered for a finding that is not on the `blockers:` line. A finding two fixes could not close is no longer a patch, and each further round costs more than the one before while reviewing less.

## 6. Report

One closing report:

- **The ready-to-open call**, in the three forms `/review-flow:branch-review` uses, with the number of blockers left.
- **The findings, all of them**, in the three lists below.
- **The gate** at the final head, with its numbers, and anything that did not run — including a review or re-check that ran in this session instead of a nested agent. Name every untracked file that tracked code depends on: the gate passed with it on disk, and the branch does not contain it.
- **`start_head` and the fix commits**, so the loop's work can be told apart from the branch's own.
- **The files the fix passes changed.** Any verification of the running application done before this run was done on code that has since changed.
- **Unsigned commits**, by short SHA, with the offer to re-sign them with `git rebase --exec 'git commit --amend --no-edit -S' <parent of the first>` — saying that this rewrites those commits. Re-sign only when the user says so.
- The handoff path, then a fence with the command the user may want next, offered only once a pull request exists for the branch:

  ```
  /review-flow:pr-review <N>
  ```

### The findings lists

The user has not seen the handoff and should not need it to follow the report. Take the material from the file's index, without reading the bodies:

```bash
grep -n '^### F\|^file:\|^severity:\|^scope:\|^issue:\|^consequence:\|^verdict:\|^recheck:\|^decision:' <handoff>
grep -noE '\b[A-Z][A-Z0-9]+-[0-9]+\b' <handoff>
```

The second command finds ticket keys, which sit in the fields the first one leaves out; its line numbers say which finding each belongs to. It also matches names that are not tickets, such as `UTF-8`. Read the line before calling a problem filed: it may name a ticket that is only related.

Three lists, each with its count in the heading, most severe first, one line per finding. A list with nothing in it says `None.`

- **Fixed** — number, what was wrong, the fixing commit's short SHA.
- **Still in the code, from this branch** — number, severity, what is wrong, `file:line`, and why it is still there. Blockers come first and are marked as such: still open after two passes, deferred with no answer from the user, or decided by the user and not applied. Then what the user accepted, with their call; what a fixer rejected, with its reasoning; what was deferred and does not block; and the follow-ups.
- **There before this branch** — number, severity, what is wrong, `file:line`, and the ticket where the record names one. Every finding is listed, never only counted. The deferred-work log's path goes under the list.

**Say what is wrong in plain words**: what a person using the software sees or loses, and when, in one sentence of about 25 words. No function names, no quoted `issue:` text, nothing that needs the handoff to be understood. For a test gap, say what could break unnoticed. A finding whose code is gone or whose `recheck:` says `fixed` is listed as fixed, whatever its `verdict:` line says.
