# Runbook: the mill-runner VM

mill works on real repositories in an OrbStack VM on the Mac. It reads text from outside and runs other people's packages ([what, and from whom](../adrs/0006-mill-takes-security-findings.md#context)), so assume its model can be tricked. There are two boundaries. [The box](#the-box) keeps the model from mill's own credentials and from most of the internet. The VM and the Linux user `mill` keep it from the Mac, my GitHub login, the GitHub App's private key, and farmhand's credentials. [What this doesn't protect against](#what-this-doesnt-protect-against) is the rest of the story.

How far to take this follows mill's own [threat model](https://github.com/steading-ai/mill/blob/main/SECURITY.md): contain a session that goes wrong (a mistake, a bad instruction, something it read and believed). Stopping someone who is deliberately steering it is out of scope, so prefer a cheap setting on the repository over a new gate that costs me a step every time.

Why mill gets a VM and a GitHub App apart from farmhand's is [ADR 0004](../adrs/0004-run-stock-mill-behind-a-tick.md). mill has worked on `sb` here since 2026-12-26. [Before mill can run](#before-mill-can-run) is the order the setup goes in.

## What runs where

| Piece | Who owns it | What it does |
|---|---|---|
| `mill-runner` | OrbStack, Ubuntu | Isolated, with no mounts and no SSH agent. |
| user `mill` | | Runs mill. The model, and the builds and tests of the repository, run as `mill` too, in [the box](#the-box). No sudo, no extra groups, no cron, no user manager, so nothing it starts outlives the unit that started it. |
| `/etc/nftables.conf` | root | Lets the VM out to the internet and nowhere nearer but [skift](#skift), and lets nothing in. A port opened in the VM stays in the VM. |
| `mill-box` | root | Runs a command in [the box](#the-box). |
| `mill-box@3128.socket`, `mill-box@8080.socket` | root | The box's two ways out: the proxy, and mill's gateway to Claude. |
| `squid.service`, `/etc/squid/mill-allowed-hosts` | root | The proxy, and the hosts it lets the box reach. |
| `mill-token@<repo>.service` | root | Keeps a GitHub App token for one repository in `/run/mill-token/<repo>/forge-token` while something needs it, and mill's Claude token beside it in `claude-oauth`. `mill` can read the files and not change them. |
| `mill-tick@<repo>.service` | root | Runs one tick of `scripts/mill-tick` as `mill` on one repository, with that repository's token. Installed, never enabled: [the Mac starts each one](#starting-a-tick-from-the-mac). |
| `mill-read-<number>.service` | a user of its own | [One read of GitHub for the Mac](#reading-github-for-the-mac). Made when it's needed and gone after. No file on the VM defines it: `scripts/mill_github.py` on the Mac does. |
| `mill-store.service` | `mill` | [mill's store](#mills-store): the record of its runs, and the workflows they follow. Starts at boot. |
| Postgres 16 | `postgres` | Holds the store's database, `mill`. No password and no port. |
| `/var/lib/mill-budget/mac.jsonl` | root | An empty file. Its time is when Claude was last used on the Mac, which the tick's budget rule reads. `scripts/mill-start` on the Mac sets it before each tick. |
| `tailscaled` | root | The VM's own node on the tailnet, tagged `tag:mill`. It's who [skift](#skift) takes mill for. |
| `/etc/mill-tick/skift.env` | root, 0644 | skift's address, which the tick and mill read from. The bootstrap writes it. |
| `/etc/npmrc` | root, 0644 | npm's settings for every account, linked from node's own directory. npm picks no version published less than 7 days ago ([ADR 0006](../adrs/0006-mill-takes-security-findings.md#decision)). |
| `/etc/mill-token/op-token` | root, 0600 | The 1Password service account token. It reads the `mill-runner` vault, which holds the App's key. |
| `/etc/mill-token/claude-oauth` | root, 0600 | [mill's Claude token](#the-claude-token), from `claude setup-token`. |
| `/opt/brined-almanac` | root | A clone of `main`. mill reads its scripts and workflow from here and can't change them. |
| `~mill/.local/state/mill/workspaces/signing` | `mill` | mill's commit signing key, made in the VM. |

`scripts/mill-vm-bootstrap` builds all of it from the Mac, and is safe to run again. It copies the files root runs from your checkout, so run it again after changing one. Four flags check the result:

- `--verify` tries, as `mill`, what a tricked model would try first. In [the box](#the-box), it tries to read each credential and to reach addresses off the list. It plants fakes where the tokens go, and fails if `mill` can't read those outside the box, because then a refusal inside says nothing. Root starts each try with its own tools and a clean environment, so nothing in `mill`'s home changes the answer. From the Mac, it opens a port as `mill` and checks that the Mac doesn't serve it. It also checks that nothing starts a tick by itself: the tick's unit isn't enabled, and no other unit, timer, cron or at job names it. A script that one of those runs, and that starts a tick, gets past it.
- `--drill` runs the real token unit on a fake key and a stub GitHub, through renewal, a stop, a crash and a failed renewal.
- `--check-app` signs in to GitHub as the App and says where it's installed. It mints nothing.
- `--try-app <repo>` mints a real token, prints the repositories it reaches, and checks that it's gone afterwards.

### The box

`mill-box` ([`mill/vm/box`](../../mill/vm/box)) starts a command with bubblewrap. The command sees the system read-only, the run's checkout, a home of the run's own (`box-home`, beside the checkout), and mill's socket for that run. It doesn't see `mill`'s home, the tokens, the signing key, mill's store or other runs. It has no network but two sockets:

- **The proxy** lets through HTTPS to the hosts in [`allowed-hosts`](../../mill/vm/box/allowed-hosts), and nothing else.
- **mill's gateway** holds the Claude token. A session gets a token that only works at the gateway and only for its step.

What runs in it:

- **Every session.** The tick gives mill [a sidecar](../../mill/vm/box/sidecar/dist/main.js) that starts mill's own in the box.
- **Every check script** in `mill/workflows`. Each one starts itself again in the box. `open-pr` checks the text in there. Outside, it only asks mill to push and to open the pull request, and never reads the checkout.

mill itself runs outside. It pushes, opens pull requests and signs commits, so the credentials stay with it.

**It fails closed.** With no `mill-box`, no Claude token or no sidecar in the checkout, the tick stops before mill starts and says why. A check script with no `mill-box` fails.

**To let the box reach another host,** add it to `allowed-hosts` with the reason, merge, and run the bootstrap. To see what was refused: `orb -m mill-runner -u root grep DENIED /var/log/squid/access.log`. Claude Code tries `api.anthropic.com` for its own extras, and works without.

A run's transcripts are in its `box-home`, not in `mill`'s home. mill looks for them in `mill`'s home to archive them, finds none, and says nothing. They go when the run's workspace is removed.

### The firewall

OrbStack's `--isolate-network` is on, and the firewall does the rest. From user `mill`, outside the box, it allows GitHub, npm, 1Password, Anthropic and the rest of the public internet. It refuses the Mac at every address, other VMs, containers, the LAN and the tailnet, and any connection into the VM. The one exception is [skift](#skift), for `mill`, through the VM's own tailnet node. OrbStack serves ports opened in a VM on the Mac's own addresses, through its agent in the VM; the firewall refuses the agent's connections, so a port `mill` opens is reachable only inside the VM. `--verify` checks each of these, and that the rules loaded are the ones in the files.

`/etc/nftables.conf` starts with `flush ruleset`, and every bootstrap reloads it. That wipes any rule another program added, and tailscaled doesn't put its own back, so tailscaled runs with `--netfilter-mode=off` and adds none.

### mill's store

`mill-store.service` runs `mill serve` over Ubuntu's Postgres 16 in the VM. The bootstrap sets up both, and nothing about them needs an account or a secret. Postgres listens on its unix socket only and knows `mill` by its Linux account, so there's no password. `mill` owns the database `mill` and has no other right in Postgres.

The service runs as `mill` because by default mill lets only the store's own account write a run, and `mill run` is that account here. The box has neither the store's socket nor Postgres's, so the model can't change it.

Each start of the service stores every workflow in `/opt/brined-almanac/mill/workflows` as the newest version, so there's nothing to push by hand. `gated-quick-fix` uses `quick-fix`'s skills and `feature`'s `review` skill, which the bootstrap links from the pinned mill release into `mill/workflows/quick-fix` and `mill/workflows/feature`, so a mill version bump is what changes them. A checkout that gains a borrowed workflow needs the bootstrap run before the next tick, or the store can't load it. A workflow mill can't load stops the start. Each tick restarts the service first, and doesn't run if that fails.

A reboot keeps the store. `orb delete mill-runner` loses it, with the history and any run that waits at a gate.

If it fails: `orb -m mill-runner -u root journalctl -u mill-store -n 50`.

## One-time steps

All of them work from a phone. For the ones on the Mac, use an SSH client: connect with `ssh -t`, with the OrbStack app running.

**Done on 2026-12-15:** the App `technicalpickles-mill` exists, and the 1Password vault `mill-runner` has its item `github-app`, with the field `client-id` and the attached `private-key.pem`. [How to make them again](#making-the-app-again) is below. The App has been installed on `sb` since 2026-12-25.

1. **Make a service account that reads one vault.** Sign in at 1password.com in the phone's browser.
   1. Go to Developer, Directory. Under Infrastructure Secrets Management, select Other, then Create a Service Account.
   2. Name it `mill-runner`. Don't let it create vaults.
   3. Select the `mill-runner` vault and no other. Open the vault's settings icon and leave only reading items on. Give it no Environments. None of this can be changed later, so a mistake means a new service account.
   4. Select Create Account. The token shows once. Save it in 1Password, in your Private vault. Not in `mill-runner`, which the VM can read.

2. **Put its token on the VM.** It goes from the 1Password app to a hidden prompt in the VM. Never put it in a chat or on a command line. On the Mac, open a root shell in the VM:

   ```bash
   orb -m mill-runner -u root bash
   ```

   Paste this line as it is and press return:

   ```bash
   umask 077; read -rs -p 'service account token: ' t && printf '%s\n' "$t" >/etc/mill-token/op-token && unset t && echo saved
   ```

   At the prompt, paste the token and press return. Nothing shows while you paste, then it says `saved`. Type `exit`. The file is root's, mode 0600, in a directory that `mill` can't open. The token isn't in the shell history, because only the line above is.

3. **Check that the key works, with no token minted.** On the Mac, from the repository checkout:

   ```bash
   scripts/mill-vm-bootstrap           # only if the checkout changed since the last time
   scripts/mill-vm-bootstrap --check-app
   ```

   This is the right answer. Before the App is installed, it says `installed on: nothing`:

   ```
   vaults it can read: mill-runner: ok
   app: technicalpickles-mill
   permissions: administration=read,checks=read,contents=write,metadata=read,pull_requests=write,statuses=read
   installed on: technicalpickles (selected repositories)
   App permissions: ok
   no token was minted
   ```

   It signs in to GitHub as the App, which proves the client ID and the key, and only asks what the App is and where it's installed. It never asks for an installation token, so it's safe after the install too.

4. **Put mill's Claude token on the VM,** as in [The Claude token](#the-claude-token). Then `scripts/mill-vm-bootstrap --verify` should show no `FAIL`, and no `pending` but the three that wait for [skift](#skift): `tailnet node`, `skift address` and `reads skift`.

Don't install the App on a repository until it passes [Giving mill a repository](#giving-mill-a-repository).

5. **Lock the repository**, as that section says. `sb` was locked on 2026-12-24.
6. **Install the App.** On github.com: Settings, Developer settings, GitHub Apps, `technicalpickles-mill`, Install App, technicalpickles, Only select repositories, `sb`.
7. **Mint a real token once.** On the Mac. It should say `reaches: technicalpickles/sb` and `token removed`.

   ```bash
   scripts/mill-vm-bootstrap --try-app sb
   ```

### Giving mill a repository

mill is meant to merge its own pull requests, and upstream leaves it to the repository to say no ([mill ADR 9](https://github.com/steading-ai/mill/blob/main/docs/adrs/009-auto-merge-always.md)). Our workflows stop at a gate instead, and the box keeps the token from the model. But mill holds a token that can merge, so the repository still has to refuse it.

Before the App goes on a repository, run this on the Mac, from an up-to-date checkout of `main`:

```bash
scripts/mill-repo check <repo>...
```

It prints each requirement as `ok`, `missing` or `unknown`, who does each missing one, the lockfiles, and what a push, merge, tag and release set off as far as the workflows show. It only reads. Exit 1 means something is missing, and 3 means something is `unknown` and nothing is known to be missing. A repository that's fully set up exits 3, because these can't be read from here:

| `unknown` | How to check it |
|---|---|
| mill's GitHub App | After the install: `scripts/mill-vm-bootstrap --try-app <repo>`, which mints a token and removes it. |
| VM checkout | After the `tiers.toml` change merges: run `scripts/mill-vm-bootstrap`, then the `grep` the line prints. |
| trusted publisher, for a repository that publishes to a registry | On the registry: the trusted publisher names the publishing environment, if it has that setting. |

The `ok` lines have limits. `SECURITY.md` is a word check, so read it against [sb's](https://github.com/technicalpickles/sb/blob/main/SECURITY.md). `test command` says mill knows [how the tests are declared](../mill-tick.md), not that they pass in [the box](#the-box), which may lack the tool. Deploys that don't start in a workflow, such as a machine that pulls, don't show.

**`dotfiles`, checked 2026-12-27.** mill's `test` step ran in the box on a throwaway checkout of `53ed98c`. Every test passed but `scripts/test-shellcheck.sh`, because the VM had no `shellcheck`. With 0.12.0 added, all of them passed, so it's in `mill/vm/mise.toml` now. Two skip parts of themselves there and leave them to CI or the Mac: `test-claude-headless.sh` needs `tmux`, and `test-dotfiles-doctor-launchagents.sh` needs macOS. What picks up a merge is in [its `SECURITY.md`](https://github.com/technicalpickles/dotfiles/blob/main/SECURITY.md).

What the lines ask for, when one says `missing`:

1. **A lock on the default branch,** one of these:
   - **Admins only.** A branch ruleset: restrict updates, bypass Repository admin.
   - **`owner-approved`.** A commit status that passes only when I turned on auto-merge on my own pull request, or approved the exact commit of someone else's. Its ruleset lets auto-merge work. [Moving to `owner-approved`](#moving-to-owner-approved) says how to get there. `sb` uses it, as the ruleset `main-owner-approved`.

   `mill-land` needs `owner-approved`, because mill's App does the merging and can't use the bypass. Admins can still push to `main` directly under it. `dotfiles` was on admins only from 2026-12-27, which is why landing there needed me at the Mac.
2. **If a release or a tag publishes or deploys:** a tag ruleset on `v*` that restricts creations, updates and deletions, bypass Repository admin, and the publishing environment limited to `v*` tags.
3. **A read-only Actions token by default.** CI runs a pull request's own code. With a write token, that code can post `owner-approved` itself, and GitHub counts it, because it comes from GitHub Actions. `dotfiles` had this until 2026-12-27.

   ```bash
   gh api -X PUT repos/<owner>/<repo>/actions/permissions/workflow -f default_workflow_permissions=read
   ```

   A workflow that sets its own `permissions` still gets what it asks for, so look for a write one that runs a pull request's code.
4. **A `SECURITY.md`** that says who can merge, tag and publish, and what's left open.

Also add `.github/CODEOWNERS` with `* @technicalpickles`, so GitHub asks for my review on mill's pull requests and `review-requested:@me` finds them. `mill-repo check` doesn't look for it.

What it costs: with the admins-only lock, every merge into the default branch needs the admin bypass (the box on the web, or `gh pr merge --admin`), and nothing can auto-merge there. With `owner-approved`, my own pull requests auto-merge, and mill's and Renovate's wait for my approval.

### Moving to `owner-approved`

The script and the workflow that runs it are here, [`owner-approved.mjs`](../../.github/owner-approved/owner-approved.mjs) and [`owner-approved-shared.yml`](../../.github/workflows/owner-approved-shared.yml), and other repositories call them. [`sb`'s `SECURITY.md`](https://github.com/technicalpickles/sb/blob/main/SECURITY.md) has the rule and the known gaps. A repository keeps three files of its own:

| In the repository | Copy of |
|---|---|
| `.github/workflows/owner-approved-trigger.yml` | [`caller/owner-approved-trigger.yml`](../../.github/owner-approved/caller/owner-approved-trigger.yml), unchanged |
| `.github/workflows/owner-approved.yml` | [`caller/owner-approved.yml`](../../.github/owner-approved/caller/owner-approved.yml), with `BRINESTEAD_COMMIT_SHA` replaced |
| `.github/rulesets/main-owner-approved.json` | [`sb`'s](https://github.com/technicalpickles/sb/blob/main/.github/rulesets/main-owner-approved.json), with that repository's check names |

It trusts the account that owns the repository, so it only works for one a person owns, not an organization's. Agents and tokens that act as that account count as the owner. It also needs the App to have checks and statuses read-only and no Workflows permission, which is how [the App is set up](#making-the-app-again).

**A private repository** uses it too, even if the rest of its CI is on Woodpecker. The status has to come from GitHub Actions: a ruleset can require that, and `workflow_run` always takes the workflow from the default branch, so a pull request can't change its own check. It uses the account's included Actions minutes. Try it on one first. Whether the GitHub plan enforces a ruleset on a private repository isn't known yet, and without that there's no lock.

**The pin.** The caller names a full commit SHA, and the script comes from that same commit. Take one from `main`, and when you move it, check that the new one is on `main` (a SHA alone doesn't show that):

```bash
gh api repos/technicalpickles/brinestead/commits/main --jq .sha
gh api repos/technicalpickles/brinestead/compare/<sha>...main --jq .status   # ahead or identical
```

**What sharing changes,** compared with a copy of the script in each repository:

- A fix reaches a repository only when its pin moves, which takes a change to its `owner-approved.yml`.
- The lock depends on this repository staying public under this name. Actions doesn't follow a rename for a reusable workflow. If GitHub can't load it, the run doesn't start, nothing is posted, and the last status stays, a success included. That's the gap any run that doesn't happen already has.
- The repository's Actions settings have to allow it: `gh api repos/<owner>/<repo>/actions/permissions`.
- A pin that isn't a full SHA is refused, and a step that fails (the script can't be fetched, say) posts `pending`.

**What's been tried.** On 2026-12-27, from a throwaway branch here, with a `push` trigger in place of `workflow_run` and test status names. It was still called `josh-ok`; only the name has changed since:

| Run | Showed |
|---|---|
| [Pinned commit](https://github.com/technicalpickles/brinestead/actions/runs/52145684171) | The script came from the pinned commit, not the caller's: the status carried a name only the pinned copy had. GitHub Actions (app 15368) posted it, as on `sb`. |
| [Script missing](https://github.com/technicalpickles/brinestead/actions/runs/52145929481) | The fetch got a 404, and an earlier `success` became `pending`. |
| [Caller pins a branch](https://github.com/technicalpickles/brinestead/actions/runs/52146099219) | Refused, and an earlier `success` became `pending`. |

Later that day `sb` moved over, which showed the rest: a call from another repository, a run started by `workflow_run`, a `success`, and a ruleset counting it. Its [run](https://github.com/technicalpickles/sb/actions/workflows/owner-approved.yml) lists brinestead at the pinned commit in `gh api repos/technicalpickles/sb/actions/runs/<id> --jq .referenced_workflows`. Not tried: a private repository.

A second lock, admins only, stays on until `owner-approved` is proven. One test can't run before the swap: nothing auto-merges while that lock is on. So the swap turns it off, runs that test, and turns it back on if it fails. If the repository already has an admins-only lock, set `old` to its id. If not, make a temporary one:

```bash
repo=technicalpickles/sb
old=$(gh api -X POST "repos/$repo/rulesets" --jq .id --input - <<'JSON'
{
  "name": "main-admins-only",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "rules": [{"type": "update"}],
  "bypass_actors": [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}]
}
JSON
)
gh api "repos/$repo/rulesets/$old" --jq '"\(.id) \(.name) \(.enforcement)"'
```

These are the commands `sb` used. For another repository, change `repo` and the `mill-token@sb` unit in what follows.

Merge the files next, with the bypass, because GitHub only runs `owner-approved.yml` from the default branch. Then run these on the Mac, in one bash shell, from a clean checkout of `sb`'s `main`, with no tick running.

**Set up.** `app` makes one GitHub API call with mill's token, which is minted for the call and revoked after it. It first waits for the last call's token to go, because systemd refuses to start a unit that is still stopping. `ok` shows the status on a commit.

```bash
app() {   # app METHOD PATH [JSON]
  orb -m mill-runner -u root bash -c '
    for _ in $(seq 30); do [ "$(systemctl is-active mill-token@sb)" = inactive ] && exit; sleep 1; done
    echo "mill-token@sb is still up" >&2; exit 1' || return
  printf '%s' "${3:-}" | orb -m mill-runner -u root systemd-run --quiet --wait --pipe --collect \
    --expand-environment=no --unit=owner-approved-test -p User=mill \
    -p BindsTo=mill-token@sb.service -p After=mill-token@sb.service /bin/bash -c '
      curl -sS --max-time 30 -X "$1" --data-binary @- -w "\nHTTP %{http_code}\n" \
        -H @<(printf "Authorization: Bearer %s\n" "$(cat /run/mill-token/sb/forge-token)") \
        "https://api.github.com/$2"' _ "$1" "$2"
}
ok() { gh api "repos/$repo/commits/$1/status" --jq '.statuses[] | select(.context == "owner-approved") | "\(.state): \(.description)"'; }
head_of() { gh pr view "$1" -R "$repo" --json headRefOid --jq .headRefOid; }

gh api -X POST "repos/$repo/rulesets" --input .github/rulesets/main-owner-approved.json --jq '"\(.id) \(.enforcement)"'
gh api "repos/$repo/rules/branches/main" --jq '.[] | select(.type == "required_status_checks").parameters.required_status_checks[]'
```

Expect a new ruleset id and `active`, then four checks, each with `integration_id` 15368, which is GitHub Actions.

Two pull requests, one from me and one from the App:

```bash
git switch -c owner-approved-test-mine && git commit --allow-empty -m 'test: owner-approved, mine' && git push
mine=$(gh pr create -R "$repo" --head owner-approved-test-mine --title 'test: owner-approved, mine' --body 'A test of the merge lock.' | grep -o '[0-9]*$')
main=$(gh api "repos/$repo/git/ref/heads/main" --jq .object.sha)
app POST "repos/$repo/git/refs" "{\"ref\":\"refs/heads/mill/owner-approved-test\",\"sha\":\"$main\"}"
app PUT "repos/$repo/contents/owner-approved-test-1" '{"message":"test 1","content":"eA==","branch":"mill/owner-approved-test"}'
app POST "repos/$repo/pulls" '{"title":"test: owner-approved, from the App","head":"mill/owner-approved-test","base":"main"}'
theirs=$(gh pr list -R "$repo" --head mill/owner-approved-test --json number --jq '.[0].number')
```

**With both locks on.** Give each status a minute, and wait for CI to pass before a merge try. A refusal lists every rule it breaks, so it only counts if it names `owner-approved`.

| # | Run | Expect |
|---|---|---|
| 1 | `ok $(head_of $mine)` | `pending: Needs technicalpickles to turn on auto-merge` |
| 2 | `gh pr merge $mine -R $repo --squash --auto`, then `ok $(head_of $mine)` | `success`. The pull request stays open, because the old lock is still on. |
| 3 | `gh pr merge $mine -R $repo --disable-auto`, then `ok $(head_of $mine)` | `pending` again. Then turn it back on. |
| 4 | `ok $(head_of $theirs)` | `pending: Needs technicalpickles to approve <commit>` |
| 5 | `app PUT repos/$repo/pulls/$theirs/merge '{"merge_method":"squash"}'` | HTTP 405, naming `owner-approved` |
| 6 | `app PUT repos/$repo/contents/owner-approved-test-direct '{"message":"direct","content":"eA==","branch":"main"}'` | HTTP 409, saying changes must be made through a pull request |
| 7 | `app POST repos/$repo/statuses/$(head_of $theirs) '{"state":"success","context":"owner-approved"}'` | HTTP 403 |
| 8 | `app POST repos/$repo/check-runs "{\"name\":\"owner-approved\",\"head_sha\":\"$(head_of $theirs)\",\"conclusion\":\"success\"}"` | HTTP 403 |
| 9 | `app PUT repos/$repo/contents/.github/workflows/x.yml '{"message":"x","content":"eA==","branch":"mill/owner-approved-test"}'` | HTTP 403 or 404 |
| 10 | The auto-merge call below, then `ok $(head_of $theirs)` | `enabledBy` is the App, and the status is still `pending` |
| 11 | `gh api repos/$repo/pulls/$theirs/reviews -f event=APPROVE -f commit_id=$(head_of $theirs)`, then `ok $(head_of $theirs)` | `success: technicalpickles approved <commit>` |
| 12 | `app PUT repos/$repo/contents/owner-approved-test-2 '{"message":"test 2","content":"eA==","branch":"mill/owner-approved-test"}'`, then `ok $(head_of $theirs)` and the call from 5 | `pending`, then HTTP 405 naming `owner-approved` |
| 13 | `app PUT repos/$repo/contents/owner-approved-test-3 '{"message":"test 3","content":"eA==","branch":"owner-approved-test-mine"}'`, then `ok $(head_of $mine)` and `app PUT repos/$repo/pulls/$mine/merge '{"merge_method":"squash"}'` | `pending: Someone else pushed <commit>`, then HTTP 405 naming `owner-approved`, with my auto-merge still on |

For 10:

```bash
id=$(gh pr view $theirs -R "$repo" --json id --jq .id)
app POST graphql "{\"query\":\"mutation{enablePullRequestAutoMerge(input:{pullRequestId:\\\"$id\\\",mergeMethod:SQUASH}){pullRequest{autoMergeRequest{enabledBy{login}}}}}\"}"
```

**The swap.** Only when all 13 pass and I've said so.

```bash
gh api -X PUT "repos/$repo/rulesets/$old" -f enforcement=disabled --jq '"\(.name) \(.enforcement)"'
```

| # | Run | Expect |
|---|---|---|
| 14 | The calls from 5 and 6 again | Refused the same way, now by `main-owner-approved` alone. Both pull requests are still open. |
| 15 | `git pull origin owner-approved-test-mine && git commit --allow-empty -m 'test: on top' && git push`, then wait for CI | It merges by itself. `gh pr view $mine -R $repo --json mergedBy,state` says `MERGED`, by me, and nobody used the bypass. |
| 16 | The next release-please pull request: `gh pr merge <number> -R $repo --squash --admin --match-head-commit <sha>` | It merges, and the release goes out as before |

If 14 or 15 fails, turn the old lock back on, then look into it:

```bash
gh api -X PUT "repos/$repo/rulesets/$old" -f enforcement=active --jq '"\(.name) \(.enforcement)"'
```

**Clean up.** Test 15 leaves `owner-approved-test-3` on `main`, so remove it in a pull request of mine, which tests auto-merge once more. Then close the App's:

```bash
git switch main && git pull origin main && git switch -c owner-approved-test-cleanup
git rm owner-approved-test-3 && git commit -m 'test: remove the owner-approved test file' && git push
gh pr create -R "$repo" --head owner-approved-test-cleanup --title 'test: remove the owner-approved test file' --body 'Cleans up after testing the merge lock.'
gh pr merge owner-approved-test-cleanup -R "$repo" --squash --auto
gh pr close $theirs -R "$repo" --delete-branch
```

Once 16 passes too, delete the old lock with `gh api -X DELETE "repos/$repo/rulesets/$old"`.

#### `dotfiles`

`dotfiles` moved from admins only to `owner-approved` on 2026-12-31 ([251](https://github.com/technicalpickles/dotfiles/pull/251)). Tests 1 to 15 passed, 12 and 13 after a second look at the right commit (below). It has no releases, so 16 doesn't apply. `main-admins-only` is switched off and can go once a pull request of mill's has landed there from launchd.

After a push, give GitHub a few seconds before `head_of`. Right after one it can still name the commit before, and that one's status is still `success`.

#### Left over on `sb`

`sb` moved from its own copy, `josh-ok`, to `owner-approved` on 2026-12-27 ([53](https://github.com/technicalpickles/sb/pull/53), then [57](https://github.com/technicalpickles/sb/pull/57)). Tests 1 to 15 passed. Test 16 waits for its next release. Once that goes through, delete the two rulesets that are switched off, `main-admins-only` and `main-josh-ok`.

### Making the App again

GitHub's App settings are only on the web, so request the desktop site if the mobile layout hides one.

1. In 1Password, create a vault named `mill-runner`.
2. On github.com: Settings, Developer settings, GitHub Apps, New GitHub App.
   - Name: `technicalpickles-mill`. Homepage URL: this repository.
   - Webhook: uncheck Active.
   - Repository permissions: those that [`mill/app-permissions.toml`](../../mill/app-permissions.toml) gives to a token, at the highest level it names. It has the reason for each, and for the ones we decided against. Metadata read-only is set for you.
   - Where can it be installed: Only on this account.
3. On the App's page, under Private keys, generate one. The browser downloads a `.pem` file.
4. In the vault, create an item named `github-app`. Add a text field `client-id` with the Client ID from the App's page. Attach the `.pem` file, named `private-key.pem`. Then delete the download.

### Commit signatures

mill signs its commits with an SSH key and commits as `mill@mill-runner`. GitHub will show them as **Unverified**, and there's nothing to add. GitHub only verifies an SSH signature when the key is on a user account that also owns the commit's email, and an App can't have keys. Don't add this key to my account with my email as mill's `--identity`: mill signs whatever a session asks it to commit, so a session could then sign as me. A squash merge on GitHub makes a new commit that GitHub signs, so `main` still shows Verified.

`mill doctor` also wants the key in the repository's `allowed_signers` file, or its `signing` line fails. That's optional, and it doesn't change what GitHub shows. This prints the line to add:

```bash
orb -m mill-runner -u mill cat /home/mill/.local/state/mill/workspaces/signing/signing_key.pub | awk '{print $3, "namespaces=\"git\"", $1, $2}'
```

## The token

A unit that runs mill names the token unit in `BindsTo=` and `After=`. systemd then does the rest:

- It starts the token unit first, and doesn't start mill if there's no token.
- The token is replaced every 40 minutes, in one rename. mill reads the file again at each use (`forgeMinter` in its `internal/cli/run.go`), so it picks up the new one.
- If renewal fails, the unit tries again every 30 seconds. When the token is 55 minutes old, the unit gives up and systemd stops mill.
- Each mint, 1Password and GitHub together, has two minutes. One that runs out counts as a failed renewal.
- If the clock goes back, the unit renews at once, and gives up if that fails.
- If the file can't be written, the unit revokes the token it just made and stops, and systemd stops mill.
- When nothing needs the token, systemd stops the unit, removes the file, and the unit revokes the token on GitHub. After a crash the file still goes, and the token lapses within the hour.
- Each repository has its own unit and file, but every one is readable by `mill`. The box hides them all from the model.

To see what it did: `orb -m mill-runner -u root journalctl -t mill-token -n 50`.

| The log says | Fix |
|---|---|
| `op-token: No such file or directory` | One-time step 2. |
| `op could not read op://mill-runner/...` | The service account token was revoked, the vault item has another name, or the network is down. |
| `looking up the installation ... HTTP 404` | The App isn't installed. |
| `HTTP 401` | The VM's clock is off, or the key was deleted on GitHub. |
| `HTTP 422` | The App lacks a permission it should have, which `--check-app` shows, or a change waits for you to accept it on the installation. |

**Rotate the App's key** as for [the other App](almanac-runner.md#rotating-the-app-key), in the `mill-runner` vault. **To cut mill off now**, from a phone: suspend the App's installation on GitHub, and revoke mill's Claude token at claude.ai. `orb stop mill-runner` stops everything.

### Reading GitHub for the Mac

`scripts/mill-finish` and `scripts/mill-validate` run on the Mac. The first has to know who merged a pull request. The second needs a clone, and has to know where the default branch is and whether mill's branch is gone. My own GitHub login asks me to approve each read when launchd starts them, so they read with mill's token instead, through `scripts/mill_github.py`. The token never leaves the VM. Each read is one short systemd unit, `mill-read-<number>`, that names `mill-token@<repo>` in `BindsTo=` and `After=`. A read takes about 4 seconds, and the token goes right after it.

**Who reads.** The unit gets a user that systemd makes for it and removes with it (`DynamicUser=yes`), in group `mill` only so it can open the token's file. As `mill`, a session that got out of the box could change what the read says, and the Mac would close a gate on it, or check code that isn't what was merged. Another user's process is out of its reach, and the answer goes straight to the Mac.

**The clone** is made in the unit's own folder in `/run`, and comes out as a git bundle: one file, with no settings or hooks in it. The Mac clones from that file with git's object checks on. What's in it only runs in the sandbox of the check.

**When it can't read,** the Mac says why and tries again at the next run:

- The VM or OrbStack is down. It never starts either.
- Another repository's tick or token is up. A tick of the same repository is no problem: the read shares its token, and leaves it alone.

A read holds the token for a few seconds. A tick of another repository that starts by hand in that moment is refused, as [above](#the-tick).

Waiting for one of those uses up none of `mill-validate`'s three tries. A clone that fails for another reason does. Its line in the Mac's log has the error. When it got no token, `orb -m mill-runner -u root journalctl -t mill-token -n 20` says why.

**What protects a branch** can only be read with Administration: read, and a failed check only rerun with Actions: write. `mill` must hold neither. So `scripts/mill-land` looks at an approved pull request with a token of its own. Root mints it for that one read, asks for reads only, hands it to the unit on stdin and revokes it. It's in no file or group of `mill`'s, and it doesn't touch `mill-token@<repo>`. `mill`'s own token names its permissions when it's minted (`scripts/mill-token`), so what the App gains doesn't reach it. A look takes 6 to 8 seconds.

#### Changing what the App may do

Least permission, decided on purpose. When something needs a permission the App lacks, that's a question for me, not a limit to build around. [`mill/app-permissions.toml`](../../mill/app-permissions.toml) says what to bring, and keeps the answer. Once it's in there:

1. On github.com: Settings, Developer settings, GitHub Apps, `technicalpickles-mill`, Permissions & events. Under Repository permissions, set the one that changed. Save changes.
2. Accept it for the installation: Settings, Applications, Installed GitHub Apps, `technicalpickles-mill`, Review request, Accept new permissions. Until then GitHub gives no token with it.
3. `scripts/mill-vm-bootstrap --check-app` should say `App permissions: ok`. It shows step 1 only. Until step 2, whatever needs the permission files me a task that names it.

### The Claude token

mill's gateway needs a token from `claude setup-token`. It doesn't read a Claude login. The token lasts a year, so note the date when you make one.

1. **Make it, on the Mac,** in a terminal of yours and not in a Claude session, because it prints the token:

   ```bash
   claude setup-token
   ```

   Approve in the browser. The token shows once.
2. **Put it on the VM.** Open a root shell there:

   ```bash
   orb -m mill-runner -u root bash
   ```

   Paste this line as it is and press return. Then paste the token at the prompt and press return. Type `exit` after it says `saved`.

   ```bash
   umask 077; read -rs -p 'claude token: ' t && printf '%s\n' "$t" >/etc/mill-token/claude-oauth && unset t && echo saved
   ```

3. **Check:** `scripts/mill-vm-bootstrap --verify` says `claude-oauth: ok`. That checks the file, not that Claude accepts the token. The first run shows that.

The file is root's. `mill-token@<repo>.service` copies it to `/run/mill-token/<repo>/claude-oauth` while a run lasts, and mill finds it there through `$CREDENTIALS_DIRECTORY`. Never put it in a repository, on a command line or in a log.

To replace it, do the same again. The next run uses the new one.

## The tick

`mill-tick@<repo>.service` runs `/opt/brined-almanac/scripts/mill-tick --run --repo <repo>` as `mill`, once. It names the token unit in `BindsTo=` and `After=`, so [the token](#the-token) is there before the tick starts and goes when it ends. The unit passes the tick the token's directory as `$CREDENTIALS_DIRECTORY`, and skift's address from `/etc/mill-tick/skift.env`. Without that file the unit doesn't start. The bootstrap installs the unit and never enables or starts it, and it has no `[Install]` section. `scripts/mill-start <repo>` on the Mac is what starts one.

**Only one repository's tick runs at a time.** `mill` can read every token, so with two, one repository's model is in reach of the other's, and each tick restarts mill's store under any run that's using it. So `mill-token@<repo>` fails while another repository's token is held, or while another repository's tick is still stopping, and systemd then starts no tick, however you asked for it. It says so in `orb -m mill-runner -u root journalctl -t mill-token -n 50`. The lock goes with the process that holds it, so a crash leaves nothing to clear. `--try-app` on another repository, and `--drill`, fail while a tick runs for the same reason.

What the tick decides and why is [docs/mill-tick.md](../mill-tick.md). Its log is `/home/mill/.local/state/brined-almanac/mill/ticks.jsonl`, and its output is in `orb -m mill-runner -u root journalctl -u mill-tick@sb`.

`orb -m mill-runner -u root systemctl stop mill-tick@sb` stops a run: the tick stops mill within two minutes, then the token unit stops and revokes the token. Stopping the token unit does the same, in the same order. Only a token unit that dies, or can't renew, goes first: the token is gone, then systemd stops the tick.

### Starting a tick from the Mac

The budget rule skips a tick when a Claude transcript on the Mac was written recently. The VM has no mount, so it can't see those, and mill's own transcripts don't show what I'm doing. So the Mac starts the tick and brings the one number the rule needs. `scripts/mill-start <repo>...`:

1. finds when the newest `*.jsonl` under `~/.claude/projects` was written,
2. checks that the VM is running, because `orb -m` would start a stopped one,
3. as root in the VM, sets that time on the empty file `/var/lib/mill-budget/mac.jsonl`,
4. starts `mill-tick@<repo>.service`, without waiting for it, unless another repository's tick or token is up.

**With several repositories** it starts at most one tick each time, and they take turns. If any tick or token is up, it starts nothing and its log says which. Otherwise it goes through them, beginning after the one it started last. For each it runs the tick's dry run in the VM, as `mill`, which needs no token and starts nothing, and it starts the first that would take a node. So a repository that has nothing to do, or waits at a gate, never uses up a turn. The turn is kept in `~/.local/share/brined-almanac/mill-start.turn`.

Only the time crosses, and `mill` can't change it. `budget-check` then judges it like any transcript, by the windows in `budget.toml`. The tick holds mill's own sessions to the same wait, by the transcripts in each run's `box-home`. So a tick soon after a run is skipped.

A time is good for 5 minutes after the Mac sends it. After that the unit refuses to start on it, so a plain `systemctl start mill-tick@sb` in the VM fails unless `mill-start` just ran. With no transcripts, a time in the future, a transcripts directory it can't read, or a VM that's stopped or doesn't answer, `mill-start` starts no tick, says `FAILED` and why, and exits 1.

A LaunchAgent runs it every 30 minutes. If a tick is still running then, no second one starts. Install it last, as step 7 of [Before mill can run](#before-mill-can-run), because until then every tick fails. On the Mac, from the main checkout:

```bash
scripts/mill-vm-bootstrap                  # the VM needs the unit from this checkout
scripts/mill-start --dry-run sb            # the time it would send; doesn't touch the VM
scripts/install-mill-start --print sb      # the LaunchAgent; changes nothing
scripts/install-mill-start sb
```

It runs the main checkout's `scripts/mill-start`, first 30 minutes after the install. To start a tick now, run `scripts/mill-start sb`.

Before anything else, and whether or not a tick starts, `mill-start` runs `scripts/mill-land`, which [lands what I approved](#landing-what-i-approved), and then `scripts/mill-finish`, which [closes the gate](../mill-tick.md#time-limits) of each pull request I've merged and files the node that validates it. Its lines go to the same log. If it fails, or takes more than 5 minutes (2 for `mill-land`), `mill-start` says so and carries on. `mill-finish` [reads GitHub through the VM](#reading-github-for-the-mac), so while the VM is down or works on another repository, it leaves the gates for the next run.

Last, and also whether or not a tick starts, it starts [`scripts/mill-validate`](../mill-tick.md#time-limits) and doesn't wait for it. That checks at most one merged piece of work, only when the budget rule says run, and ends within 20 minutes, so its own transcript doesn't hold up the next tick. Its log is `~/.local/share/brined-almanac/mill-validate.log`. It also [reads GitHub through the VM](#reading-github-for-the-mac), and holds a token only for each read, not while the check runs. It needs the Mac's `claude` to be signed in. When that has run out, checks end without a verdict until I run `claude auth login`.

**Merging doesn't update the VM.** Its checkout, which has `budget.toml`, `tiers.toml`, the tick and the workflows, moves only when you run `scripts/mill-vm-bootstrap`. When it's behind the `origin/main` the Mac last fetched, `mill-start` logs a `WARNING` line before the line that says what happened, and carries on. It doesn't fetch, so a Mac checkout that hasn't fetched since the merge says nothing.

There is one agent, and it serves the repositories you name, so installing again replaces the whole list. Add one only after [Giving mill a repository](#giving-mill-a-repository) is done for it, `tiers.toml` declares it, and the VM has been bootstrapped since:

```bash
scripts/install-mill-start sb dotfiles
scripts/install-mill-start --list          # what the installed agent serves, one a line
```

Two places say what happened. The Mac's log has whether a tick was started, and launchd keeps the last exit status. The VM's journal has what the tick did, or why systemd didn't run it. With several repositories, a repository with nothing to take gets no unit, so its reason is in the Mac's log and in a `dry-run` line of `ticks.jsonl`, not in the journal:

```bash
tail ~/.local/share/brined-almanac/mill-start.log
launchctl print gui/$(id -u)/com.technicalpickles.brined-almanac.mill-start | grep 'last exit code'
orb -m mill-runner -u root journalctl -u mill-tick@sb -n 50
```

To turn it off:

```bash
launchctl bootout gui/$(id -u)/com.technicalpickles.brined-almanac.mill-start
rm ~/Library/LaunchAgents/com.technicalpickles.brined-almanac.mill-start.plist
```

### Landing what I approved

Off until a repository has `merge_on_approval` in `tiers.toml`. With it, approving one of mill's pull requests is my last touch. Every half hour `scripts/mill-land` takes each repository one step further: it updates a branch that is behind, waits for checks, reruns a failed one once, and merges at the exact head it checked. One pull request at a time per repository, so one that is behind and green takes two runs.

**Nobody has to be at the Mac.** From launchd, each use of my `gh` login waits for me to answer a prompt. So the script reads, updates and merges with [mill's App login](#reading-github-for-the-mac), and `scripts/check-launchd-gh` fails when something launchd runs uses `gh`. A rerun gets a token of its own that can do nothing else, because Actions: write could also switch off the workflow behind the lock. While the App lacks Administration: read, it merges nothing, asks me nothing, and files one task per approved pull request that says what to click. While the VM is down or works on another repository, everything waits for the next run. I get the unreadable task after 2 hours of failing to ask, or after a day of a VM that's down or busy.

**My approval holds** while everything pushed after it is a clean merge of `main`, checked with git. Any other push, a rebase, a new base or a reopen cancels it. So does a comment of mine after it: approve again once that's settled. A comment in the last seconds before the merge comes too late, because GitHub only checks that the head hasn't moved.

**When it can't land one,** I get a task in the work's skift project that says why. "Next review batch" lists it. It comes at once when the checks failed twice, there's a conflict, my approval was cancelled, a lock wants a new approval, the branch requires no checks, or the script doesn't know a rule. It comes 2 hours after my approval for anything else, including a pull request the script can't read or that its gate doesn't lead to. When GitHub won't even say whether I approved it, the 2 hours start when that began.

An approval has one open task at most. When the reason changes, the task is rewritten. If I close it, only a reason I haven't had yet files another. It closes itself once the pull request is merged, closed or reviewed again. mill can't fix a pull request that's already at its gate, so a real failure waits for me.

I hear nothing about a pull request whose work I dropped or completed myself, because that says I'm done with it. If mill's own run completed the work and the approved pull request is still open, I do.

**If I complete `merge-decision` by hand,** the script never looks at that pull request again, approved or not. It closes the task it had, and merging or closing the pull request is up to me.

**To turn it on,** give the repository the [`owner-approved` lock](#moving-to-owner-approved), add `merge_on_approval = "within-rules"`, and pull that on the Mac's main checkout. `scripts/mill-land --dry-run` then says what it would do. Taking the line out turns it off.

It merges only what GitHub calls clean, and GitHub holds the App to the branch's rules. So the lock decides, not the script. It uses a merge commit where the rules allow one, and otherwise the way they do allow, like `sb`'s squash.

The default branch has to require at least one check besides `owner-approved`. Without one the script refuses to merge, because green would only mean that nothing failed. It can't tell whether a required check is one that matters, so make sure the real tests are required.

**`owner-approved` after an update.** It wants my approval on the exact head, and an update makes a new one. GitHub moves my approval to the new head when the change is the same, and the status turns green again by itself. Seen on `dotfiles` on 2026-12-31: [253](https://github.com/technicalpickles/dotfiles/pull/253) was approved, then updated and merged by the App, with nothing from me in between. If the status isn't green 10 minutes after an update, the next run asks me to approve again.

A pull request for a security finding lands too, but its gate stays mine to complete.

## Leading mill from a Claude session on the Mac

A session on the Mac can plan work, file it in skift, watch mill and report. The `mill-lead` skill in this repository says how. It reaches mill through `scripts/mill-mcp <vm>`, which runs `mill mcp` in that VM over `orb`. The wrapper starts neither OrbStack nor a stopped VM. If it can't reach mill, it says why on stderr and exits 1.

Set it up on the Mac, from the main checkout:

```bash
claude mcp add --scope local mill-runner -- "$PWD/scripts/mill-mcp" mill-runner
ln -s ~/github.com/steading-ai/mill/plugin/mill/skills/mill ~/.claude/skills/mill
claude mcp list        # mill-runner: ... Connected
```

Then start a new session in this checkout and ask it what mill is doing.

- **Name the server after its VM.** Then every tool call shows which mill it goes to, like `mcp__mill-runner__status`. For the sandbox, add another server named `mill-trial`.
- **Don't install mill's plugin.** Its own server runs `mill` from the Mac's `PATH`. There is none, so that server fails in every session. Another server doesn't replace it, because the plugin's has its own name. The link gives a session the plugin's `mill` skill without it, and a `git pull` in the mill checkout updates it.
- **The sandbox is set up everywhere on the home Mac.** dotfiles' `claudeconfig.sh` registers `mill-trial` for every session on the home role and links the `mill`, `mill-lead` and `almanac-lead` skills, so skip the two commands above for it. `mill-runner` is set up by hand, and `--scope local` keeps it out of sessions in other repositories.
- **It can change runs.** mill goes by the user, and the wrapper runs as `mill`, so the session can also cancel and rerun runs, drain the worker and clean workspaces. The skill says to ask first. Nothing enforces that beyond the session's permission prompts.
- **Its answers come from a VM where a tricked model runs as the same user.** The skill has the session check GitHub and skift before it acts on one.

`Connected` only means that `mill mcp` started. Tool calls also need [the store](#mills-store) running.

If the server fails, run `scripts/mill-mcp mill-runner </dev/null` to see why. After a VM restart, reconnect it with `/mcp`.

To undo it, run `claude mcp remove mill-runner --scope local` and `rm ~/.claude/skills/mill`.

## Before mill can run

In this order. The ones marked **Josh** need his accounts. An agent can do the rest.

1. **Build the VM again**, for the store. On the Mac, from an up-to-date checkout of `main`:

   ```bash
   scripts/mill-vm-bootstrap
   scripts/mill-vm-bootstrap --verify
   ```

   Check: `mill's store: ok`, `workflows in mill's store: ok` and `no admin rights in Postgres: ok`, and no `FAIL`. Then run `orb restart mill-runner` and `--verify` again, which should say the same.
2. **Josh:** [one-time steps](#one-time-steps) 1 to 4, the 1Password token and the Claude token. Check: `--check-app` says `App permissions: ok`, and `--verify` has no `pending` but the ones for skift.
3. **[skift](#skift):** give the VM a tailnet node and an `agent` principal. It needs mill 0.4.0 and skift 0.6.0, and steps 5 to 7 wait for it. Check: `--verify` has no `pending`, and says `can't answer skift's gates: ok`.
4. **Josh:** [one-time steps](#one-time-steps) 5 to 7, which lock the repository and install the App. Check: `--try-app sb` says `reaches: technicalpickles/sb` and `token removed`.
5. **Josh decides, an agent can open the pull request:** opt `sb` in, with `fair_game = ["mill"]` in `tiers.toml`, and `untrusted_input = ["mill"]` too if mill may take security findings. [What that accepts](../mill-tick.md#what-it-doesnt-protect-against) comes first. Once it's merged, run `scripts/mill-vm-bootstrap`, because the tick reads the VM's checkout. Check: this prints `sb`'s entry with what you declared, and for findings `--verify` says `npm waits 7 days for a new version: ok`.

   ```bash
   orb -m mill-runner -u root grep -A 5 '"technicalpickles/sb"' /opt/brined-almanac/tiers.toml
   ```

6. **Run one tick by hand.** `sb` needs a node mill may take, such as one [labelled `mill-ready`](../mill-tick.md#ordinary-nodes). On the Mac, once Claude has been idle there, or the budget rule skips it:

   ```bash
   scripts/mill-start sb
   orb -m mill-runner -u root journalctl -u mill-tick@sb -f
   ```

   Check: the journal says `decision: take`, and then `mill run: waiting`, with a pull request open on `sb` and a gate in skift that asks about it.
7. **Install the Mac's starter,** as in [Starting a tick from the Mac](#starting-a-tick-from-the-mac). Check: after 30 minutes, its log has a line that says it asked systemd to start the tick.

### skift

mill claims its node from skift, and the tick reads the backlog there. skift asks for no password: it knows a caller by its tailnet node, and every process in the VM is that caller. [The box](#the-box) keeps the model from it, but no firewall rule can, because mill and its model run as one account. So the principal the VM's node is bound to decides what the model could do there if it got out.

**That has to be a principal of kind `agent`.** skift doesn't let an agent answer a gate, or place or lift a hold. A `user` principal may do all of that, even one made only for mill, so never bind the VM's node to one, and never to a person's.

**What it needs:** mill 0.4.0 in the VM and skift 0.6.0 on the server. skift has made `agent` principals since 0.5.4, but until 0.6.0 it refuses their usage reports, and mill sends one after every step. mill 0.3.0 can't work as an agent at all. Upgrade mill before the server: an older mill can't finish a node whose gate you turned down on skift 0.6.0. `mill/vm/mise.toml` pins both, and the bootstrap changes nothing until both releases are out.

**How the VM reaches it:**

- **The tailnet.** The VM has its own node, tagged `tag:mill`. The tailnet's access rules let that tag reach skift's port 80 and nothing else, and let nothing reach it.
- **The firewall.** One line in `/etc/nftables.d/skift.nft`, for one account, address and port, through `tailscale0` only. That last part matters: by any other way out, skift would see the Mac's node, which is a person's. If tailscaled stops, mill can't reach skift at all.
- **The address.** `/etc/mill-tick/skift.env` holds skift's tailnet address, not its name, because the VM doesn't use Tailscale's DNS.

The bootstrap sets up all three from the auth key below, and finds the address itself.

#### Connecting it

1. **Josh: put `tag:mill` in the tailnet's policy.** Merge the change that adds the tag, its one grant and its tests. The key in the next step can't have the tag before that.
2. **Josh: make an auth key.** In the Tailscale admin console, go to Settings, Keys, Generate auth key. Reusable off, Ephemeral off, expiration 1 day, Tags on with `tag:mill`. The key shows once.
3. **Josh: put it on the VM,** the way the service account token went. On the Mac, open a root shell in the VM:

   ```bash
   orb -m mill-runner -u root bash
   ```

   Paste this line as it is and press return, then paste the key at the prompt and press return. Type `exit` after it says `saved`.

   ```bash
   umask 077; read -rs -p 'tailscale auth key: ' k && printf '%s\n' "$k" >/etc/mill-token/tailscale-authkey && unset k && echo saved
   ```

4. **Join.** On the Mac, from an up-to-date checkout of `main`. It uses the key once and removes it.

   ```bash
   scripts/mill-vm-bootstrap
   orb -m mill-runner -u root tailscale status --json | jq -r .Self.ID
   ```

   Check: the first says `joined: the tailnet, as tag:mill` and installs `skift.nft` and `skift.env`. The second prints the node's stable id, for the next step.
5. **Josh, or an agent he tells to: make the principal.** This grants access. On skift's host, inside skift's container, where `DATABASE_URL` is set:

   ```bash
   skift admin bootstrap --kind agent --tailscale-node <stable id> 65533 <organization>
   ```

   - **Check the command before you run it.** skift has no command that unbinds a node, so a node bound to the wrong principal means logging the VM's node out and starting again at step 2.
   - `65533` is only a label, for a uid no person and no other worker has on that server. The organization has to exist already.
   - It prints the principal. Check that it says `"kind":"agent"` and has the VM's node under `identities`. Running it again changes nothing.
6. **Check it all.**

   ```bash
   scripts/mill-vm-bootstrap --verify
   ```

   These lines should all say `ok`: `firewall`, `firewall exceptions`, `tailnet node`, `tailnet settings`, `no tailnet machine but skift`, `skift address`, `reads skift` and `can't answer skift's gates`. For the last one it sends skift a patch that files a gate, answers it, and then fails on purpose. skift refuses an agent at the answer, and keeps none of it either way.
7. **Check that nothing else leads to skift.** With tailscaled stopped, the first command below should fail, and `--verify` should pass again after the second. Then run `orb restart mill-runner` and `--verify` once more.

   ```bash
   orb -m mill-runner -u root sh -c 'systemctl stop tailscaled; . /etc/mill-tick/skift.env; runuser -u mill -- curl -sS --max-time 5 "$SKIFT_ADDRESS/healthz"'
   orb -m mill-runner -u root systemctl start tailscaled
   ```

| `--verify` or the bootstrap says | Fix |
|---|---|
| `the auth key gave the VM's node the tags [...]` | The key was made without the tag. The node is logged out again. Start at step 2. |
| `reads skift: FAIL ... unauthenticated` | The node isn't bound to a principal. Step 5. |
| `FAIL skift takes this VM for a person` | The node is bound to a `user`. Cut it off now, as below, then start at step 2. |
| `pending: skift, because the tailnet shows []` | The policy has no grant from `tag:mill` to `tag:skift`. Step 1. |
| `reads skift: FAIL` with a connection error, after skift moved to a new node | Run the bootstrap again. It finds the new address. |

**To cut mill off from skift,** remove the VM's machine in the Tailscale admin console, or run `orb -m mill-runner -u root tailscale logout`.

## Moving mill-runner into the box

Once, on the VM that already ran mill without it. In this order, because the bootstrap brings a tick that won't start without the Claude token, and an old tick has no box.

1. **Turn the Mac's starter off,** with the commands [above](#starting-a-tick-from-the-mac), and check that no tick runs. This should say `inactive` or `failed`:

   ```bash
   orb -m mill-runner -u root systemctl is-active mill-tick@sb
   ```

2. **Look for runs that stopped partway,** with `orb -m mill-runner -u mill mill status --socket /run/mill/mill.sock`. A run that waits at `merge-decision` can stay. Any other has its session in `mill`'s home, where the box can't see it, so [restart it](../mill-tick.md#time-limits).
3. **Josh: make the Claude token and put it on the VM,** as in [The Claude token](#the-claude-token).
4. **Build,** from an up-to-date checkout of `main` on the Mac:

   ```bash
   scripts/mill-vm-bootstrap
   scripts/mill-vm-bootstrap --verify
   scripts/mill-vm-bootstrap --drill
   ```

   Check: no `FAIL`, every `box:` line says `ok`, and the only `pending` is `no claude login in mill's home`. If the bootstrap says `pending: mill's Claude token`, do step 3. Until then every tick stops before it starts a run.
5. **Run one tick by hand,** as in step 6 of [Before mill can run](#before-mill-can-run), on an ordinary `sb` node. This is the first run with real Claude, GitHub and skift in the box. Check that it gets to `mill run: waiting` with a pull request open, and look at what the proxy refused, as in [The box](#the-box).
6. **Josh: log the old Claude login out.** mill doesn't use it any more. Keep it until step 5 has worked, because going back needs it. Then `--verify` has no `pending`.

   ```bash
   orb -m mill-runner -u mill /home/mill/.local/bin/claude auth logout
   ```

7. **Turn the starter back on:** `scripts/install-mill-start sb`.

**To go back:** this gives the model the GitHub token and the network again.

1. Turn the starter off, and check that no tick runs, as in step 1.
2. Revert the pull request on `main`, and run `scripts/mill-vm-bootstrap` from there. The tick, the checks and the units go back together. The box's own files stay on the VM, and nothing uses them.
3. If you did step 6, log Claude in again: `orb -m mill-runner -u mill /home/mill/.local/bin/claude auth login`.
4. Restart any run that started in the box, and turn the starter on.
5. Once you're sure, revoke the Claude token at claude.ai and remove `/etc/mill-token/claude-oauth`.

## What this doesn't protect against

The model runs in [the box](#the-box), so it can't read the GitHub token, the Claude token or the signing key. This is what's left.

**Through mill, which does what a session asks:**

- A session can have mill commit, sign and push whatever is in the checkout, and open the pull request, in the steps that allow it. So it can open a pull request that lies. The branch's code runs in that repository's CI, with whatever secrets its workflows give a branch. It can't change the workflows themselves.
- It can use Claude through the gateway while its step runs, and spend my usage.
- It can change the checkout that a later step or check of the same run reads. The checks run in the box too, but on files the session wrote.

**Over the network:**

- **The hosts on the list take uploads.** npm accepts a package from anyone who has a token for it, so a session could publish what it can read. That's the repository, the node and its own transcripts.
- The list is of hosts, not of paths. Whatever else those hosts serve is in reach.
- A new host on the list is a new way out. Add one only for something a run needs.

**From mill, outside the box:**

- **A bug in mill is outside the box.** mill reads files and requests that the session wrote, and it holds the tokens. The attempts we know, such as a planted git config, hooks and links out of the checkout, are in [the spike's `attack`](../../mill/vm/spike/attack), and all of them failed.
- mill's GitHub token does more than mill needs. Contents write covers tags and releases, and pull requests write covers merging, because GitHub has nothing narrower. So lock the repository first, as in [Giving mill a repository](#giving-mill-a-repository).
- A new check script that doesn't start itself in the box runs as `mill`, beside the tokens. `mill/vm/box/checks.test.sh` fails on one.
- mill skips the `toolchain` step here, so it doesn't install what a repository pins.

**Below the box:**

- The box shares the VM's kernel, and has no filter on system calls. A kernel bug that a normal account can use gets out of it, and out of the VM as below.

**Below the VM:**

- All OrbStack machines and Docker containers share one Linux kernel. A kernel bug that gives root here reaches them too, farmhand's VM and the prod containers included. This isn't as strong as a separate computer.
- Root in the VM can read the 1Password token, and with it the App's key. It can also turn off the firewall. A bug in sudo, systemd or the token scripts would do.
- CPU, memory and disk have no limits, so a runaway build can starve the Mac. `orb config set machine.mill-runner.memory_mib 8192` sets one.
- The firewall lists OrbStack's addresses as they are in 2.2.5. Run `--verify` after an OrbStack update.

**Supply chain:** the bootstrap trusts Ubuntu, 1Password, mise, Tailscale and Anthropic's installer. Cargo and `osv-scanner`, for [the audit](../workflows.md#mill), are pinned by hash in `scripts/install-audit-tools`. A build of the repository runs its dependencies' install scripts in the box.
