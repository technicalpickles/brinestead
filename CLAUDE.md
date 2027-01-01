# brinestead

Start with [README.md](README.md) for what this is and the guardrails, and [docs/vision.md](docs/vision.md) for why.

Before you call a change done, use the `verify` skill (`.claude/skills/verify/SKILL.md`). It has the safe way to check each kind of change, and the scripts that start real runs.

## My approval on GitHub is my last touch

Approving one of mill's pull requests is the last thing I do with it. It lands with nobody at the Mac. A design where I have to answer a prompt, click something or be watching doesn't meet that, even if it's one prompt. If you can't find a way without me, say so before you build it, and don't write the prompt up as how it works.

| Rule | What enforces it |
|---|---|
| A script that launchd runs doesn't use my `gh` login. It uses `scripts/mill_github.py`. | `scripts/check-launchd-gh`, in `hk check`, the git hooks and CI |
| An approved pull request lands without my login, updates and reruns included | `JoshsLogin` in `scripts/mill-land.test.py` |
| Each permission of mill's App is as narrow as the job allows, and has a written reason | `scripts/check-app-permissions`, against `mill/app-permissions.toml` |
| A missing permission isn't a limit. Ask me, with what needs it and what else it allows, and write down the answer. | `scripts/check-launchd-gh` refuses a `gh` workaround for a permission nobody decided against. In prose it takes judgment. |
| A task, a runbook or a handoff quotes my goal in my words, and its finish line is that goal | Nothing. It takes judgment. |

When I correct you, fix the mistake and add a row, with a check if one can catch it.

## Upstream is shared, not someone else's

brinestead (formerly brined-almanac) builds on [steading-ai/almanac](https://github.com/steading-ai/almanac), part of Steading (with skift, mill and thicket). Ivy and I collaborate on it: I have push and triage there and land PRs myself (the tracker `Resolve` effect, hyphenated workflow names, skift tracking).

- A design question upstream is one for me and Ivy to settle together. Don't call it "Ivy's call" or "the maintainer's decision", and don't hold a change back waiting for her permission. Make the recommendation and plan the upstream work as mine to drive: an issue, a PR or an ADR.
- "For me and Ivy to settle" must not turn into a softer gate. Read her intent from the record first (ADRs, PRD, roadmap, commits), make the call, and write it down as the current call with when to revisit. Questions the record can't answer go to her as a separate list, and none of them blocks the call.
- The repo is public, so anything posted there (issue, comment, PR) gets a draft for me to read first. That's a publishing rule, not an ownership one.
- The Go module path is still `github.com/ivy/almanac` and the old `ivy/almanac` URLs redirect, so leave import paths alone. In prose, say `steading-ai/almanac` or "upstream almanac".
- Dated plans, specs and reviews under `docs/plans/`, `docs/design/` and `docs/reviews/` were written when I was a downstream contributor, and some still frame upstream that way. They're history. Go by this file.

## Rules and what enforces them

When an agent repeats a mistake, add a check that fails on it and a row here.

| Rule | Enforced by |
| --- | --- |
| A script gets a local port from `reserve_port` in `scripts/stacks.sh`, never at random | `.forbidden-patterns`, run by `scripts/check-forbidden` on commit and in CI |
