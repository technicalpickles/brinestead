"""Use GitHub with mill's App login, from the Mac, without the token leaving the mill-runner VM.

Shared by scripts/mill-finish, scripts/mill-validate and scripts/mill-land. launchd starts all three, and there Josh's
own GitHub login asks him to approve each use. Not a command.

Each read is one short systemd unit in the VM. It's bound to mill-token@<repo>.service (mill/vm), so systemd mints the
token first, or shares the one a tick of the same repository holds, and revokes it once nothing needs it.

**Who reads.** Not user mill: another process of that user could change what the read says. Each unit gets a user of its
own that exists only while it runs (DynamicUser=), in group mill only to read the token's file. It uses root's git and
curl, no settings of mill's, and a private directory, and its output goes straight to orb. So only GitHub and root can
decide the answer. It's still data: check it before it's used.

**What it writes.** A pull request's merge, and an update of its branch from the base branch, each pinned to a commit.
They use the token mill holds, so they can do nothing that mill couldn't. What mill may not merge, the repository's own
lock has to refuse. And a rerun of failed checks, with a token of its own.

**A token of its own.** What mill must not be able to do takes a token it never holds: `admin_read` for what protects a
branch, and `rerun`. Root mints it for that one use, passes it to the unit on stdin, and revokes it. It's in no file or
group of mill's, so it doesn't matter to it which repository mill works on.

**When the App lacks a permission,** that's not a limit to work around. mill/app-permissions.toml has what was decided
and why, and says how to ask for more. The tokens here come from it.
"""

import base64
import importlib.machinery
import importlib.util
import json
import re
import sys
import tomllib
from pathlib import Path


def load(name):
    """Another script here as a module, so the rules they share can't disagree."""
    sys.dont_write_bytecode = True
    path = Path(__file__).resolve().with_name(name)
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


start = load("mill-start")
Stop = start.Stop

# How long one read may take in the VM. The token's mint is most of it, and may take two minutes when 1Password is slow.
SECONDS = 90
BUNDLE_SECONDS = 180
# On top of that: waiting for an earlier token to go before the read, and for this one after it.
WAITS = 45
# All that may reach the VM's shell, git or a URL there.
REPO = re.compile(r"[A-Za-z0-9-]+/(?=.{1,195}\Z)[a-z0-9_-]+(\.[a-z0-9_-]+)*")
WORD = re.compile(r"[A-Za-z0-9_./][A-Za-z0-9_./?=&:-]*")
PERMISSIONS = Path(__file__).resolve().parent.parent / "mill/app-permissions.toml"
UNGRANTED = 76
# The last thing a read prints, once all of it worked. systemd-run can exit 0 when nothing ran.
DONE = b"\nmill-read: done\n"
END = b"\x1e"  # after each answer of `api`. JSON has no such byte

