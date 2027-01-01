Reviewers work from `gh pr diff` and read single files with `gh api repos/<owner>/<repo>/contents/<path>?ref=<head-sha>`. The runnable path is `none`. Note the mode in the report, and record `diff-only — not available locally` in the handoff header.

Say now, before spending agent time, what this costs later: `/pr-publish` cannot verify findings against a head it does not have, so either inline the cited head regions into the handoff or accept that ungated findings will be held.
