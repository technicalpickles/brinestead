#!/usr/bin/env python3
"""Say how a repository declares that it is tested: a mise task named test, else npm.

  declared-test.py    in a run's checkout: print mise or npm, or say on stderr why nothing may be run

The answer comes from the commit the run branched from. The run wrote the checkout, so anything in it that
could change the command has to be as that commit has it, or nothing is run.

scripts/mill-repo loads this file for declared(), so that both go by one rule.
"""

import json
import os
import re
import subprocess
import sys
import tomllib

# The places a mise task named test is looked for, as a table in a config file or as a file.
MISE_TOML = ("mise.toml", ".mise.toml", "mise/config.toml", ".mise/config.toml", ".config/mise.toml",
             ".config/mise/config.toml")
CONF_D = re.compile(r"(mise|\.mise|\.config/mise)/conf\.d/[^./][^/]*\.toml")
FILE_TASK = re.compile(r"(\.?mise-tasks|\.mise/tasks|mise/tasks|\.config/mise/tasks)/test(/_default)?(\.\w+)?")

# Every file mise reads at the root, whatever it declares: any of them can redirect a task.
MISE_DIRS = ("mise", ".mise", ".config/mise", "mise-tasks", ".mise-tasks")
MISE_FILE = re.compile(r"(\.config/)?\.?mise(rc)?(\.[\w-]+)*\.toml|\.tool-versions"
                       r"|(mise|\.mise|\.config/mise|mise-tasks|\.mise-tasks)(/.*)?|\.config")
# npm's settings can name the shell its scripts run in.
NPMRC = ".npmrc"
# What `npm ci`, `npm run build` and `npm test` run.
NPM_SCRIPTS = ("preinstall", "install", "postinstall", "preprepare", "prepare", "postprepare",
               "prebuild", "build", "postbuild", "pretest", "test", "posttest")


def declared(files, read):
    """('mise', the file that declares it), ('npm', 'package.json') or None. `read` gives a file's text.

    A config file that isn't TOML raises ValueError: what it declares can't be told."""
    files = set(files)
    for path in (*MISE_TOML, *sorted(filter(CONF_D.fullmatch, files))):
        if path in files and "test" in tomllib.loads(read(path)).get("tasks", {}):
            return "mise", path
    for path in sorted(files):
        if FILE_TASK.fullmatch(path):
            return "mise", path
    return ("npm", "package.json") if "package.json" in files else None


# --- in a checkout --------------------------------------------------------------------------------


class Refuse(Exception):
    pass


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", *args], capture_output=True)
    if p.returncode != 0:
        raise Refuse(f"git {args[0]} failed: {p.stderr.decode(errors='replace').strip()}")
    return p.stdout.decode(errors="surrogateescape")


def base_commit():
    # mill gives a check no base of its own. The clone's origin/HEAD is what the run branched from.
    try:
        return git("merge-base", "HEAD", "refs/remotes/origin/HEAD").strip()
    except Refuse as e:
        raise Refuse(f"Can't tell which commit this run branched from, so not what it declares. {e}") from None


def base_files(base):
    """path -> blob, for every file of the base commit."""
    entries = (e.partition("\t") for e in git("ls-tree", "-r", "-z", "--full-tree", base).split("\0") if e)
    return {path: meta.split()[2] for meta, _, path in entries}


def on_disk():
    """path -> blob, for the files here that mise would read, tracked or not. A link is never as it was."""
    found = {}

    def add(path):
        if os.path.isdir(path) and not os.path.islink(path):
            if path == ".config" or any(path == d or path.startswith(d + "/") for d in MISE_DIRS):
                for name in os.listdir(path):
                    add(f"{path}/{name}")
        elif MISE_FILE.fullmatch(path) or path == NPMRC:
            if os.path.islink(path):
                found[path] = "a link"
            elif os.path.isfile(path):
                found[path] = git("hash-object", "--no-filters", "--", path).strip()
            else:
                found[path] = "not a file"

    for name in os.listdir("."):
        add(name)
    return found


def npm_scripts(text):
    try:
        scripts = json.loads(text).get("scripts") or {}
        return {k: scripts[k] for k in NPM_SCRIPTS if k in scripts}
    except (ValueError, AttributeError, TypeError):
        return None


def refuse_changes(kind, base, files):
    if kind == "mise":
        was = {p: blob for p, blob in files.items() if MISE_FILE.fullmatch(p) or p == NPMRC}
        now = on_disk()
    else:
        was = {p: blob for p, blob in files.items() if p == NPMRC}
        now = {p: blob for p, blob in on_disk().items() if p == NPMRC}
    changed = sorted(p for p in was.keys() | now.keys() if was.get(p) != now.get(p))
    if kind == "npm":
        try:
            with open("package.json", encoding="utf-8") as f:
                after = npm_scripts(f.read())
        except (OSError, UnicodeDecodeError):
            after = None
        if after is None or after != npm_scripts(git("show", f"{base}:package.json")):
            changed.append("package.json (its build, test or install scripts, or the file itself)")
    if changed:
        raise Refuse("Nothing was tested: this run changed how the tests are run, in " + ", ".join(changed) + ".\n"
                     "Put it back as it was. If the node asks for that change, say so in the summary, for a "
                     "person to read.")


def main():
    base = base_commit()
    files = base_files(base)
    try:
        found = declared(files, lambda path: git("show", f"{base}:{path}"))
    except ValueError as e:
        raise Refuse(f"Nothing was tested: a mise config in the base commit is not TOML: {e}") from None
    if not found:
        raise Refuse("Nothing was tested: the base commit declares no mise task named test, and has no "
                     "package.json.\nThe change can't fix that, so don't add one. Say so in the summary, for a "
                     "person to read.")
    refuse_changes(found[0], base, files)
    print(found[0])


if __name__ == "__main__":
    try:
        main()
    except Refuse as e:
        print(e, file=sys.stderr)
        sys.exit(1)
