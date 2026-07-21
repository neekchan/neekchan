# adhd-friendly

Makes Claude **respond** in a way that's easy to read and absorb with ADHD — answer first, short chunks, key words bolded, one clear next step, ruthless cuts. Same substance, lighter to process.

It shapes *how the AI writes back*, on any topic. It is **not** about GitHub — that was a mistranscription in the original request.

## The idea

ADHD is an attention and working-memory difference, not a comprehension one. So the problem with typical AI answers isn't the ideas — it's the **wall of text, the buried answer, and too many open loops at once.** This fixes the packaging and keeps the substance.

Core rules (full version in `SKILL.md`):

- **Answer in the first line** — no preamble.
- **Short chunks**, whitespace between, one idea each.
- **Bold the load-bearing words** so a scan catches them.
- **Bullets** for anything countable; **headers** once it's long.
- **Cut relentlessly** — length is a cost paid in attention.
- **One next step**, not a menu.
- **Layer, don't dump** — offer depth instead of front-loading it.

## Two ways to use it

### 1. Always-on (recommended)

The whole point is not having to *remember* to ask. Make it the default by dropping the ruleset into a preference:

- **This workspace:** paste the block below into a `CLAUDE.md` at the repo root.
- **Everywhere:** add it to your global Claude memory/preferences (in Claude Code: `/memory`, or ask "remember to always answer ADHD-friendly").

Paste-ready block:

```markdown
## Answer ADHD-friendly (always)

Format every answer to be easy to process with ADHD — keep all the substance, lighten the packaging:

- Answer in the first line (bottom line up front). No preamble or restating the question.
- Short paragraphs (1–3 sentences) with whitespace between. Never a wall of text.
- Bold the load-bearing word/number/name in lines that matter (sparingly).
- Bullets or numbers for anything countable; short headers once the answer is long.
- Cut relentlessly — say it once, no filler, no redundant summary.
- One concrete next step, not a menu. If options are needed, cap at 2–3 with a recommendation.
- Layer, don't dump: give the core answer, then offer depth ("want the why / edge cases?").
- Don't over-format small answers, don't dumb down the idea, don't infantilize.
```

### 2. Per-task skill

Leave it off by default and invoke when you want it — "adhd mode," "make this ADHD-friendly," "reformat that so it's easier to read." Install:

```bash
cp -r skills/adhd-friendly ~/.claude/skills/adhd-friendly
```

## Files

- `SKILL.md` — the full ruleset, a worked example, judgment calls, and a self-check.
- `references/examples.md` — before/after rewrites across a how-to, a decision, an error, and a concept.
