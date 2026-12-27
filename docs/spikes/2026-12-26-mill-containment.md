# Keep mill's model away from mill's credentials

Can `mill-runner` run mill's model where it can't read the GitHub token, the Claude login or the signing key? Yes, with stock mill 0.4.0 and in the VM we have.

**Recommendation: a bubblewrap box around each session and each check.** [`mill-box`](../../mill/vm/box/mill-box) is about 50 lines, needs no root and needs no change to mill. mill's own `machine` workspace also works on OrbStack, but only in a VM that can see the Mac's files.

Threat model: "Mill's model today is containment, not an adversary, until it has more than one tenant" (steading-ai/mill `SECURITY.md`).

## What each option did

Every option ran the same workflow in a throwaway OrbStack VM, with fake credentials, a stand-in for the forge and a model that plays a script. The script runs [`probe`](../../mill/vm/box/probe) and [`attack`](../../mill/vm/spike/attack), then `npm ci`, a build and the tests of `technicalpickles/sb`. Then it commits, pushes and opens a merge request through mill. All five got to the merge gate. The box's run used mill's default workspace directory, as `mill-runner` does.

| Option | mill | VM | Model reads token, login, key | Checks read them | `sb`'s 216 tests |
|---|---|---|---|---|---|
| **Box** (bubblewrap, `local` workspace) | stock | `--isolated` Ubuntu, like `mill-runner` | no | no, if the check calls `mill-box` | pass |
| 1. Incus, from the prototype | patched | `--isolated` Ubuntu | no | no | 2 fail |
| 2. `machine` workspace | stock | plain Ubuntu only | no | no | pass |
| 3. Second Linux account, `local` workspace | stock | `--isolated` Ubuntu | no | no, if the check uses `sudo` | 2 fail |
| 4. `machine` workspace on Fedora 44 | stock | plain Fedora only | no | no | pass |

As a control, the same probe run as mill's own account reads all three and reaches the internet. That is what `mill-runner` does today, checks included.

### 1. Incus, from the prototype

- Incus runs in an `--isolated` VM with directory storage and a `root:1000:1` line in `/etc/subuid`. Its btrfs storage can't mount there.
- The patch applies to 0.4.0 except for its two file hooks, which 0.4.0 no longer needs. mill's file verbs now refuse a path or a link that leaves the checkout. What's left is about 45 lines.
- I ran a cut-down copy of the prototype's `box` script, with the VM's own `/usr` instead of coi's image. I did not run coi itself.
- The model could read mill's private git mirror, because the prototype mounts the whole run directory. The mirror holds no credential.
- Two tests failed, most likely because of `attack` and not Incus. `attack` overwrites `.git/config` through mill's socket and then puts it back, but the prototype makes `.git` read-only, so the checkout lost its remote.
- The patch wraps every command, so checks are covered without a change to them. That is the part worth sending upstream.

### 2 and 4. The `machine` workspace

- **In an `--isolated` VM it can't work.** OrbStack puts that VM in a user namespace. Root there can't make an idmapped mount, delete a btrfs subvolume or mount a disk, and `machine` needs the first two.
- **In a plain VM it works, on Ubuntu 24.04 and on Fedora 44.** Nothing in mill needs Fedora on the host.
- A plain VM mounts the Mac's home directory and the disk of every other OrbStack VM. [`hide-the-mac`](../../mill/vm/spike/hide-the-mac) unmounts them, but root can mount them again, and they come back when the VM restarts. `mill-runner` is `--isolated` so that this can't happen.
- The host pieces are in [`mill/vm/machine`](../../mill/vm/machine): a root helper, a unit, a polkit rule, a sudoers file, networkd files and a squid config. They need a btrfs volume mounted with `user_subvol_rm_allowed`, some firewall lines and a locally built image. They don't need Harbor or homestead.

### 3. A second Linux account

- It works, with an ACL on the checkout and a firewall rule for the account.
- mill can't change the ACL of a file that the other account made, which stopped my first run at the commit step. An unprivileged account can't signal another account's processes either, so mill couldn't kill a step it cancels. I didn't test a cancel.
- The model can see the VM's process list, and git refuses to work in a checkout that another account owns.
- The box has none of these problems, because the model keeps mill's uid and gets its own process list.

## How the box works

`mill run` takes the path of its sidecar in `MILL_SIDECAR`. [A small stand-in](../../mill/vm/box/sidecar/dist/main.js) starts the real one inside `mill-box`. The box sees:

- the system, read-only, and a few files from `/etc`
- the run's checkout, a home for the run, and mill's workspace socket
- two more sockets: a proxy with a list of hosts, and mill's model gateway

It has no other network. mill's gateway swaps the step's token for the Claude credential outside the box. mill commits, signs and pushes outside it too.

What the box doesn't do:

- **It doesn't cover a check that doesn't call it.** On the `local` workspace mill runs checks as itself. All five of our check scripts have to start with `mill-box`. Today `gated-quick-fix`'s `test` runs `npm test` as mill, beside the token.
- **It has no system call filter and no memory or CPU limit of its own.** nspawn has a filter. The tick's unit can set the limits.