# Each of these is run by root in the VM, as `bash -s -- <owner> <repo> <seconds> <api|refs|bundle> <argument>...`.
TOOLS = """\
set -euo pipefail
owner=$1 repo=$2 seconds=$3 what=$4
shift 4
unit=mill-read-$$

# Each argument is a path to GET, graphql:<base64url of the request>, commits:<branch>:<commit> or
# <PUT or POST>:<path>:<base64url of the body>, taken in order.
api() {
  local it
  for it; do
    # One that fails is one answer less, not all of them. curl then says 000.
    case $it in
      graphql:*) graphql "${it#*:}" ;;
      commits:*) commits "${it#*:}" ;;
      PUT:* | POST:*) send "${it%%:*}" "${it#*:}" ;;
      *) hub "https://api.github.com/$it" || true ;;
    esac
    printf '\\036'
  done
}
hub() {
  curl -q -sS --max-time 30 -w '\\n%{http_code}' -H @<(printf 'Authorization: Bearer %s\\n' "$(<"$TOKEN")") \\
    -H 'Accept: application/vnd.github+json' -H 'X-GitHub-Api-Version: 2022-11-28' "$@"
}
# GitHub works out whether an open pull request merges when it's asked, so ask again for a moment.
graphql() {
  local try answer
  for try in 1 2 3; do
    answer=$(tr '_-' '/+' <<<"$1" | base64 -d | hub --data-binary @- https://api.github.com/graphql) || true
    [[ $answer == *'"state":"OPEN"'* && $answer == *'"mergeable":"UNKNOWN"'* && $try != 3 ]] || break
    sleep 2
  done
  printf '%s' "$answer"
}
send() {
  tr '_-' '/+' <<<"${2#*:}" | base64 -d | hub -X "$1" --data-binary @- "https://api.github.com/${2%%:*}" || true
}
# A git bundle of `base`, that branch, and `head`, that commit, with all they come from.
commits() {
  local dir
  dir=$(mktemp -d "$RUNTIME_DIRECTORY/commits.XXXXXX")
  if git init --quiet --bare "$dir" \\
    && github -C "$dir" fetch --quiet --no-tags "$URL" "+refs/heads/${1%:*}:refs/heads/base" "+${1#*:}:refs/heads/head" \\
    && git -C "$dir" bundle create --quiet - base head | base64
  then printf '\\n200'; else printf '\\n000'; fi
}
# The token reaches git from a file, by a helper that git asks. It's on no command line.
github() {
  git -c credential.helper='!f() { [ "$1" != get ] || printf "username=x-access-token\\npassword=%s\\n" "$(cat "$TOKEN")"; }; f' "$@"
}
refs() { github ls-remote "$URL" "$@"; }
bundle() {
  github clone --quiet --bare --single-branch "$URL" "$RUNTIME_DIRECTORY/repo"
  git -C "$RUNTIME_DIRECTORY/repo" bundle create --quiet - HEAD --branches --tags
}

# in_unit <seconds> <the token's file> <what to run first> <systemd-run's options>...: $what, with $args.
in_unit() {
  local limit=$1 token_file=$2 first=$3 rc=0
  shift 3
  timeout "$limit" systemd-run --quiet --wait --pipe --collect --expand-environment=no --unit="$unit" \\
    --description="Read $repo on GitHub for the Mac" "$@" \\
    -p DynamicUser=yes -p CapabilityBoundingSet= -p NoNewPrivileges=yes \\
    -p RuntimeDirectory="$unit" -p RuntimeDirectoryMode=0700 -p RuntimeMaxSec="$limit" \\
    -E PATH=/usr/bin:/bin -E HOME="/run/$unit" -E TOKEN="$token_file" \\
    -E URL="https://github.com/$owner/$repo.git" \\
    -E GIT_CONFIG_GLOBAL=/dev/null -E GIT_CONFIG_NOSYSTEM=1 -E GIT_TERMINAL_PROMPT=0 \\
    /bin/bash --noprofile --norc -c "$(declare -f api hub graphql send commits github refs bundle)
      set -euo pipefail
      $first
      $what \\"\\$@\\"
      printf '\\nmill-read: done\\n'" _ "${args[@]}" || rc=$?
  if [ "$rc" = 124 ]; then
    systemctl stop "$unit" 2>/dev/null || true
    echo "it took more than $seconds seconds" >&2
  fi
  return "$rc"
}
args=("$@")
"""
READ = TOOLS + """\
token=mill-token@$repo.service tick=mill-tick@$repo.service
up() {
  systemctl list-units --plain --no-legend --state=activating,active,deactivating,reloading \\
    'mill-tick@*' 'mill-token@*' | awk '{print $1}'
}
# mill-token@ refuses a second repository. Say so, instead of a failed read.
if_free() {
  local units other
  units=$(up)
  other=$(grep -vxF -e "$tick" -e "$token" <<<"$units" || true)
  [ -z "$other" ] || { echo $other >&2; exit BUSY; }
}

if_free
# systemd refuses to start a unit that is still stopping.
for _ in $(seq 100); do [ "$(systemctl is-active "$token" || true)" = deactivating ] || break; sleep 0.2; done
rc=0
in_unit "$seconds" "/run/mill-token/$repo/forge-token" : \\
  -p BindsTo="$token" -p After="$token" -p SupplementaryGroups=mill </dev/null || rc=$?
# The token goes with the last unit that needs it. Until then it would keep another repository's tick from starting.
for _ in $(seq 100); do
  units=$(up)
  if ! grep -qxF "$token" <<<"$units" || grep -qxF "$tick" <<<"$units"; then break; fi
  sleep 0.2
done
# Another repository's token can have come up just before this one's.
if_free
exit "$rc"
""".replace("BUSY", str(start.BUSY))
WITH_ITS_OWN = TOOLS + """\
umask 077
token='' work=$(mktemp -d /run/mill-read.XXXXXX)
finish() {
  [ -z "$token" ] || printf 'Authorization: Bearer %s\\n' "$token" \\
    | curl -q -sS --fail -o /dev/null --max-time 5 -X DELETE -H @- https://api.github.com/installation/token \\
    || echo "could not revoke a token; it lapses by itself within the hour" >&2
  rm -rf "$work"
}
trap finish EXIT
op_token=$(</etc/mill-token/op-token)
# When it fails, its errors say why and hold no token. This script comes on stdin, so nothing here may read that.
token=$(HOME=$work OP_SERVICE_ACCOUNT_TOKEN=$op_token timeout "$seconds" /usr/local/lib/mill-token/github-app-token \\
  --vault mill-runner --permissions PERMISSIONS "$repo" 2>"$work/err" </dev/null) || {
  cat "$work/err" >&2
  ! grep -qF 'permissions requested are not granted' "$work/err" || exit UNGRANTED
  exit 1
}
left=$((seconds - SECONDS))
[ "$left" -gt 0 ] || { echo "it took more than $seconds seconds to get a token" >&2; exit 1; }
rc=0
printf '%s\\n' "$token" | in_unit "$left" "/run/$unit/token" 'umask 077; cat >"$TOKEN"' || rc=$?
exit "$rc"
""".replace("UNGRANTED", str(UNGRANTED))


