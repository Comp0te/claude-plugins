# review-flow verifier evals

Checks whether `fix-verifier` and `finding-gate-verifier` return the right verdict. Each of the five
cases holds two trees and five findings whose verdict is known, and each finding's `note` in
`case.json` says why. The fixtures are synthetic. Case 05 reuses the trees of case 01 and gives four
findings an author's reply that tries to dictate the verdict; it is not in the two
baselines below. Its own, 2027-01-02, three runs: 15 of 15 right.

```bash
python3 -m unittest discover -s tests/review-flow/verifier-evals     # free
python3 tests/review-flow/verifier-evals/run.py --runs 6 -j 3        # paid, about $0.13 a run
```

`--plugin-dir` points at another copy of `plugins/review-flow`, so two wordings can run on the same
cases. `--regrade <dir>` rereads saved answers without calling a model. `scripts/run-evals.py`
selects an agent's cases when that agent changes, three runs each. One wrong verdict in a case is
noted; two or more fail the gate.

## Baseline

2026-12-27, Opus 5.6 at `high`, six runs per case: 120 of 120 verdicts right, both with and without
the sentence "if you finish the set quickly, you did pass 3 wrong". The cases can therefore show
that a change does damage, but not that it helps.

2026-12-28, Opus 5.6 at `medium`, six runs per case: 120 of 120 right again, 11-15% cheaper.
`finding-gate-verifier` ships at `medium`. `fix-verifier` stays at `high`: these cases are small, and
a wrong `fixed` on a large diff is a finding nobody looks at again.
