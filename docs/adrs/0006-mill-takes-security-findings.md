# 6. mill takes security findings from skift

## Status

Decided 2026-12-26. The same day I accepted the known gap for `sb`, and only for `sb`, on the condition that new package versions wait ([decision 1](#decision)). `brined-almanac#162` turns it on: `sb` declares `untrusted_input`, and `scripts/mill-tick` takes a finding only where npm has the wait, which `scripts/mill-vm-bootstrap` sets.

Updated 2026-12-27: [`dotfiles` is the second repository](#dotfiles).

This is the review [ADR 0004](0004-run-stock-mill-behind-a-tick.md) asks for before a second repository declares `untrusted_input`. The rest of 0004 stands.

## Context

I want almanac to file overdue security alerts into skift, and mill to pick them up and open the fix. almanac does its half. It files one node for each repository with overdue alerts. No worker takes those nodes.

Most of mill's half exists. `scripts/mill-tick` can pick a finding, and [the `dependency-alerts` workflow](../workflows.md#mill) can fix one. The tick has never handed mill a finding. The workflow has had one supervised run, on a local copy of a repository, and has never opened a real pull request.

The gap is in what mill's model can reach. It runs as the same Linux account as mill, with a shell and the network. If something it reads tricks it, it can use the run's GitHub token, which can push branches, open pull requests and merge them. It can also read the Claude login and mill's signing key. [The runbook](../runbooks/mill-runner.md#what-this-doesnt-protect-against) has the full list.

What a finding run takes in from outside, and from whom:

| What | Who controls it |
|---|---|
| The finding's alert number, age and link | GitHub |
| Its severity, advisory id and fixed version | GitHub's advisory database, often from a maintainer's report |
| Its package name | Whoever published the package |
| Its manifest path | Me: it's a path in the repository |
| Open comments on the node | People and agents with access to my skift |
| npm's output: advisory titles, deprecation notices | Reporters and package maintainers |
| Package code, which runs on install and in the tests, and any README or changelog the model opens | Package maintainers |

A finding never carries an advisory's title or description. almanac drops them (`securityalerts/alerts.go`), so the finding itself is a small part of the risk. npm is the larger part, and package code doesn't have to trick the model: it runs as the account that can read the token. Ordinary mill work in `sb` already runs package code that way. What a finding adds is moving to newer versions, so the case to plan for is a hijacked release that's a few hours old.

Threat model: "Mill's model today is containment, not an adversary, until it has more than one tenant", from [steading-ai/mill's `SECURITY.md`](https://github.com/steading-ai/mill/blob/main/SECURITY.md). It covers "a session that goes wrong (a mistake, a bad instruction, something it read and believed)". The same file says "The local backend doesn't isolate sessions from mill at all", and `local` is the backend mill uses here.

## Decision

1. **`sb` goes first. I accept the gap there, and new versions wait 7 days.** The gap is the one ADR 0004 names: a tricked model, or a bad package, can use the run's GitHub token. `sb` is the only repository mill's GitHub App is installed on, so the token reaches nothing else. Its `josh-ok` ruleset keeps the App from merging a pull request into `main` until I approve that exact commit, and its `v*` tags are locked. `untrusted_input` in `tiers.toml` is the switch, and this ADR is the reason for it. The wait matches [my Renovate policy](https://github.com/technicalpickles/renovate-config). npm enforces it with `min-release-age`, so it doesn't rest on the model. When the only version that fixes an alert is younger than that, the run may take that one version, and the pull request says so.
2. **No second repository takes findings until the model's steps can't read the GitHub token.** `scripts/mill-vm-bootstrap --verify` has to prove it by trying as the account the model runs as.
3. **That containment is built for mill, not for farmhand.** Fixing alerts is work for mill, so the boundary goes where the work is.
4. **`scripts/mill-tick` carries findings until `mill work` can.** Its finding path stays until something else does the same job. This settles the first open decision in [the plan to shrink the wrapper](../design/2026-12-26-mill-alignment.md#decisions-only-josh-can-make), which recommended removing that path first.
5. **mill never merges a finding's pull request. A person does.** The workflow ends at a gate that only a person answers, and `scripts/check-mill-gates` fails if that changes. The gate binds mill, not a tricked model that holds the token. The lock on the default branch is what stops that model, so every repository needs the lock before the App is installed on it.

## `dotfiles`

Added 2026-12-27. [Decision 2](#decision) set the condition for a second repository, and it's met: sessions run in [the box](../runbooks/mill-runner.md#the-box), and `--verify` tries to read the GitHub token from in there and is refused. The VM also holds one repository's token at a time, so a run in one can't reach the other's.

What's different from `sb`:

- **A bad merge reaches further.** Nothing publishes from `dotfiles`, but my Macs, Claude's cloud sessions and new VMs run what's on `main`, and it holds the rules and permissions Claude works under. [Its `SECURITY.md`](https://github.com/technicalpickles/dotfiles/blob/main/SECURITY.md) lists what picks it up. That raises the cost of approving a pull request without reading it, and changes nothing about who can merge.
- **Its lock is admins-only, not `owner-approved`.** I push to `main` there myself, and so do agents running as me, so all it needs is to keep mill out. The `main-admins-only` ruleset does that, and has been on since 2026-12-27, before the App. What it costs is auto-merge. Declaring it in `tiers.toml` does nothing until then, because mill has no token for it and the Mac starts no tick.

## Consequences

- Once it's on, a tricked model in `sb` can push to any branch the rulesets leave open, open a pull request that lies, and merge one I have already approved once its checks pass. It can't merge a commit I haven't approved.
- A token lasts an hour at most, but the token unit replaces it every 40 minutes while a run lasts. The model can read each new one.
- Meeting decision 2 doesn't by itself meet [the worker contract](../workflows.md#the-worker-contract), which also asks for no network. Fixing a dependency needs a package registry, so the containment has to say which addresses the model may reach.
- Findings in repositories that aren't opted in still need a person, or a session a person starts.
- The tick keeps the code that picks findings, and moving to `mill work` deletes less of it at first.
- The wait covers versions a run picks. `npm ci` still installs a young version that the lockfile already names. The wait is an npm setting, so another package manager needs its own before a repository that uses it takes findings.
- Every fix waits for me. A slow review leaves the alert open.

## Options rejected

- **For 1, build the containment before any repository takes findings.** Nobody knows its size yet. mill's own sandbox expects a storage volume, a registry and a proxy that the `mill-runner` VM doesn't have. Picking up a finding, and the gate after it, would stay untested until all of that exists.
- **For 2, accept the gap one repository at a time.** All of mill's runs share one account and one home directory. A model tricked in one repository could change files there that affect the next run, in another repository. If two runs overlap, it could read both tokens. Each new repository would raise the cost of the same gap.
- **For 3, build it into farmhand.** [The farmhand spike](../spikes/2026-12-13-farmhand-no-network-case.md) ran every tool call in a container with no network. That suits a worker that only comments. A dependency fix has to reach a package registry, and mill would still have the gap.
- **For 4, wait for `mill work`, or remove the finding path now.** `mill work` first needs a command it runs before each claim, [proposed upstream](https://github.com/steading-ai/mill/issues/147) and not built. As proposed, that command can't see which node is next, so it can't tell a finding from ordinary work. Removing the path now would leave findings with no worker until all of that is settled.

## When to revisit

- When `--verify` proves that the model's steps can't read the token. A second repository can then declare `untrusted_input`.
- When `mill work` can keep a worker to findings and give them the `dependency-alerts` workflow. The tick's finding path can go then.
- If `sb` loses its lock on `main`, or mill's App is installed on a second repository. My yes in decision 1 assumed neither.
- If almanac starts putting an advisory's title or description in a finding. My yes assumed it doesn't.
- If mill's threat model changes.
