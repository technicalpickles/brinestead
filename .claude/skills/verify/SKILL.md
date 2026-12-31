---
name: verify
description: Prove a change to brinestead works without starting mill, touching a VM or writing to skift or GitHub, through its tests, its scripts' dry runs, and previews of a mill workflow or tick. Use before calling a change to scripts/, mill/workflows, tiers.toml, budget.toml, checks/, the Rust or Go code or the site done, or when asked to run, test or try something here.
---

# Verify brinestead

Nothing here needs starting first. A change shows up in a test, in a dry run from your worktree, or only in a real run. This says which, and which commands are real runs.

**Read a script before you run it, and never run one with no arguments to see what it does.** For most of them, no arguments means do it.

## Doctor

From the root of your worktree:

```bash
mise ls --local                            # go, rust, hk, shellcheck and gitleaks, none of them missing
scripts/check-mill-gates                   # Go works, and every workflow ends in a person's gate
.claude/skills/verify/scripts/preview      # lists the previews
```

`mise trust` and `mise install` fix the first. No database is needed. The first Rust build in a new worktree takes a few minutes. `scripts/review-batch` and `scripts/mill-repo` use my `gh` login. When those time out, `gh` is waiting for an approval on my Mac or phone, so don't loop on them.

## Drive

Run the row for what you changed, then [the whole suite](#the-whole-suite).

| Changed | Run | Also shows |
|---|---|---|
| `scripts/X`, `checks/X`, `puller/X` | the `.test.sh` or `.test.py` beside it | [its dry run](#dry-runs) |
| `mill/workflows/` | `.claude/skills/verify/scripts/preview workflows` and `scripts/check-mill-gates` | the `*.test.sh` beside the step's script |
| `tiers.toml`, `scripts/mill-tick` | `.claude/skills/verify/scripts/preview tick` | `cargo test --test tiers`, `go test ./tiers` |
| `budget.toml` | `scripts/budget-check --check` | `scripts/budget-check`, the decision right now |
| `compose*.yaml` | `scripts/compose-config-check` | |
| Rust in `src/` | `cargo test --test <name>` | `scripts/host-state-dry-run <reports-dir>` |
| Go | `go test ./<package>/...` | `scripts/check-hostilevet` |
| Rust or Go scans and keys | `cargo build --locked --bins --examples`, then `go run ./cmd/brined-almanac compare --rust target/debug/brined-almanac --expect compare/testdata/compare.golden` | [divergences](../../../docs/divergences.md) |
| `site/` | `go run ./cmd/site --out dist/site` | `mise run site` serves it, until you stop it |

`preview workflows` runs the mill version pinned in `mill/vm/mise.toml`, so it catches what `check-mill-gates` doesn't look for, like a step with an evidence type mill doesn't have.

`preview tick` reads the real backlog with your worktree's rules and prints a reason for every node. It asks about this time tomorrow, because your own session makes the budget rule skip every tick today. It can't see mill's run history, so a node it calls eligible may still be refused in the VM.

### The whole suite

```bash
hk check --all                           # Go tests, clippy, shellcheck, gitleaks, forbidden strings, compose
mise run test >target/test.log 2>&1      # every script's test, and the Rust tests; stubs stand in for gh, skift, orb and docker
```

**Changed only docs or this skill?** Run `hk check --all`, whose Go tests read some docs, and any command you wrote down. `docs/mill-tick.md` also needs `scripts/mill-tick.test.sh`, which reads it. **Only a test?** Run that test and `hk check --all`, and [make it fail once](#evidence). CI runs the rest.

- Run `mise run test` in the background: it takes about 18 minutes in CI, and longer on a busy Mac. The slowest in CI are the tests of `mill-land`, 6 minutes, and `mill-validate` and `mill-tick`, about 2 each.
- It stops at the first failure, so a red run says nothing about the scripts after it. Don't pipe it into `tail`, which hides the exit status.
- A test that fails only sometimes: keep that run's log, because a rerun won't tell you what failed. To show a race, add a `sleep` at the suspected point for a moment, instead of loading the machine.
- CI also runs `scripts/check-hostilevet`, the `compare` row above and both image builds, and builds the site when `site/` or `cmd/site/` changes.
- A new shell script goes in `hk.pkl`'s shellcheck list, and a new test in `mise.toml`'s `test:portable`. Neither is found by itself.

## Dry runs

These only read or print.

| Command | Shows |
|---|---|
| `scripts/mill-start --dry-run <repo>...` | The transcript time it would send, and the turn order. It doesn't touch the VM. |
| `scripts/install-mill-start --list` | The repositories the installed LaunchAgent serves |
| `scripts/install-mill-start --print <repo>...`, `scripts/install-host-state --print`, `scripts/install-farmhand --print` | The LaunchAgents. They name the main checkout, whichever worktree you're in. |
| `scripts/review-batch` | Pull requests waiting on me |
| `scripts/mill-repo check <repo>` | What a repository still needs before mill can work on it. 3 is the best exit status it can give. |
| `scripts/host-state-dry-run <reports-dir>` | What a first host-state scan would file. It never calls a report stale. |

**These say dry run and do more than read,** so don't use them as a check:

| Command | What it does |
|---|---|
| `scripts/mill-finish --dry-run`, `scripts/mill-land --dry-run` | Mint a GitHub token in the VM, which can hold up a tick |
| `scripts/mill-validate --dry-run` | That, and a paid Claude session |
| `scripts/mill-tick` by itself | Adds a `dry-run` line to [the tick log](../../../docs/mill-tick.md#the-log), on purpose. `preview tick` keeps it out. |
| `scripts/bugsink-dry-run`, `scripts/cutover` | Take production credentials, with an approval from me |
| `scripts/mill-vm-bootstrap --verify`, `--drill`, `--check-app` and `--try-app`, `scripts/runner-vm-bootstrap --verify` | Run things inside a VM. `--try-app` also mints a token there. |

## Real runs

Never run these to verify something. Leave them to me or to the LaunchAgent, unless your task names one.

| It | Scripts |
|---|---|
| Starts mill, or another paid Claude session | `mill-start`, `mill-tick --run`, `install-mill-start`, `mill-validate`, `farmhand-run`. `mill-mcp` lets a session cancel and rerun runs. |
| Changes a VM | `mill-vm-bootstrap`, `runner-vm-bootstrap`, `mill-start`, any `orb -m`, which also starts a stopped VM, and `mill/vm/spike/` |
| Merges pull requests | `mill-land`, and `mill-start`, which runs it first |
| Writes to skift | `mill-finish`, `mill-land`, `mill-validate`, `mill-start`, which runs all three, `farmhand-run` |
| Writes to GitHub | `mill-land`, `mill-start`, `review-batch ready`, `almanac-close`, `almanac-gh comment` and `create`, `farmhand-run`, `farmhand-harvest`, `mise run live` |
| Changes production or this Mac | `deploy`, `switch --apply`, `restore`, `cutover --apply`, `go-prod`, `mise run prod`, `live-interop`, `install-host-state`, `install-farmhand` |

`mise run switch:rehearse`, `restore:drill` and `image:smoke` are safe but slow: they build throwaway Docker stacks. Run the first two after a change to `switch`, `deploy`, `restore` or a prod compose file, and the last after one to an image.

## What only a real run proves

Say these are unproven instead of implying a dry run covered them:

- **mill finishing a node with your workflow.** Loading isn't running: nothing here starts a session, the box or a gate. [What a first real run needs](../../../docs/mill-tick.md#before-a-first-real-run).
- **Anything in the VM:** units, firewall, tokens, [the box](../../../docs/runbooks/mill-runner.md#the-box).
- **That the VM has your change.** Merging doesn't update it. [Starting a tick from the Mac](../../../docs/runbooks/mill-runner.md#starting-a-tick-from-the-mac).
- **An approved pull request landing.** The tests use a stub GitHub. [Landing what I approved](../../../docs/runbooks/mill-runner.md#landing-what-i-approved).
- **A deploy.** [The Go stack](../../../docs/runbooks/go-prod.md#deploy).

## Evidence

Show the command and its output before and after your change, and make the check fail once on purpose. Put both in the pull request.

A new test has to fail against the old script. A test runs the script beside it, so commit first, then put the old one there for a moment:

```bash
git restore --source origin/main scripts/X   # or your pull request's base
scripts/X.test.sh                            # fails, on the check you added
git restore scripts/X
```

When only the test changed, break the script by hand instead.

This repository is public, and `preview tick`, `review-batch` and `host-state-dry-run` print private repository names, node titles or hosts. Trim those first. `scripts/check-forbidden <file>` checks a draft against the private list.

## Cleanup

The previews and dry runs clean up after themselves. `target/` and `dist/` are gitignored and go with the worktree. Stop `mise run site` yourself if you started it.
