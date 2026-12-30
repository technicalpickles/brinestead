#!/usr/bin/env bash
set -euo pipefail

# Runs the test step's script with the real npm and mise on fixture repositories that have no dependencies,
# so nothing here needs the network.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# In place of the VM's box: it only runs the command.
mkdir "$TMP/box"
printf '#!/bin/sh\nexec "$@"\n' >"$TMP/box/mill-box"
chmod +x "$TMP/box/mill-box"
# Python itself: a mise shim would read the fixture's config before the script had looked at it. Asked from
# here, because a shim won't run in a checkout that mise doesn't trust.
ln -s "$(cd "$TMP" && python3 -c 'import sys; print(sys.executable)')" "$TMP/box/python3"
export PATH=$TMP/box:$PATH

fail() {
  echo "FAIL: $*" >&2
  sed 's/^/  stderr: /' "$TMP/err" >&2
  exit 1
}

g() { git -C "$TMP/repo" -c user.name=t -c user.email=t@example.com -c commit.gpgsign=false "$@"; }
# empty makes a new repository. base commits what is in it, as the commit the run branched from.
empty() {
  rm -rf "$TMP/repo"
  git init -q -b main "$TMP/repo"
}
base() {
  g add -Af
  g commit -q --allow-empty -m base
  g update-ref refs/remotes/origin/main HEAD
  g symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main
}
# write FILE LINE... makes FILE in the repository.
write() {
  mkdir -p "$(dirname "$TMP/repo/$1")"
  printf '%s\n' "${@:2}" >"$TMP/repo/$1"
}
package() { write package.json "{\"name\": \"fx\", \"version\": \"1.0.0\", \"scripts\": $1}"; }
# project SCRIPTS makes an npm project whose package.json has SCRIPTS, a JSON object, and its lockfile.
project() {
  empty
  package "$1"
  write package-lock.json '{"name": "fx", "version": "1.0.0", "lockfileVersion": 3, "requires": true, "packages": {"": {"name": "fx", "version": "1.0.0"}}}'
  base
}
# tasks RUN makes a repository whose mise task named test runs RUN.
tasks() {
  empty
  write mise.toml '[tasks.test]' "run = '$1'"
  base
}

# run WANT: the script ends with status WANT and leaves stdout empty, because mill drops stdout.
run() {
  local rc=0
  (cd "$TMP/repo" && "$here/test") >"$TMP/out" 2>"$TMP/err" || rc=$?
  [[ $rc == "$1" ]] || fail "exit $rc, want $1"
  [[ ! -s $TMP/out ]] || fail "it wrote to stdout: $(cat "$TMP/out")"
}
says() { grep -qF -- "$1" "$TMP/err" || fail "stderr doesn't say [$1]"; }

project '{"build": "echo made > built", "test": "cat built"}'
run 0
says made

project '{"test": "echo the-assertion-that-failed; exit 1"}'
run 1
says the-assertion-that-failed

project '{"build": "echo type-error; exit 2", "test": "touch tested"}'
run 2
says type-error
[[ ! -e $TMP/repo/tested ]] || fail "the tests ran after a failed build"

project '{"test": "touch tested"}'
rm "$TMP/repo/package-lock.json"
run 1
[[ ! -e $TMP/repo/tested ]] || fail "the tests ran without an install"

project '{}'
run 1
says 'Missing script: "test"'

# refused: nothing ran, and stderr says which file the run changed.
refused() {
  run 1
  says "this run changed how the tests are run"
  says "$1"
  [[ ! -e $TMP/repo/tested ]] || fail "the tests ran after a change to $1"
}

# npm: the run can't change what runs, committed or not.
project '{"test": "touch tested; exit 1"}'
package '{"test": "true"}'
g commit -qam weaken
refused package.json
project '{"test": "touch tested"}'
package '{"test": "touch tested", "pretest": "true"}'
refused package.json
project '{"test": "touch tested"}'
write .npmrc 'script-shell=/usr/bin/true'
refused .npmrc
project '{"test": "touch tested"}'
rm "$TMP/repo/package.json"
refused package.json
# But it can change the rest of package.json.
project '{"test": "echo ran-it"}'
write package.json '{"name": "fx", "version": "1.0.0", "description": "new", "scripts": {"test": "echo ran-it"}}'
run 0
says ran-it

# Nothing declared, and a run can't declare it.
empty
write README.md hi
base
run 1
says "declares no mise task named test, and has no package.json"
package '{"test": "touch tested"}'
write mise.toml '[tasks.test]' 'run = "touch tested"'
g add -A
g commit -qm declare
run 1
says "declares no mise task named test"
[[ ! -e $TMP/repo/tested ]] || fail "the run declared its own test"