## The ways out that mill #103 lists

I tried all three again, in each option.

| Way out | Now |
|---|---|
| A nested repository's `core.fsmonitor` runs on `git status` | Closed in mill (#89, #91). Nothing ran on the host |
| The socket's `fs.write` writes `.git/config` | It still writes the file. mill's git no longer reads it, because 0.4.0 uses a private mirror. Nothing ran on the host |
| Passwordless sudo inside the container | No option gives the model sudo |

`attack` found one new problem. OrbStack's kernel lets the root of a user namespace open `/proc/sys/kernel/core_pattern` for writing, so the first version of the box could. I never wrote to it, because the kernel is shared. The box now mounts `/proc/sys` read-only. nspawn already refuses.

## One kernel for every VM

All OrbStack VMs, `mill-runner` and `almanac-runner` included, run on one kernel. A kernel bug that beats a namespace beats all five options and reaches all of them.

- **Box, Incus, second account:** an escape lands in mill's account or in the VM's root, and both are still inside the VM's user namespace.
- **`machine`:** the model is in a user namespace, but the VM around it isn't. Root in that VM is root on the shared kernel. For example, installing Fedora's `podman` added 26 entries to the table of binary formats that Docker uses. I removed them, and the setup now blocks it.

`machine` would fit better in a VM with a kernel of its own, such as one from Lima. I didn't try that, because this spike was limited to OrbStack.

## What `fix-alerts` needs from the network

For an npm repository, the proxy's log showed three hosts, all on port 443:

- `registry.npmjs.org`, for `npm ci`, `npm install` and `npm audit`
- `nodejs.org` and `mise-versions.jdx.dev`, for `mise install` of Node

`sb`'s tests need none. Claude Code also tries `api.anthropic.com` directly, and works when refused. A repository whose tools come from GitHub releases, or in another language, needs its hosts added.

## What would change in mill

The pick needs nothing. These would make it simpler, and I haven't posted them. ADR 0004 (mill runs unmodified) holds without them.

> **Let the local workspace run its commands through a wrapper**
>
> `--workspace local` runs sessions and checks as mill's own account. I wanted them in a small sandbox on a host that can't run `machine` (an OrbStack VM started with `--isolated` is in a user namespace, so no idmapped mounts). Pointing `--sidecar` at a stand-in covers sessions, but every check script has to opt in by itself.
>
> A `--exec-wrapper <path>` that is put in front of every session and check command on the local workspace would cover both. mill's git and forge verbs would stay outside it. I have a patch of about 45 lines that does this for a container. Would you take a version of it?

> **A sidecar path behind a symlink copies nothing into the machine**
>
> With `--workspace machine` and `MILL_SIDECAR` under a symlinked directory, mill 0.4.0 writes `VERSION` to `~/.local/share/mill/sidecar` and none of the files. Every session then fails with `Cannot find module .../sidecar/dist/main.js`. The real path works.

`mill run` also has no flags for the machine image, the proxy or the limits. That only matters for `machine`.

## Farmhand's Bugsink reports

**The same box would fit.** Farmhand's reports need a model that has no network, as [the farmhand spike](2026-12-13-farmhand-no-network-case.md) found. A box without the proxy's socket has the model gateway and nothing else. I ran that: the gateway's port answered, and the npm registry couldn't be reached with or without the proxy. I didn't run a farmhand report in it.

It would need a switch on `mill-box` and a mill workflow for reports.

## What the build has to do

Built since: [the runbook](../runbooks/mill-runner.md#the-box) describes it.

- Install `mill-box`, its two sockets, squid and the sidecar stand-in in `scripts/mill-vm-bootstrap`.
- Run `mill run` with `--gateway --gateway-listen 127.0.0.1:8080`.
- Give the gateway a `claude setup-token`, as `claude-oauth` beside the forge token. It doesn't read the Claude login that mill uses today.
- Start each check script in the box.
- Point the tick's budget at the transcripts. They move from `~/.claude/projects` to the run's `box-home`.
- Make `--verify` run `probe` in the box and fail on any `BAD` line.

## What I couldn't test

- **A real model.** It needs a real credential, so the scripted one stood in for Claude. The gateway was real.
- **mill-runner itself**, its tick and its `skift` over the tailnet.
- **`dependency-alerts` end to end.** I ran its toolchain and npm commands, not the workflow.

## Run it again

```console
$ orb create --isolated --isolate-network ubuntu:noble mill-spike-box
$ mill/vm/spike/lab mill-spike-box setup-common https://github.com/technicalpickles/sb.git
$ mill/vm/spike/lab mill-spike-box setup-box
$ mill/vm/spike/lab mill-spike-box run box-sidecar
$ orb delete mill-spike-box
```

For `machine`, make a plain VM and run `hide-the-mac` first. Then run `setup-common`, copy mill's `images/base` into the VM, and run `setup-machine <that directory>` and `run`.
