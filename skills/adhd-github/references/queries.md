# GitHub query cookbook

The exact calls behind the Gather and Prioritize steps. All searches are **global** — omit `owner`/`repo` so they sweep every repo I can see. `@me` resolves to the authenticated user, so these need no login substitution.

Tools used (GitHub MCP): `mcp__github__get_me`, `mcp__github__search_pull_requests`, `mcp__github__search_issues`, `mcp__github__pull_request_read`. Pass `sort: "updated"`, `order: "desc"`, and `perPage: 10` unless noted. Set `minimal_output: true` where the tool supports it — the list only needs title, number, repo, url, state, updated time, and comment count at this stage.

## 1. Gather — the five searches

Run these once each. They overlap slightly by design (a PR can be both mine and mentioning me); dedupe by URL after.

| # | What it catches | Tool | `query` |
|---|-----------------|------|---------|
| 1 | PRs waiting on my review, **including via a team I'm on** | `search_pull_requests` | `is:open is:pr user-review-requested:@me archived:false` |
| 2 | My own open PRs (mine to finish or merge) | `search_pull_requests` | `is:open is:pr author:@me archived:false` |
| 3 | PRs assigned to me but not authored by me | `search_pull_requests` | `is:open is:pr assignee:@me -author:@me archived:false` |
| 4 | Issues assigned to me | `search_issues` | `is:open is:issue assignee:@me archived:false` |
| 5 | Open threads (issue or PR) that @-mention me | `search_issues` | `is:open mentions:@me archived:false` |

Notes:
- `user-review-requested:@me` (query 1) is the inclusive form — it returns PRs that request me **directly or through a team**. Plain `review-requested:@me` misses team requests, so don't use it here.
- Query 5 uses `search_issues` deliberately: GitHub's issue search covers both issues and PRs, so a mention on either surfaces. Keep `is:pr`/`is:issue` **out** of query 5 so both types come back.
- If a search returns an auth or scope error, note it once and continue with the others — a partial sweep still beats nothing. Don't retry in a loop.

## 2. Rank on cheap signal first

Before spending any enrichment call, rank the deduped candidates on what the search already returned:

- **Someone waiting** — query 1 and 3 hits (a review is requested of me) and query 5 hits where the last comment isn't mine → lean toward *Blocking*.
- **Mine and moving** — query 2 hits, most-recently-updated first → candidates for *Almost done* / *Real work*.
- **Freshness** — recent `updated_at` up top; but a very stale item that blocks a person still outranks a fresh one that blocks no one.
- **Already handled** — if the snippet suggests I'm the last actor (last commenter, already approved), push it down or drop it.

Keep only the ~6–8 that could plausibly make the final 3–5. Enrich just those.

## 3. Enrich the shortlist (one call each, PRs only)

For each shortlisted **PR**, one `mcp__github__pull_request_read` call decides its bucket. Prefer `method: "get"` first — it usually carries most of what's needed in a single response:

- `method: "get"` → state, `draft`, `mergeable` / mergeable state, review decision (approved / changes requested / review required), and size (`additions`, `deletions`, `changed_files`). Size drives the time estimate; review decision + mergeable drives *Almost done* vs *Real work*.
- Only if `get` doesn't settle CI, add one `method: "get_status"` (or `get_check_runs`) → combined red/green for the head commit.

Bucket logic from the enriched fields:

- approved **and** green **and** `mergeable` **and** authored by me → **Almost done**, first step = "merge it".
- review requested of me, not draft → **Blocking a person**; time estimate from `changed_files` / total lines (≤~30 lines → "~10 min", a few hundred → "a real sit-down").
- mine, CI red or review requested-changes → **Real work**, first step = the specific failing thing if the status names it, else "open the checks tab".
- draft (anyone's) → park unless I explicitly want drafts.

For **issues**, no second call — use `updated_at`, `comments`, `labels`, and assignee from the search result. First step comes from the latest visible comment/question in the snippet ("reply to Priya's question about the config flag").

## 4. Budget

Whole triage should be ~5 searches + ~6–8 single enrichment calls — a dozen-ish calls, a few seconds. If the shortlist is bigger, enrich only enough to fill the 3–5 surfaced slots plus a small margin; the parked count doesn't need enrichment, just a number. Don't paginate past the first page of any search during triage — the freshest page is what matters.
