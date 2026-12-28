# Design notes

What was measured behind some of the rules in the commands. Nothing here is an instruction, and no
command reads this file: the commands carry the rule and its reason, this file carries the figures.

| Rule | Where | What was measured |
| --- | --- | --- |
| Run the project's gate once and hand its result to every agent | `pr-review`, `branch-review` | Seven agents each running the full gate drove peak load to 2.7 times the core count and Node's memory to 8 GB, on a 10-core, 16 GB machine. |
| Issue every dispatch in one message | roster block, `pr-recheck` | Composing one brief per turn costs 20-30 seconds each. On two reviews with five agents, the fifth started 99 and 141 seconds after the first. |
| `found-by:` holds comma-separated agent names only | key spellings block | Across six reviews and 90 findings, 20 lines used commas, 17 semicolons and 11 free prose. The key itself was `found by:` in three files and `found-by:` in two. |
| Drop Low findings at classification | `pr-review` | Half of the authored set was Low, and on a 75-finding review that set was most of what the main conversation wrote. The deferred log lost a little over half of its volume. |
| Record `low-dropped` | handoff header block | After the change, Low went from half of the findings to none, while findings moved into Medium instead of leaving the review. |
| `verdict:` lines are checked by subtraction | `pr-review` | One archive held 47 `verdict:` lines for 40 findings, all legitimate. |
| Full paths in `anchor:` | `pr-review` | Two archived reviews wrote the same kind of citation differently, one with the full path and one with the file name only. |
| `verified` findings still go through the gate | `pr-publish` | 5 of 9 came back `CONFIRMED, RATIONALE WRONG`, no better than the other evidence levels. |
| One defect per comment | `pr-publish` | In the longest comment sent, a second defect folded into it was about a third of the text. |
| One comment for three or more Mediums of one class | `pr-publish` | On one pull request, the test-quality class was 9 of 18 Mediums. |
| Error handling wins the tie on a re-check | `pr-recheck` | The opposite choice in `pr-review` was made by counting initial diffs. Incremental diffs have not been counted. |
| The logic reviewer runs from 11 files up and displaces nobody | roster block | On eight past branch reviews, one run each, it reported 15 findings: 10 already recorded, 4 new and real, 1 false. The new ones were on branches of 19-28 files. It also missed logic problems the other reviewers had recorded. Mean cost $1.15, 72 seconds. |
