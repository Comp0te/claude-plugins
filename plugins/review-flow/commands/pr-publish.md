---
description: Publish selected findings from a /pr-review handoff file as comments on a GitHub PR. Every finding is re-verified against the PR's own source first, unless an earlier gate already confirmed it or its claim is exactly what a check printed, and nothing is posted without explicit approval of the exact payload.
argument-hint: <pr-number>
---

Publish findings from an existing `/pr-review` handoff file to the pull request `$ARGUMENTS`. Bind the PR number once as `<N>` and use only `<N>` below; never re-expand the raw argument text.

This is the only command in the review flow that writes to GitHub, and the pull request belongs to someone else. **Nothing reaches the PR until the user has seen the exact payload and approved it in this session.** Comment only: never approve, request changes or push.

Three rules hold throughout:

- **Dispatching the agents this flow names is part of running it.** Do not ask before each one, and do not do their work inline instead.
- **A check that was not run is reported as not run.** Never write "verified", "passing" or "confirmed" for something you did not execute and cannot quote. Say what was skipped and why.
- **A report marked partial is not a finished check.** Send that agent one `SendMessage` to continue. If it stops again or cannot be continued, keep what it reported and name the check as not finished: never as clean, never as a verdict on what it did not reach.

## 1. Load and check freshness

- `$ARGUMENTS` empty: ask for a PR number and stop.
- Read `.claude/reviews/pr-<N>-findings.md` from the repository root. Missing: stop and tell the user to run `/review-flow:pr-review <N>` first, number substituted. Never reconstruct findings here.
- Compare the recorded `head SHA` with `gh pr view <N> --json headRefOid -q .headRefOid`. **If they differ, stop**, report both SHAs and offer `/review-flow:pr-recheck <N>`. One exception: the last line of the `rounds:` list carries **both** the token `rechecked` (or `re-checked`, in older files) **and** the PR's current head SHA. Nothing looser lifts the gate, and a file with no `rounds:` block was never re-checked. Under the exception, "the head SHA" below means the PR's current head, and the header's note on where the code can be read is stale.

### Locate the PR head

The verification gate reads source, and this checkout is often not the PR head. Take the first route that works, and name it with the payload:

1. `git rev-parse HEAD` equals the head SHA → read the checkout.
2. A `/pr-review` worktree still at the head SHA → read from it.
3. The commit is in the object database (`git cat-file -e <head-sha>^{commit}`; normally true, because `/pr-review` keeps `refs/pr/<N>`) → extract it:

   ```bash
   mkdir -p <scratchpad>/pr-<N>-head <scratchpad>/pr-<N>-base
   git archive <head-sha> | tar -x -C <scratchpad>/pr-<N>-head
   git archive <merge-base> | tar -x -C <scratchpad>/pr-<N>-base
   ```

   Extract the whole tree unless it runs past a few thousand files. If you narrow it by pathspec, tell the gate what you left out and give it `git diff --name-only <merge-base> <head-sha>`: a negative claim checked in a narrowed tree is `inconclusive: unreadable`.
4. Not local, fetching allowed → `git fetch --force origin pull/<N>/head:refs/pr/<N>`, then route 3 with the head SHA. Never name `FETCH_HEAD`: every session in the clone shares it.

**On every route, extract the merge base too**, as in route 3. `<merge-base>` is the `mb` on the last `rounds:` line; the header's own field may be older.

**When none of the four works, first read `${CLAUDE_PLUGIN_ROOT}/references/pr-publish-weaker-head-routes.md` and follow it.**

**Never verify against a tree you have not confirmed is at the head SHA.** Delete `refs/pr/<N>` (`git update-ref -d refs/pr/<N>`) only once this run has published.

## 2. Resolve verdicts

- **Exclude everything already sent** (`posted`, `replied`, `resolved`) before anything else. Three verdicts mean "send": `post`, `reply`, `resolve`.
- **Check every `post` against `published-log`.** A match on the id, or on `file:line` plus the comment's first line, is enough; it is shown in the preview and not sent without an explicit decision. No block, or `(none)`, means nothing was sent. For `reply` and `resolve` a match is expected: it is how they find their thread.
- `reply` and `resolve` skip the verification gate, because a `fix-verifier` already judged them. Nothing else from a re-check does.
- **Propose a complete disposition in one table**: every `pending` finding with a verdict, grouped by the reason, starting from the handoff's `suggested:` value. The user edits it as a delta; never walk the set one finding at a time.
- **These default to `hold`**, and reach the author only on the user's explicit request:
  - a finding rated Low (if the user wants it, mark it as a Low);
  - `scope: pre-existing`, **even with `suggested: post`** — downgrade it and say so; one the PR made materially worse is `introduced` instead, so correct the scope. If one is sent, the comment must say it predates the PR;
  - a Medium with `consequence: internal`. A Medium with **no** `consequence:` is not a pass: read it, classify it yourself in the table and say you did.