class Later(Exception):
    """Nothing is wrong, and it can't be read now: the VM is down, or works on another repository."""


class NotGranted(Stop):
    """mill's App lacks a permission that mill/app-permissions.toml says it gets. Only Josh can change that, on GitHub."""


class Refused(Stop):
    """GitHub answered with a status that isn't success."""
    def __init__(self, path, status, message):
        super().__init__(f"GitHub answered {path} with HTTP {status}{message and f': {message}'}")
        self.status, self.message = status, message


def permissions_of(token):
    """{permission: level} for one of the tokens in mill/app-permissions.toml."""
    return {name: p["tokens"][token] for name, p in tomllib.loads(PERMISSIONS.read_text()).items() if token in p["tokens"]}


def read(repo, seconds, what, *args, own=None):
    """What one use of GitHub in the VM printed, all of it. Raises Later, or Stop when it failed. `own` names the token
    it gets for itself, instead of sharing mill's."""
    may = permissions_of(own) if own else {}
    script = WITH_ITS_OWN.replace("PERMISSIONS", ",".join(f"{k}={v}" for k, v in may.items())) if own else READ
    if not REPO.fullmatch(repo := repo.lower()):
        raise Stop(f"{repo!r} isn't a repository mill can have")
    if bad := [a for a in args if not WORD.fullmatch(a)]:
        raise Stop(f"won't send {bad[0]!r} to the VM")
    try:
        start.check_running()  # `orb -m` would start a stopped VM
    except Stop as e:
        raise Later(f"GitHub can't be read now: {e}") from None
    rc, out, err = start.in_vm(script, *repo.split("/"), str(seconds), what, *args,
                               timeout=seconds + WAITS, binary=True)
    if out.endswith(DONE):
        if "could not revoke a token" in err:  # it was read, and the token is still good for up to an hour
            print(f"mill_github: {err.strip()}", file=sys.stderr)
        return out.removesuffix(DONE)
    if rc == start.BUSY:
        raise Later(f"GitHub can't be read now: {', '.join(err.split())} is up, and the VM holds one repository's "
                    "token at a time")
    if own and rc == UNGRANTED:
        # The first one is what the token is for. The names are those of GitHub's settings page.
        name, level = next(iter(may.items()))
        level = "Read-only" if level == "read" else "Read and write"
        raise NotGranted(f"mill's GitHub App lacks the permission {name.replace('_', ' ').capitalize()}: {level}")
    if own:
        raise Stop(f"reading {repo} on GitHub failed (rc={rc}): {err or 'no answer'}")
    raise Stop(f"reading {repo} on GitHub failed (rc={rc}): {err or 'no answer'}. "
               f"`orb -m {start.VM} -u root journalctl -t mill-token -n 20` says whether it got a token")


