**Build the thread map**, following `hasNextPage` to the end:

```bash
gh api graphql -f query='
query($owner:String!,$repo:String!,$pr:Int!,$cursor:String){
  repository(owner:$owner,name:$repo){
    pullRequest(number:$pr){
      reviewThreads(first:100, after:$cursor){
        pageInfo{ hasNextPage endCursor }
        nodes{ id isResolved isOutdated
          comments(first:100){ nodes{ databaseId author{login} createdAt } } } } } } }' \
  -F owner=<owner> -F repo=<repo> -F pr=<N>
```

A comment URL ends in `#discussion_r<databaseId>`, which locates its thread. A `reply` or `resolve` with no `threadId` is downgraded to `hold`; say so. An outdated thread is still a valid target.

In the preview, print two groups before the new comments: **Resolutions** (id, `threadId`, path and line of the original comment, its first line) and **Replies** (id, `threadId`, `databaseId`, full body). List every thread proposed for resolution that has a later comment from someone else, **with that comment's text**, and ask with the question tool whether to resolve it.

**Send resolutions first, then replies, then the review.** Skip a thread already resolved, and note it.

```bash
gh api graphql -f query='
mutation($threadId:ID!){ resolveReviewThread(input:{threadId:$threadId}){
  thread{ id isResolved } } }' -F threadId=<thread-id>

gh api repos/{owner}/{repo}/pulls/<N>/comments \
  -f body='<text>' -F in_reply_to=<comment-databaseId>
```

A review cannot carry replies: each is its own call. Record them as `verdict: resolved` with the thread id, or `verdict: replied` with the reply's URL. Neither adds a `published-log` entry.
