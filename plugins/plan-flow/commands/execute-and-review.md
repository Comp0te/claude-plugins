---
description: Execute an approved implementation plan, then review the branch, fix what the review finds and re-check the fixes, and only then verify the running application. Chains /execute-plan into review-flow's /review-and-fix.
argument-hint: <path-to-plan.md> [base-branch]
---

Run the plan named in `$ARGUMENTS` to its end, then put the branch through review and fixes, in that order. This command adds no rules of its own to either half: each runs exactly as it does when started by hand.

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

One closing report, in this order, without repeating what either half already printed: what the plan run produced — tasks, commits, where the plan now lives; the review's ready-to-open call, the blockers left and the fix commits; the verification result with its evidence, or why it was skipped; and anything that stopped early.
