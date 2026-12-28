---
description: Execute an approved implementation plan, then review the branch, fix what the review finds and re-check the fixes, and only then verify the running application. Chains /execute-plan into review-flow's /review-and-fix.
argument-hint: <path-to-plan.md> [base-branch] [--auto]
---

Run the plan named in `$ARGUMENTS` to its end, then put the branch through review and fixes, in that order. This command adds no rules of its own to either half: each runs exactly as it does when started by hand. `--auto` among the arguments makes this a run nobody is watching: see *With `--auto`* below, before section 1.

## With `--auto`: settle first, then run without asking

`--auto` is for a run nobody is watching. It does not let this command decide anything about the plan. It checks that nothing is left to decide, and refuses to start otherwise — while the user is still there to see it.

**Check all of this first, and start only if every line holds:**

- a plan path was given, and it exists;
- every row of the plan's Decision points is marked `DECIDED`;
- the branch is settled: the current branch is not the repository's default branch, or the plan carries an approval line saying where to commit;
- every paid run the plan's Ask First lists has an approval line in the plan;
- `git status --porcelain --untracked-files=no` prints nothing.

**If any fails, list each one with what would settle it, and stop.** Dispatch nothing, and accept nothing on the user's behalf. Open decisions, the branch and paid runs can be settled by one run of this command without `--auto`, which asks them in a single message and writes the answers into the plan; say so where any of them is on the list. A missing plan path or pending changes are the user's to fix before starting again.

**Once started, nothing waits:**

- Everything `/plan-flow:execute-plan` stops for still stops the run: a contract the code cannot satisfy, a task that still fails after its re-dispatches, an Ask First condition reached, a push, a dependency, a disagreement between the plan's ticks and its commits. Here a stop is not a question — end the run and write the report.
- `/review-flow:review-and-fix` is run with `--auto`, and takes its recommended decisions under its own rules.
- A defect found in section 3 is fixed and re-checked as that section says; nothing there asks.

**The closing report is also written to disk**, at `.claude/plan-runs/<the plan file's name>` — for a plan that is a folder holding `plan.md`, `<the folder's name>.md`. Before writing, confirm git ignores the directory: if `git check-ignore -q .claude/plan-runs/` fails, append `.claude/plan-runs/` to `.git/info/exclude` — never to a tracked `.gitignore`. Its first line says whether the run finished or where it stopped. It names the review loop's own report file instead of repeating it: the decisions taken for the user are listed there.

## 1. Execute the plan

Run `/plan-flow:execute-plan <path>` — through your skill tool, or, where you have none, by reading `${CLAUDE_PLUGIN_ROOT}/commands/execute-plan.md` and following it with the path as its argument. Everything it says holds here, every stop included.

**Go on only when it finished:** every task committed, the full gate green, and the plan archived or its reason for staying put reported. A run that halted, a gate that failed or a task left undone ends this command there. A half-executed plan is not reviewed.

**Hold verification in the running application until section 3.** Where the project verifies a change by driving the app, that step comes after the fixes, once, on the code that will ship. Run before the review, it would have to be repeated after every fix pass.

## 2. Review and fix

Check whether `/review-flow:review-and-fix` is among the commands this session offers.

- **It is not** → say that the plan was executed and that the branch was not reviewed because `review-flow` is not installed, then go on to section 3. Do not review the branch yourself in its place: the session that just supervised the implementation reads the code for agreement with what it already believes.
- **It is** → run it, passing the base branch when one was given. It finds the plan as the requirement on its own, in the archive. Where it refuses to start because moving the plan to the archive left a tracked change pending, report that as the reason. Do not commit the plan to get past it. When it refuses to start or stops before its own end, skip section 3 and report the application as not verified: the code is not final yet.

## 3. Verify the running application

When the plan's tasks or the fix commits changed anything with an observable surface, and the project provides a way to drive the running application, verify there now — once, at the final head. Otherwise say that it was skipped, and why.

A defect found here is fixed the way any bug is, with a failing test first, and committed. Then, where this session offers it, run `/review-flow:branch-recheck`, which reviews that fix alone. Never start a second full review for it.

## 4. Report

One closing report, in this order, without repeating what either half already printed, the findings lists excepted: what the plan run produced — tasks, commits, where the plan now lives; the review's ready-to-open call and its findings lists — fixed, still in the code from this branch, there before this branch — in full, as `/review-flow:review-and-fix` defines them, brought up to date with anything fixed or decided since; the verification result with its evidence, or why it was skipped; and anything that stopped early.

This is the message the user reads, and the review's own report may be hours above it. So a finding's number never stands without a few words on what the finding is, here or in any question that follows.
