**The environment ladder.** The extracted trees cannot run anything. In this order:

1. `HEAD` already equals `new_head` and the tree is clean → run in place.
2. `git worktree add <scratch>/pr-<N>-probe <new_head>`, then `ln -s <repo>/node_modules <scratch>/pr-<N>-probe/node_modules`. Remove the worktree at the end, even if a probe failed.
3. Neither → the probe or the gate is not run, and the report says so.

The symlink needs matching dependencies: `git diff --name-only <old_head> <new_head> -- package-lock.json package.json`, two-dot form even when the base moved. If either file moved, the symlink stands only when **both** hold: every changed package is absent from `npm ls --omit=dev`, and no command the gate or probe runs loads it. Then state the deviation and the exact version delta in the report's Verification section. Otherwise the probe is unrunnable.
