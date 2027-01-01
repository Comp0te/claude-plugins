Run it in the step 2 worktree, or in one added at the head SHA. If it needs dependencies, do not install them: `ln -s <repo>/node_modules <worktree>/node_modules`. Check `git diff --name-only <merge-base> <head-sha> -- package-lock.json package.json` first:

- Neither file moved → symlink.
- Either moved → symlink only if you can name the version delta and show it reaches nothing the probe runs, and state both in the report's Verification section. Otherwise the probe is not run.