- **Print the table before anchoring, in its own message, on every run**, a non-interactive one included.
- **Warn about volume in the same message as the table**: past about 10 new comments (three or more Mediums of one defect shape count as one), or past 5 replies, offer a trimmed set beside the full one. Say the count is a ceiling: "up to N, and anchoring will cut some".

### Resolve anchors first

**Anchor before gating**, since a finding that cannot be anchored cannot be posted. Start on the suggested `post` set as soon as the table is printed, without waiting for the user's reply. Nothing is sent before the user resolves the verdicts, and held findings are never gated.

**Use the hunk map** at `.claude/reviews/pr-<N>-hunks-<full-40-char-head-sha>.txt`, there and nowhere else. The SHA in the name must equal the head you publish against. On a mismatch, or with no file, rebuild it at that path:

```bash
gh pr diff <N> | awk -f "${CLAUDE_PLUGIN_ROOT}/scripts/hunk-map.awk" > .claude/reviews/pr-<N>-hunks-<full-40-char-head-sha>.txt
```

Never `--patch`. In the map, `A:` lists added lines and `H:` lists hunk ranges: a cited line is `added`, `context` (in a hunk, not added) or `outside-hunk`. Only when the map cannot be built, dispatch one `anchor-resolver` with the PR number, an inline `id → file:line` list of the `post` set and the script's absolute path; never give it the findings file.

**Recompute every anchor**; the recorded `anchor:` is only a starting point, and a difference is named in the preview. The cited lines are every `path:line` in `file`, `issue`, `why`, `fix`, `found-by`, `contested` or `evidence`. Prefer the `file:` range, then the others in order. For a comment anchored to a secondary citation, say so in the preview, open it with the line it landed on, and name the primary location.

- One inline comment per finding, on its first cited line inside a hunk.
- **No cited line inside a hunk: the finding cannot be anchored.** Exactly one such finding folds into the summary body. **More than one: stop and ask, with the question tool, naming each one's severity.** If you cannot ask, every one of them goes to `hold`, you pick none for the summary, and you say so at the first mention of them.
- **Two findings on one anchor: neither merge nor stack.** Move the second to another cited location only if that is as good a home for its point; otherwise use an adjacent line in the same hunk and open by telling it apart from its neighbour. Avoid an anchor on a comment line, or on a line another comment already quotes.
- **An `introduced` finding on a line the PR did not add** must say in the comment that the code is unchanged and why the change makes it wrong now.

### Verification gate

**Every anchored `post` finding whose evidence is not `gated` goes through the gate**, whatever its severity. `verified` is not an exemption: a probe proves a mechanism, and the rationale generalises from it. One narrow carve-out: the probe's own output *is* the claim (a compiler error, a failing assertion, a mutation that flipped a named test). Record `gate skipped: probe output is the claim` and name the output. It never applies to a High or Critical security finding. **A finding with `contested:` is always gated**, `verified` or `gated` included.

Dispatch one `finding-gate-verifier` over the whole set. Use no other agent, since this one cannot write, and do not name a skill or a method. Tell it: the PR head is at `<head path>`, the merge base at `<base path>`; read only those two; return **inconclusive** rather than going further. For a non-security finding the question is only whether the claim holds in the code at the head, not whether it is exploitable. Pass a `poc:` line as an observed result, not a verdict. Do not settle findings by reading source yourself; a finding the gate did not reach is `hold`.

Snapshot `git status --porcelain` in the repository and every worktree before the gate and compare after: nothing may have changed. If the agent's summary counts disagree with its per-finding bodies, the bodies win; say so.

- **TRUE POSITIVE** → keep `post`, **replace** `evidence` with `gated: <file and lines>`, put the reasoning in `gate:`. A `verified` finding keeps its `verified` line and only gains `gate:`. One `evidence:` line per finding, always.
- **CONFIRMED, RATIONALE WRONG** → keep `post`, **compose the comment from the corrected basis**, and record what was corrected.
- **FALSE POSITIVE** → `dropped — <the failing gate and its reasoning>`.
- **INCONCLUSIVE** → `hold`, recorded as `inconclusive: reasoning` (the claim did not settle) or `inconclusive: unreadable` (the source could not be reached; list it in the preview as worth re-running). If the user keeps it at `post`, it goes out as a question.

Write the verdicts, evidence and gate reasoning back to the findings file before composing anything.

## 3. Compose the comment set

Only findings still at `post`; nothing else is mentioned or counted.

- **Match the wording to the evidence.** `verified` and `gated` are stated as fact with their basis in the code: file and lines, or steps the author can run. `grounded` names its basis. `diff-only` and `unstated` go out as questions.
- **Never mention the review tooling**: no agent or skill names, no "automated review", no "our verification", no `.claude/` paths. Name what the author can run, never what you ran it with.
- One point per comment: never two threads on one defect, never two defects in one thread. No severity labels, no restating the diff.

**Lead and fold.** Every comment has this shape:

