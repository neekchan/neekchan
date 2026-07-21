# adhd-github

An ADHD-friendly way to face GitHub: instead of a dashboard of everything, it turns my whole GitHub surface into **one calm list of the few things that actually need me** — each with a concrete first step and a rough time cost — then optionally drops me into a single focused task with the rest hidden.

It's the sibling of the `morning` skill: same "start oriented instead of overwhelmed" idea, pointed at GitHub.

## What it does

- **Triage** (default): sweeps PRs waiting on my review (including via my teams), my own open PRs, issues assigned to me, and threads that @-mention me. Sorts them by *who's blocked → what's almost done → quick wins → real work*, surfaces 3–5, and parks the rest with a count.
- **Focus**: pick one, hide everything else, optional check-ins — body-doubling for a single task.
- Every surfaced item carries a **first 5-minute step** (task initiation is the wall) and a **time estimate** (for matching task to energy). No scolding about stale items — shame freezes, it doesn't push.

## How it works

Pure read during triage — it calls the GitHub MCP tools (`search_pull_requests`, `search_issues`, `pull_request_read`) directly; no scripts, no `gh` CLI, no extra dependencies. The only writes happen inside Focus, on the one task, and only when I say to. Exact queries and enrichment recipes live in [`references/queries.md`](references/queries.md).

## Install

Skills live in `~/.claude/skills/`. To use this one live:

```bash
cp -r skills/adhd-github ~/.claude/skills/adhd-github
```

Then invoke it by name (`adhd-github`, "triage my github", "focus mode") or however the description triggers it. It needs the GitHub MCP server connected in the session.

## Files

- `SKILL.md` — the flow, prioritization, rendering, voice, and ground rules.
- `references/queries.md` — the exact GitHub search queries and the cheap enrichment recipes.
