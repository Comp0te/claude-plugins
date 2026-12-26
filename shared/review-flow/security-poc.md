### Prove High and Critical security findings

**Which findings:** `scope: introduced`, rated High or Critical, whose consequence is on the
security surface, and whose `evidence` is not already `verified`. Everything else is skipped and
gets no `poc:` line.

For each one, serially, write one throwaway test or script that tries to cause the claimed
effect, then run only that:

1. **Put it in the session's scratch directory**, outside the repository, pointing the project's
   test runner at it. In a disposable worktree an untracked file is fine too. Never edit a
   tracked file, and delete what you created afterwards.
2. **Include a control:** a normal case whose result you already know. If the control fails, the
   test is broken and says nothing about the finding.
3. **Assert the effect the finding claims**, not merely that something threw.
4. **Stay local:** invented data and loopback only. No live services, real keys, installs, or
   deletion of anything the test did not create.

Allow two attempts at getting the setup to work, then stop. Record exactly one line:

- `poc: confirmed — <what happened>` — the control passed and the effect occurred. Also replace
  `evidence` with `verified: <command>; input <…>; expected <…>; observed <…>`, detailed enough
  to rebuild the test, because the file is gone after the run.
- `poc: not reproduced — <what stopped it>` — the control passed and the code blocked the attack.
  Leave `evidence` and severity alone. This is a strong objection for the second reader, not a
  refutation: the test may have missed the real path.
- `poc: not run — <reason>` — execution is off, no runnable checkout, needs a device or a live
  service, or the setup did not work.

**A PoC proves the mechanism and nothing more.** Whether real callers can reach it, and whether
the behaviour is intended, is still the second reader's question.
