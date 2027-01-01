For each, serially, write one throwaway test or script that tries to cause the claimed effect, and run only that:

1. Put it in the session's scratch directory, outside the repository. Never edit a tracked file. Delete it afterwards.
2. Include a control: a normal case whose result you already know. `confirmed` and `not reproduced` both need a passing control; a failed control or setup is `not run`.
3. Assert the effect the finding claims, not merely that something threw.
4. Use invented data and loopback only. No live services, real keys or installs, and delete nothing the test did not create.

Allow two attempts at the setup, then stop. A dirty tree does not prevent this; say in the report that the PoC ran on one. Record exactly one line:

- `poc: confirmed — <what happened>`, and replace `evidence` with `verified: <command>; input <…>; expected <…>; observed <…>`, detailed enough to rebuild the test. It proves the mechanism only: whether real callers reach it stays open.
- `poc: not reproduced — <what stopped it>`. Leave `evidence` and severity alone; the test may have missed the real path.
- `poc: not run — <reason>`.