```markdown
<lead — the defect at this line, what it costs, and any clause that narrows the claim>

<the ask — one sentence: a concrete change, or a question where the evidence is weaker>

<details><summary>Basis</summary>

<citations, a reproduction the author can run, reach limits, what was checked and found not to apply>

</details>
```

**Anything that narrows the accusation stays in the lead** ("not reachable from a web page", "pre-existing at the base"); the fold holds only support for it. If a lead needs more than this, say so in the preview with the reason.

**When three or more Mediums in the `post` set share one defect shape, first read `${CLAUDE_PLUGIN_ROOT}/references/pr-publish-grouping.md` and follow it.**

Summary body: one short paragraph on what was reviewed and the through-line. No counts, nothing about held or dropped findings, no merge verdict.

## 4. Show the exact payload and stop

**When any finding carries `reply` or `resolve`, first read `${CLAUDE_PLUGIN_ROOT}/references/pr-publish-threads.md` and follow it.**

Print, verbatim, what will be sent: the summary body, and per new comment its `path`, `line` and full body. Beside each:

- its anchor status — `added` or `context`, and how much of the cited range the diff covers — calling out every `introduced` finding on unchanged code and every secondary citation;
- which ids a group covers, and why a lead runs long.

Then, or an explicit "empty" for each: findings held against a `suggested: post`, and Mediums whose missing `consequence:` you filled in yourself; matches against `published-log` (`post` only); which head route step 1 took; findings held as `inconclusive: unreadable`.

**Ask for approval with the question tool, not in a closing paragraph.** Silence, a question or a partial objection is not approval: post nothing and change nothing. A finding added to the set at any point is anchored and gated before it enters the payload. If the user amends wording, print the amended payload and ask again. If you cannot ask, stop here with nothing sent.

## 5. Post

**Check freshness again** immediately before sending. If the head differs from step 1's, post nothing, report both SHAs and offer a fresh `/review-flow:pr-review <N>`.

Send **one** review carrying all new comments, as JSON on stdin:

```bash
gh api repos/{owner}/{repo}/pulls/<N>/reviews --input - <<'JSON'
{
  "commit_id": "<the SHA just re-checked>",
  "event": "COMMENT",
  "body": "<summary>",
  "comments": [
    { "path": "src/…", "line": 92, "side": "RIGHT", "body": "…" }
  ]
}
JSON
```

`event` is always `COMMENT`. `start_line` with `start_side` is allowed only for a range wholly inside one hunk.

**When a send fails, first read `${CLAUDE_PLUGIN_ROOT}/references/pr-publish-post-errors.md` and follow it.**

## 6. Record what was posted

Per finding sent, in the findings file: `verdict: posted` with the comment's URL; the review URL at the top; and an entry in the header's `published-log`:

```
published-log:
  - F<n> @ <file>:<line> — <comment-url> — "<first line of the comment body>"
```

**Only after the API returned that comment's URL.** With no URL, mark nothing and report the error.

On the current round's `rounds:` line, append `, published <date>` after its date, and close the line with `— gate <N>m over <K> findings, <C> rationale-wrong`: minutes by the clock, findings that entered the gate, and how many came back `CONFIRMED, RATIONALE WRONG`. If nothing needed gating, `gate 0m over 0 findings`; if it could not run, `— gate skipped: <why>`. If the header has no `rounds:` or `published-log` block, create both, for this round and this run's sends only. A round line is `  - round <k> @ <head-sha> — reviewed YYYY-MM-DD, published YYYY-MM-DD — dispatch→agents —, agents→anchors —, anchors→report — — low-dropped — — mb <merge-base-sha> — gate …`.

## 7. Point at what is left

One line: the count of `hold` findings with `scope: pre-existing`, the path of `.claude/reviews/pr-<N>-deferred.md` if it exists, and `/pr-tickets:jira <N>`, number substituted. Do not triage them or create a ticket.

## 8. Close with the approval call

The report ends with an **Approval** section on every run that reached step 4, a run that stopped at the payload included.

**Blockers, named one by one**: id, `file:line`, the consequence in a clause, the state (`posted`, `not-fixed`, `partial`, `contested`). Past about six, give the count and list only the Critical and High ones. What blocks:

- any `introduced` Critical or High that reached the PR, or is about to, and is not `fixed`, unless the user accepted the author's argument;
- any `introduced` Medium with a user-visible, security or safety-net `consequence:`;
- anything the security review confirmed on keys, permissions or a message boundary, at any severity;
- a finding published under a claim the gate did not settle, or a High dropped for want of an anchor.

`hold` findings scoped `pre-existing`, `dropped` ones, `internal` Mediums, and missing tests whose untested path is not itself a blocker do not block. When nothing blocks, write `No blockers.` on its own line.

**Then one line, exactly one of:**

- **Approve** — nothing blocks; name posted comments as the author's discretion.
- **Approve once the open comments are answered** — nothing blocks on its own, but comments are open; say how many.
- **Do not approve yet** — at least one blocker.

Say it plainly even when it is unwelcome. It is a recommendation: never run `gh pr review --approve`, `--request-changes` or any other state-changing call.