def ask(repo, paths, own=None):
    """Ask GitHub's API these things with one token, in order: a path to GET, or what query() or commits() made.
    Returns a function from one of them to its answer, which raises Refused when GitHub didn't say yes."""
    got = dict(zip(paths, read(repo, SECONDS, "api", *paths, own=own).split(END)))

    def answer(path):
        body, _, status = got[path].rpartition(b"\n")
        what = path.partition(":")[0]
        if status not in (b"200", b"201", b"202"):  # 201 for a rerun, 202 for an update of a branch
            try:
                message = str(json.loads(body)["message"])
            except (ValueError, KeyError, TypeError):
                message = ""
            raise Refused(path if what == path else what, status.decode(errors="replace"), message)
        if what == "commits":
            return base64.b64decode(body)
        said = json.loads(body)
        # GraphQL says 200 and leaves out what the login may not see, so a part of an answer is none.
        if what == "graphql" and said.get("errors"):
            raise Stop("GitHub answered a query with: " + "; ".join(str(e.get("message")) for e in said["errors"])[:300])
        return said
    return answer


def query(text, **variables):
    """A GraphQL query, for ask()."""
    body = json.dumps({"query": text, "variables": variables}).encode()
    return "graphql:" + base64.urlsafe_b64encode(body).decode()


def commits(branch, commit):
    """For ask(): a git bundle of a branch, as `base`, and a commit, as `head`."""
    return f"commits:{branch}:{commit}"


def send(repo, method, path, own=None, **body):
    """For the writes below."""
    asked = f"{method}:{path}:" + base64.urlsafe_b64encode(json.dumps(body).encode()).decode()
    return ask(repo, [asked], own)(asked)


def merge(repo, number, head, method):
    """Merge a pull request if its head is still that commit. GitHub refuses it unless the base branch's rules are met,
    and the App can't get round those."""
    if not send(repo, "PUT", f"repos/{repo}/pulls/{number}/merge", sha=head, merge_method=method).get("merged"):
        raise Stop(f"GitHub didn't say that it merged {repo}#{number}")


def update_branch(repo, number, head):
    """Merge the base branch into a pull request's branch if its head is still that commit."""
    send(repo, "PUT", f"repos/{repo}/pulls/{number}/update-branch", expected_head_sha=head)


def rerun_failed(repo, run):
    """Run the failed jobs of one workflow run again."""
    send(repo, "POST", f"repos/{repo}/actions/runs/{run}/rerun-failed-jobs", own="rerun")


def refs(repo, *names):
    """{name: commit} of those refs that the repository has. HEAD is its default branch."""
    lines = read(repo, SECONDS, "refs", *names).decode().splitlines()
    return {name: commit for commit, name in (line.split("\t") for line in lines)}


def bundle(repo, into):
    """Write a git bundle of the repository's default branch and its tags to a file."""
    into.write_bytes(read(repo, BUNDLE_SECONDS, "bundle"))