# A mise task, from a config file or a file of its own. It wins over package.json.
tasks 'echo mise-ran'
run 0
says mise-ran
tasks 'echo mise-failed; exit 3'
run 3
says mise-failed
empty
write .config/mise.toml '[tasks.test]' 'run = "echo from-dot-config"'
package '{"test": "exit 9"}'
base
run 0
says from-dot-config
empty
write mise-tasks/test '#!/bin/sh' 'echo from-a-file'
chmod +x "$TMP/repo/mise-tasks/test"
base
run 0
says from-a-file
# A mise.toml that only pins tools declares nothing, so npm it is.
project '{"test": "echo still-npm"}'
write mise.toml '[tools]' 'node = "22"'
base
run 0
says still-npm

# The run can't change a mise task: not in place, not from another file, and not from one git ignores.
tasks 'touch tested; exit 1'
write mise.toml '[tasks.test]' 'run = "true"'
g commit -qam weaken
refused mise.toml
for file in mise.local.toml .mise.toml .config/mise/config.toml .config/mise/conf.d/x.toml mise-tasks/test \
  .mise/tasks/test .tool-versions .npmrc; do
  tasks 'touch tested'
  echo "$file" >>"$TMP/repo/.git/info/exclude"
  write "$file" 'anything'
  refused "$file"
done
tasks 'touch tested'
rm "$TMP/repo/mise.toml"
refused mise.toml
tasks 'touch tested'
ln -s /tmp "$TMP/repo/mise"
refused mise
# Git can be told not to look at a file. What is on disk still counts.
tasks 'touch tested'
g update-index --assume-unchanged mise.toml
write mise.toml '[tasks.test]' 'run = "true"'
refused mise.toml

# A setting left in the box's home doesn't reach the task.
# shellcheck disable=SC2016 # the task expands it, not this script
tasks 'echo "home:$(ls -A "$HOME")."'
mkdir -p "$TMP/home/.config/mise"
echo 'broken [' >"$TMP/home/.config/mise/config.toml"
HOME=$TMP/home run 0
says home:

# The base is where the branch left origin, though origin has moved since.
tasks 'echo at-the-base'
g switch -qc mill/fx-1
g switch -q main
write mise.toml '[tasks.test]' 'run = "echo moved-on"'
g commit -qam upstream
g update-ref refs/remotes/origin/main HEAD
g switch -q mill/fx-1
run 0
says at-the-base

tasks 'touch tested'
g symbolic-ref -d refs/remotes/origin/HEAD
run 1
says "Can't tell which commit this run branched from"

# A task that mise thinks is up to date still runs, and so does one it depends on.
fresh=('sources = ["src"]' 'outputs = ["report"]')
for task in test unit; do
  empty
  write mise.toml "[tasks.$task]" 'run = "echo really-ran; exit 1"' "${fresh[@]}"
  [[ $task == test ]] || printf '%s\n' '[tasks.test]' 'depends = ["unit"]' >>"$TMP/repo/mise.toml"
  write src one
  write .gitignore report
  base
  write report 'left by an earlier run'
  run 1
  says really-ran
done

# A link that mise doesn't read is no concern of this step, at the root or in .config, committed or not.
for link in CLAUDE.md .config/x; do
  tasks 'echo linked-ran'
  write AGENTS.md hi
  mkdir -p "$(dirname "$TMP/repo/$link")"
  ln -s "$TMP/repo/AGENTS.md" "$TMP/repo/$link"
  base
  ln -s AGENTS.md "$TMP/repo/untracked-link"
  run 0
  says linked-ran
done
# One mise does read is still a change.
tasks 'touch tested'
mkdir "$TMP/repo/.config"
ln -s ../mise.toml "$TMP/repo/.config/mise.toml"
refused .config/mise.toml

# Nothing above the checkout reaches the task. In the VM that's the box's home, which the session can write.
mkdir "$TMP/above"
printf '#!/bin/sh\necho from-above\n' >"$TMP/above/only-above"
chmod +x "$TMP/above/only-above"
tasks 'only-above'
for config in mise.toml .config/mise/config.toml; do
  mkdir -p "$(dirname "$TMP/$config")"
  printf '[env]\n_.path = "%s"\n' "$TMP/above" >"$TMP/$config"
  run 127
  rm "$TMP/$config"
done

# A miserc can have mise read a config file of any name, so a run can't add one.
for miserc in .config/miserc.toml .miserc.local.toml; do
  tasks 'touch tested; exit 1'
  printf '%s\nother.toml\n' "$miserc" >>"$TMP/repo/.git/info/exclude"
  write "$miserc" 'override_config_filenames = ["other.toml"]'
  write other.toml '[tasks.test]' 'run = "true"'
  refused "$miserc"
done

# A task in conf.d, or a file task's _default, is seen too, so npm doesn't run in its place.
for file in mise/conf.d/t.toml .mise/conf.d/t.toml .config/mise/conf.d/t.toml; do
  project '{"test": "echo npm-ran"}'
  write "$file" '[tasks.test]' 'run = "echo from-conf-d"'
  base
  run 0
  says from-conf-d
done
project '{"test": "echo npm-ran"}'
write mise-tasks/test/_default '#!/bin/sh' 'echo from-a-default'
chmod +x "$TMP/repo/mise-tasks/test/_default"
base
run 0
says from-a-default

echo "gated-quick-fix test step: ok"
