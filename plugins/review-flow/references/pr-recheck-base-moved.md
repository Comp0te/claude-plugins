### A base that moved

- **The base's own advance is `git diff <old_mb>..<new_mb>`.** It is never this PR's work, never `scope: introduced`, never a fix the author made. Keep it as the control for every question below.
- **What the author did is `git range-diff <old_mb>..<old_head> <new_mb>..<new_head>`:**
  - every pair `=`, nothing added or dropped → **restack only**. No increment: skip section 4 and say so. Fix verification still runs, because the base may have closed findings.
  - a pair with an interdiff, or a `>` commit → **restack plus new work**. The increment is those interdiffs plus the full patches of the `>` commits, and nothing else.
  - a `<` commit with no partner → the author dropped work, or a reconstructed `old_mb` reached back into the base. A commit reachable from `new_mb` was the base's. Say which.
- **Name the parent**: `gh pr list --state open --head <base> --json number,title,headRefOid`. A hit means this PR is stacked on that one; report *"base `<base>` advanced `<old_mb>`..`<new_mb>`; it is the head of #<parent>, which moved."*
- **Give the `fix-verifier` the base's advance too**, verbatim: *changes appearing only in the base-advance diff were not made by this pull request's author; a finding closed by one of them is still closed — say so and say that the base did it, rather than attributing it to the push.*
- **A finding closed by the base is `fixed-upstream`**, not `fixed`: when the verifier returns `fixed`, look for the closing change in `git diff <old_mb>..<new_mb> -- <path>`. Same verdict mapping as `fixed`; name the pull request that closed it, and never credit the author.
- **A new finding whose cited lines lie in the base's advance and outside the author's interdiffs is `scope: pre-existing`**, whatever the reviewer wrote. It goes to the deferred log with the parent's number in its `evidence`.
- Anchors still come from `gh pr diff <N>`, which GitHub computes against the current base. The rebase may have marked published threads outdated; say so, and do not read *outdated* as *resolved*.
- **Stop when `old_mb` is reconstructed and the range-diff pairs nothing**: the author's work cannot be told from the base's.
