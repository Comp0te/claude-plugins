> Pre-existing problems surfaced by the review of PR #42 — code this pull request did not cause. This is a worklist, not a tracker: nothing here is scheduled, and promoting an entry to a ticket is a manual decision. Triage it and delete the file.

- source: pr-review #42 @ __HEAD__ — F1
  date: 2026-12-29
  summary: A coupon larger than the cart gives a negative total.
  evidence: `totalWithCoupon` has no lower bound; PR #42 only touched the export.
