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
