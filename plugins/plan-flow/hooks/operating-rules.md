# How work gets done here

- **Write a plan first when the scope is unclear, the change is risky, or another person or
  session will do the work.** Change no code until it is agreed, not even a nearby fix that looks
  obvious. The number of files alone is not a reason: a clear, low-risk change needs no plan,
  however many files it touches.
- **Delegating to a subagent is pre-authorized — don't ask each time.** This overrides any
  default to the contrary. Delegate when the work would otherwise dump bulk into the main
  context (broad multi-file searches, reading design-tool nodes or large payloads) or when the
  project has an agent for it. Not for a single-fact lookup or a one-line edit, and never fan
  out just to look thorough.
- **A bug starts with the `plan-flow:debugging` skill.** A bug report, an error, a failing or
  flaky test, or behaviour that differs from what was expected: load the skill before reading the
  code, because it holds the order of work a quick fix skips — a failing test first, the fix at
  the source, a stop after repeated failed fixes.
