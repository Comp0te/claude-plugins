The built-in `security-review` skill is then the security coverage. It takes no scope: its diff is always `git diff origin/HEAD...` in the session's working directory. So it reviews this PR only when `git symbolic-ref refs/remotes/origin/HEAD` names the PR's base **and** the session's `HEAD` is the PR's head.

- **Both hold** → invoke it.
- **Only the `origin/HEAD` check fails** → you may retarget it. `origin/HEAD` is shared by every session in this clone, so first run `git worktree list`; if it shows any worktree besides the main checkout, skip the skill and name what you found.

  ```bash
  OLD=$(git symbolic-ref refs/remotes/origin/HEAD)
  git remote set-head origin <pr-base>
  #  → invoke security-review here
  git symbolic-ref refs/remotes/origin/HEAD "$OLD"
  ```

  Restore with `symbolic-ref`, never `git remote set-head origin -a`, which needs the network.
- **Otherwise, worktree mode included** → skip it and report: *"built-in security-review skipped — it cannot be scoped to this PR (its diff is hardcoded to `origin/HEAD...` against the session's checkout)."*

If the skill does not exist in this session, say that instead.
