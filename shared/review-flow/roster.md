
**Size the roster to the diff, then trim by trigger.** The value of another reviewer is another lens on the same files, and it runs out fast on a small change — five agents on a three-file diff produce five readings of the same forty lines and a classification pass that costs more than the findings are worth.

- **≤10 changed files → 3 slots**, filled in this order: the test-coverage reviewer, the security-focused reviewer, and **the one remaining agent whose declared trigger this diff satisfies most strongly** — the error-handling reviewer when the diff touches try/catch, error callbacks, fallbacks or retries, the type reviewer when it reshapes types. Nothing beyond the three, **except the deletion check, which is a standing dispatch outside this cap** — see *Deletion check* below.
  **The third slot is a slot, not a fixed name.** Hardcoding the deletion check there would leave a small diff whose entire subject is error handling with no error-handling reviewer at all — and most diffs land in this bucket. Say in the report which matched agent you dropped.
  **The logic reviewer is not a candidate for this slot**; it runs from 11 changed files up.
  **Where the error-handling and type triggers are both satisfied, take the type reviewer** — run side by side on eight pull requests of 1-10 files, it alone found 28 confirmed problems against 6 for the error-handling reviewer. On larger diffs the two come out about even.

  **Two things this does not license.** The tiebreak settles *ties only*: on a diff whose subject is error handling the error-handling reviewer still wins the slot on the "most strongly satisfied" test above, which is decided first. And the evidence is narrow: one TypeScript SDK, one run per reviewer. The type reviewer also runs on a dearer model: about 3 times the price per run and 1.8 times per confirmed problem. Where the diff is large enough that both fit, take both rather than choosing.

  Keep recording `found-by:` on every review, so this can be re-decided on data rather than on memory.
- **11-30 files → up to 5.** The logic reviewer, where the session offers one and its trigger matches, takes a slot only if the other matched agents leave one free. It displaces none of them.
- **>30 files → the full matched set**, the logic reviewer included when its trigger matches.

Where more matched than the cap allows, drop by marginal yield and by how much of the trigger the diff actually satisfies: an agent whose subject appears in one file of thirty is a wasted dispatch, and you can tell which those are before sending them. **Say in the report which matched agents you dropped and why** — a silently trimmed roster reads as full coverage. The security-focused reviewer and the test-coverage reviewer are never the ones dropped.

**Issue every dispatch in one message.** Compose all the briefs, then send the agent calls together as parallel tool uses in a single turn — never one call per turn. A brief runs to six or eight thousand characters, so each turn spent emitting one delays the *next* agent, and the whole fan-out is waiting on the last one. Nothing is gained by staggering them: the agents share nothing, the roster is already decided, and this is the one place in the command where parallelism is free.
