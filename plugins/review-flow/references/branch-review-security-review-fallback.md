The built-in `security-review` skill is then the security coverage. It takes no scope: its diff is always `git diff origin/HEAD...` in the session's working directory, so check the base first.

- **`git symbolic-ref refs/remotes/origin/HEAD` names the base from step 1** → invoke it.
- **It is not set** → skip the skill and say so.
- **It names another branch** → you may retarget it. `origin/HEAD` is shared by every session in this clone, so first run `git worktree list`; if it shows any worktree besides the main checkout, skip the skill and name what you found.

  ```bash
  OLD=$(git symbolic-ref refs/remotes/origin/HEAD)
  git remote set-head origin <base>
  #  → invoke security-review here
  git symbolic-ref refs/remotes/origin/HEAD "$OLD"
  ```

  Restore with `symbolic-ref`, never `git remote set-head origin -a`, which needs the network.
- **You did not retarget it** → skip it and report: *"built-in security-review skipped — its diff is hardcoded to `origin/HEAD...`, which points at `<other-branch>` rather than this review's base `<base>`."*

If the skill does not exist in this session, say that instead. Never present a run against another base as this branch's security review.
