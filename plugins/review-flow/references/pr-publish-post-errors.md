**Read the error first; never retry blind.**

- **A rejection** (an HTTP status and a message): for an unanchorable line, move that one comment into the summary body and send once more. For anything else, report the exact error and post nothing further.
- **A transport failure** (TLS, proxy reset, DNS, timeout, no HTTP status): the request may have landed. Look first: `gh api repos/{owner}/{repo}/pulls/<N>/reviews --jq '.[] | {id, submitted_at, user: .user.login}'`. If it landed, go to step 6. If not, send the identical payload once more, then look again.

Record what already succeeded before you stop.
