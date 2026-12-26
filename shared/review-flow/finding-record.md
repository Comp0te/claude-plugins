Emit each finding as a block of `key: value` lines, each key at the start of its line, in
this order and spelled exactly so — the review's handoff uses the same keys, so nothing
downstream renames them:

file: <path>:<line>[-<line>]
scope: introduced | pre-existing
issue: <what is wrong>
why: <the consequence — what breaks, for whom, under which condition>
fix: <the concrete change>
evidence: verified: <check you ran> | grounded: <paths you read> | proposed-probe: <file, lines, change, expected failure> | diff-only
