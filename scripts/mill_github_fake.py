"""A fake mill-runner VM for the tests of what uses scripts/mill_github.py. Not for real use.

  python3 scripts/mill_github_fake.py <directory>     write its `orb` there, to go first on PATH

What scripts/mill_github.py sends to the VM runs here for real, with fake systemd, curl and timeout around it. A case
steers it by files in $CASE:

  vm            what `orb list` says of the VM instead of "running", or "no orbstack"
  up            the units that are up, one a line. Those in `up-later` take their place once a read has looked, and
                those in `up-next` once a read is over
  mint-fails    the token unit fails, and as in systemd nothing runs and the exit status is 0
  slow          the read takes longer than it may

`github-api <path>` on PATH answers curl: the status on its first line, then the body. $CASE/vm-log gets a line for
each token minted, each GET, each token gone, and what each unit ran as.
"""

import sys
from pathlib import Path

ORB = r'''#!/usr/bin/env bash
vm=$(cat "$CASE/vm" 2>/dev/null || echo running)
case $1 in
  status) [ "$vm" != "no orbstack" ] ;;
  list) echo "mill-runner  $vm  ubuntu" ;;
  -m)
    [ "${*:2:6}" = "mill-runner -u root bash -s --" ] || { echo "orb fake: unexpected $*" >&2; exit 64; }
    [ "$vm" = running ] || { echo "orb fake: this would start a stopped VM" >&2; exit 64; }
    echo "args ${*:8}" >>"$CASE/vm-log"
    sed -e "s|/run/|$CASE/run/|g" -e "s|PATH=/usr/bin:/bin|PATH=FAKE:$PATH|" -e "s|sleep 0.2|sleep 0.01|" \
      | PATH="FAKE:$PATH" bash "${@:6}" ;;
  *) exit 64 ;;
esac
'''

SYSTEMCTL = r'''#!/usr/bin/env python3
import os, sys
from pathlib import Path
case, args = Path(os.environ["CASE"]), sys.argv[1:]
up = case / "up"
lines = up.read_text().splitlines() if up.exists() else []
if args[0] == "list-units":
    print("\n".join(f"{u} loaded active running" for u in lines))
    # A token that nothing needs any more is still up for a few looks, while it's revoked.
    going = case / "going"
    if going.exists():
        name, looks = going.read_text().split()
        if int(looks):
            going.write_text(f"{name} {int(looks) - 1}")
        else:
            going.unlink()
            up.write_text("".join(u + "\n" for u in lines if u != f"mill-token@{name}.service"))
            if (case / "up-next").exists():
                (case / "up-next").rename(up)
            with open(case / "vm-log", "a") as f:
                f.write(f"gone {name}\n")
    later = case / "up-later"
    if later.exists():
        later.rename(up)
elif args[0] == "is-active":
    print("active" if args[1] in lines else "inactive")
elif args[0] == "stop":
    with open(case / "vm-log", "a") as f:
        f.write("stop " + args[1].rstrip("0123456789") + "\n")
else:
    sys.exit(64)
'''

SYSTEMD_RUN = r'''#!/usr/bin/env python3
import os, shutil, subprocess, sys
from pathlib import Path
case, args = Path(os.environ["CASE"]), sys.argv[1:]
at = args.index("/bin/bash")
options, command = args[:at], args[at:]
env = {**dict(options[i + 1].split("=", 1) for i, a in enumerate(options) if a == "-E"), "CASE": str(case)}
props = dict(options[i + 1].split("=", 1) for i, a in enumerate(options) if a == "-p")
# Stands in for the tests' own github.com, which git's settings point elsewhere.
if os.environ.get("FAKE_GITCONFIG"):
    env["GIT_CONFIG_GLOBAL"] = os.environ["FAKE_GITCONFIG"]
name = props["BindsTo"].removeprefix("mill-token@").removesuffix(".service")
def log(line):
    with open(case / "vm-log", "a") as f:
        f.write(line + "\n")
up = case / "up"
units = up.read_text().splitlines() if up.exists() else []
others = [u for u in units if u not in (f"mill-token@{name}.service", f"mill-tick@{name}.service")]
if (case / "mint-fails").exists() or others:
    sys.exit(0)
held = f"mill-token@{name}.service" in units
token, runtime = Path(env["TOKEN"]), case / "run" / props["RuntimeDirectory"]
if not held:
    log(f"mint {name}")
    up.write_text("".join(u + "\n" for u in [*units, f"mill-token@{name}.service"]))
token.parent.mkdir(parents=True, exist_ok=True)
token.write_text("FAKE-TOKEN\n")
runtime.mkdir(parents=True)
log("as " + " ".join(f"{k}={props.get(k, 'unset')}" for k in ("DynamicUser", "User", "SupplementaryGroups")))
env["RUNTIME_DIRECTORY"] = str(runtime)
rc = 124 if (case / "slow").exists() else subprocess.run(["bash", *command[1:]], env=env, stdin=subprocess.DEVNULL).returncode
shutil.rmtree(runtime)
if not held:
    token.unlink()
    (case / "going").write_text(f"{name} 2")
sys.exit(rc)
'''

CURL = r'''#!/usr/bin/env python3
import subprocess, sys
from pathlib import Path
args = sys.argv[1:]
headers = [Path(args[i + 1][1:]).read_text() for i, a in enumerate(args) if a == "-H" and args[i + 1][0] == "@"]
if headers != ["Authorization: Bearer FAKE-TOKEN\n"] or "FAKE-TOKEN" in " ".join(args) or args[0] != "-q":
    sys.exit("curl fake: called wrong")
status, _, body = subprocess.run(["github-api", args[-1].removeprefix("https://api.github.com/")], check=True,
                                 capture_output=True, text=True).stdout.partition("\n")
sys.stdout.write(f"{body}\n{status}")
'''


def install(into):
    """Write the fake `orb` into a directory. What the VM has goes in a directory beside it."""
    into, vm = Path(into).resolve(), Path(into).resolve() / "fake-vm"
    vm.mkdir(parents=True)
    for path, text in {into / "orb": ORB.replace("FAKE", str(vm)), vm / "systemctl": SYSTEMCTL, vm / "curl": CURL,
                       vm / "systemd-run": SYSTEMD_RUN, vm / "timeout": '#!/bin/sh\nshift\nexec "$@"\n'}.items():
        path.write_text(text)
        path.chmod(0o755)


if __name__ == "__main__":
    install(sys.argv[1])
