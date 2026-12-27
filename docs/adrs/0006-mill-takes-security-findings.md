# 6. mill takes security findings from skift

## Status

Decided 2026-12-26, except for one part. Taking findings in `sb` means accepting a known gap, and I haven't accepted it yet (`brined-almanac#157`). Nothing is turned on: no repository declares `untrusted_input`, so mill refuses every finding.

This is the review [ADR 0004](0004-run-stock-mill-behind-a-tick.md) asks for before a second repository declares `untrusted_input`. The rest of 0004 stands.

## Context

I want almanac to file overdue security alerts into skift, and mill to pick them up and open the fix. almanac does its half. It files one node for each repository with overdue alerts. No worker takes those nodes.

Most of mill's half exists. `scripts/mill-tick` can pick a finding, and [the `dependency-alerts` workflow](../workflows.md#mill) can fix one. The tick has never handed mill a finding. The workflow has had one supervised run, on a local copy of a repository, and has never opened a real pull request.

The gap is in what mill's model can reach. It runs as the same Linux account as mill, with a shell and the network. A finding quotes text that strangers wrote, and that text could trick the model. The model can then read the run's GitHub token, which can push branches, open pull requests and merge them. It can also read the Claude login and mill's signing key. [The runbook](../runbooks/mill-runner.md#what-this-doesnt-protect-against) has the full list.

Threat model: "Mill's model today is containment, not an adversary, until it has more than one tenant", from [steading-ai/mill's `SECURITY.md`](https://github.com/steading-ai/mill/blob/main/SECURITY.md). It covers "a session that goes wrong (a mistake, a bad instruction, something it read and believed)". The same file says "The local backend doesn't isolate sessions from mill at all", and `local` is the backend mill uses here.

## Decision

1. **`sb` goes first, once I accept the gap.** The gap is the one ADR 0004 names: a tricked model can use the run's GitHub token. `sb` is the only repository mill's GitHub App is installed on, so the token reaches nothing else. Its `josh-ok` ruleset keeps the App from merging a pull request into `main` until I approve that exact commit, and its `v*` tags are locked. `untrusted_input` in `tiers.toml` is how the yes gets recorded.
2. **No second repository takes findings until the model's steps can't read the GitHub token.** `scripts/mill-vm-bootstrap --verify` has to prove it by trying as the account the model runs as.
3. **That containment is built for mill, not for farmhand.** Fixing alerts is work for mill, so the boundary goes where the work is.
4. **`scripts/mill-tick` carries findings until `mill work` can.** Its finding path stays until something else does the same job. This settles the first open decision in [the plan to shrink the wrapper](../design/2026-12-26-mill-alignment.md#decisions-only-josh-can-make), which recommended removing that path first.
5. **mill never merges a finding's pull request. A person does.** The workflow ends at a gate that only a person answers, and `scripts/check-mill-gates` fails if that changes. The gate binds mill, not a tricked model that holds the token. The lock on the default branch is what stops that model, so every repository needs the lock before the App is installed on it.

## Consequences

- Until I accept the gap, `sb`'s findings wait for the containment like every other repository's.
- After I accept it, a tricked model in `sb` can push to any branch the rulesets leave open, open a pull request that lies, and merge one I have already approved once its checks pass. It can't merge a commit I haven't approved.
- A token lasts an hour at most, but the token unit replaces it every 40 minutes while a run lasts. The model can read each new one.
- Meeting decision 2 doesn't by itself meet [the worker contract](../workflows.md#the-worker-contract), which also asks for no network. Fixing a dependency needs a package registry, so the containment has to say which addresses the model may reach.
- Findings in other repositories still need a person, or a session a person starts.
- The tick keeps the code that picks findings, and moving to `mill work` deletes less of it at first.
- Every fix waits for me. A slow review leaves the alert open.

## Options rejected

- **For 1, build the containment before any repository takes findings.** Nobody knows its size yet. mill's own sandbox expects a storage volume, a registry and a proxy that the `mill-runner` VM doesn't have. Picking up a finding, and the gate after it, would stay untested until all of that exists.
- **For 2, accept the gap one repository at a time.** All of mill's runs share one account and one home directory. A model tricked in one repository could change files there that affect the next run, in another repository. If two runs overlap, it could read both tokens. Each new repository would raise the cost of the same gap.
- **For 3, build it into farmhand.** [The farmhand spike](../spikes/2026-12-13-farmhand-no-network-case.md) ran every tool call in a container with no network. That suits a worker that only comments. A dependency fix has to reach a package registry, and mill would still have the gap.
- **For 4, wait for `mill work`, or remove the finding path now.** `mill work` first needs a command it runs before each claim, [proposed upstream](https://github.com/steading-ai/mill/issues/147) and not built. As proposed, that command can't see which node is next, so it can't tell a finding from ordinary work. Removing the path now would leave findings with no worker until all of that is settled.

## When to revisit

- When `--verify` proves that the model's steps can't read the token. A second repository can then declare `untrusted_input`.
- When `mill work` can keep a worker to findings and give them the `dependency-alerts` workflow. The tick's finding path can go then.
- If I say no to the gap in `sb`, or `sb` loses its lock on `main`. Decision 1 falls, and `sb` waits for the containment.
- If mill's threat model changes.
