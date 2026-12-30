"""Read GitHub with mill's App login, from the Mac, without the token leaving the mill-runner VM.

Shared by scripts/mill-finish and scripts/mill-validate. launchd starts both, and there Josh's own GitHub login asks
him to approve each read. Not a command.

Each read is one short systemd unit in the VM. It's bound to mill-token@<repo>.service (mill/vm), so systemd mints the
token first, or shares the one a tick of the same repository holds, and revokes it once nothing needs it.

**Who reads.** Not user mill: another process of that user could change what the read says. Each unit gets a user of its
own that exists only while it runs (DynamicUser=), in group mill only to read the token's file. It uses root's git and
curl, no settings of mill's, and a private directory, and its output goes straight to orb. So only GitHub and root can
decide the answer. It's still data: check it before it's used.
"""

import importlib.machinery
import importlib.util
import json
import re
import sys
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
# The last thing a read prints, once all of it worked. systemd-run can exit 0 when nothing ran.
DONE = b"\nmill-read: done\n"
END = b"\x1e"  # after each answer of `api`. JSON has no such byte

# Run by root in the VM, as `bash -s -- <owner> <repo> <seconds> <api|refs|bundle> <argument>...`.
READ = """\
set -euo pipefail
owner=$1 repo=$2 seconds=$3 what=$4
shift 4
unit=mill-read-$$ token=mill-token@$repo.service tick=mill-tick@$repo.service

api() {
  local path
  for path; do
    # A path that fails is one answer less, not all of them. curl then says 000.
    curl -q -sS --max-time 30 -w '\\n%{http_code}' -H @<(printf 'Authorization: Bearer %s\\n' "$(<"$TOKEN")") \\
      -H 'Accept: application/vnd.github+json' -H 'X-GitHub-Api-Version: 2022-11-28' \\
      "https://api.github.com/$path" || true
    printf '\\036'
  done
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
timeout "$seconds" systemd-run --quiet --wait --pipe --collect --expand-environment=no --unit="$unit" \\
  --description="Read $repo on GitHub for the Mac" -p BindsTo="$token" -p After="$token" \\
  -p DynamicUser=yes -p SupplementaryGroups=mill -p CapabilityBoundingSet= -p NoNewPrivileges=yes \\
  -p RuntimeDirectory="$unit" -p RuntimeDirectoryMode=0700 -p RuntimeMaxSec="$seconds" \\
  -E PATH=/usr/bin:/bin -E HOME="/run/$unit" -E TOKEN="/run/mill-token/$repo/forge-token" \\
  -E URL="https://github.com/$owner/$repo.git" \\
  -E GIT_CONFIG_GLOBAL=/dev/null -E GIT_CONFIG_NOSYSTEM=1 -E GIT_TERMINAL_PROMPT=0 \\
  /bin/bash --noprofile --norc -c "$(declare -f api github refs bundle)
    set -euo pipefail
    $what \\"\\$@\\"
    printf '\\nmill-read: done\\n'" _ "$@" </dev/null || rc=$?
if [ "$rc" = 124 ]; then
  systemctl stop "$unit" 2>/dev/null || true
  echo "it took more than $seconds seconds" >&2
fi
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


class Later(Exception):
    """Nothing is wrong, and it can't be read now: the VM is down, or works on another repository."""


def read(repo, seconds, what, *args):
    """What one read in the VM printed, all of it. Raises Later, or Stop when it failed."""
    if not REPO.fullmatch(repo := repo.lower()):
        raise Stop(f"{repo!r} isn't a repository mill can have")
    if bad := [a for a in args if not WORD.fullmatch(a)]:
        raise Stop(f"won't send {bad[0]!r} to the VM")
    try:
        start.check_running()  # `orb -m` would start a stopped VM
    except Stop as e:
        raise Later(f"GitHub can't be read now: {e}") from None
    rc, out, err = start.in_vm(READ, *repo.split("/"), str(seconds), what, *args, timeout=seconds + WAITS, binary=True)
    if out.endswith(DONE):
        return out.removesuffix(DONE)
    if rc == start.BUSY:
        raise Later(f"GitHub can't be read now: {', '.join(err.split())} is up, and the VM holds one repository's "
                    "token at a time")
    raise Stop(f"reading {repo} on GitHub failed (rc={rc}): {err or 'no answer'}. "
               f"`orb -m {start.VM} -u root journalctl -t mill-token -n 20` says whether it got a token")


def ask(repo, paths):
    """GET these API paths with one token. Returns a function from a path to its JSON, which raises Stop for a path
    that GitHub didn't answer with 200."""
    got = dict(zip(paths, read(repo, SECONDS, "api", *paths).split(END)))

    def answer(path):
        body, _, status = got[path].rpartition(b"\n")
        if status != b"200":
            raise Stop(f"GitHub answered {path} with HTTP {status.decode(errors='replace')}")
        return json.loads(body)
    return answer


def refs(repo, *names):
    """{name: commit} of those refs that the repository has. HEAD is its default branch."""
    lines = read(repo, SECONDS, "refs", *names).decode().splitlines()
    return {name: commit for commit, name in (line.split("\t") for line in lines)}


def bundle(repo, into):
    """Write a git bundle of the repository's default branch and its tags to a file."""
    into.write_bytes(read(repo, BUNDLE_SECONDS, "bundle"))
