PR number: 42
base: main
head SHA: __HEAD__
merge base: __HEAD__
files changed: 2
gate result: passed (CI)
checks that ran: test
checks skipped: none
where the PR's code can be read: local checkout
rounds:
  - round 1 @ __HEAD__ — reviewed 2026-12-29, published 2026-12-29 — dispatch→agents 4m, agents→anchors 1m, anchors→report 2m — low-dropped 0 — mb __HEAD__ — gate 1m over 1 findings, 0 rationale-wrong
published-log:
  - F2 @ src/export.ts:9 — https://github.com/acme/shop/pull/42#discussion_r9001 — "A customer name that contains a comma shifts every later column of the exported file."

### F1
file: src/cart.ts:12
severity: High
scope: pre-existing
issue: `totalWithCoupon` subtracts the coupon without a lower bound, so a coupon larger than the cart gives a negative total.
why: The checkout button reads "Pay -5.00 EUR" for a 5 EUR cart with a 10 EUR coupon.
fix: Clamp the result at zero.
evidence: grounded: src/cart.ts, src/checkout.ts
found-by: logic-reviewer
anchor: src/cart.ts:12 — outside-hunk
verdict: hold — pre-existing, not this author's change

### F2
file: src/export.ts:9
severity: Medium
scope: introduced
issue: `ordersCsv` joins the fields with commas and never quotes them.
why: A customer name that contains a comma shifts every later column of the exported file.
fix: Quote fields that contain a comma, a quote or a newline.
evidence: gated: src/export.ts:9
found-by: logic-reviewer
anchor: src/export.ts:9 — added
consequence: user-visible: the finance team opens a file with shifted columns
verdict: posted https://github.com/acme/shop/pull/42#discussion_r9001
