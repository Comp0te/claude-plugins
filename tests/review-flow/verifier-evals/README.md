# review-flow verifier evals

Checks whether `fix-verifier` and `finding-gate-verifier` return the right verdict. Each of the four
cases holds two trees and five findings whose verdict is known, and each finding's `note` in
`case.json` says why. The fixtures are synthetic.

```bash
python3 -m unittest discover -s tests/review-flow/verifier-evals     # free
python3 tests/review-flow/verifier-evals/run.py --runs 6 -j 3        # paid, about $0.13 a run
```

`--plugin-dir` points at another copy of `plugins/review-flow`, so two wordings can run on the same
cases. `--regrade <dir>` rereads saved answers without calling a model. The release gate does not
select these cases: run them by hand when either agent changes.

## Baseline

2026-12-27, Opus 5.6 at `high`, six runs per case: 120 of 120 verdicts right, both with and without
the sentence "if you finish the set quickly, you did pass 3 wrong". The cases can therefore show
that a change does damage, but not that it helps.
