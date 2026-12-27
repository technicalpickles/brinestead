#!/usr/bin/env bash
# Single quotes on purpose: the backticks below are Markdown.
# shellcheck disable=SC2016
set -euo pipefail

# Runs audit-lockfiles on Rust checkouts with the real Cargo, crates.io, osv-scanner and OSV database, so it
# needs the network. The advisories it names are years old. The rest of the database can change under it.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
export GIT_CONFIG_GLOBAL=$TMP/gitconfig GIT_CONFIG_NOSYSTEM=1
git config --global user.name t
git config --global user.email t@t.invalid
git config --global init.defaultBranch main

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

# The versions the mill-runner VM gets, kept between runs, and a rustc that fails and records any use but being asked its version,
# because a build script would be compiled with it. The mill-runner VM has no rustc.
# In place of the VM's box: it only runs the command.
mkdir "$TMP/box"
printf '#!/bin/sh\nexec "$@"\n' >"$TMP/box/mill-box"
chmod +x "$TMP/box/mill-box"
export PATH=$TMP/box:$PATH
mkdir "$TMP/bin"
tools=${XDG_CACHE_HOME:-$HOME/.cache}/brinestead-audit-tools
"$here/../../../../scripts/install-audit-tools" "$tools"
ln -s "$tools/cargo" "$TMP/bin/cargo"
# Node itself, because a mise shim adds mise's own directories to the PATH, and the audit would find a Cargo there
# after the test took it away. Asked from here, because a shim won't run in a checkout that mise doesn't trust.
ln -s "$(cd "$TMP" && node -p process.execPath)" "$TMP/bin/node"
scanner=$tools/osv-scanner
printf '#!/bin/sh\n[ "$*" = -vV ] || echo "rustc $*" >>"%s"\nexit 1\n' "$TMP/ran" >"$TMP/bin/rustc"
# The scanner, behind a way for a test to add flags or a proxy, and a record of the environment it got.
cat >"$TMP/bin/osv-scanner" <<STUB
#!/bin/sh
env >"$TMP/scanner-env"
if [ -e "$TMP/unreachable" ]; then export HTTPS_PROXY=http://127.0.0.1:1; fi
if [ -e "$TMP/empty" ]; then
  export OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY="$TMP/empty"
  set -- "\$@" --offline-vulnerabilities
fi
rc=0
"$scanner" "\$@" || rc=\$?
echo \$rc >"$TMP/scanner-exit"
exit \$rc
STUB
chmod +x "$TMP/bin/rustc" "$TMP/bin/osv-scanner"
export PATH=$TMP/bin:$PATH

# manifest DEPENDENCIES [MORE] prints a Cargo.toml. Edition 2024 has the resolver that asks for rustc's version.
manifest() { printf '[package]\nname = "fx"\nversion = "0.1.0"\nedition = "2024"\n%s\n[dependencies]\n%s\n' "${2:-}" "$1"; }

export CARGO_RESOLVER_INCOMPATIBLE_RUST_VERSIONS=allow

# lock DIR [CRATE VERSION] writes the lockfile Cargo makes for DIR's manifests, with CRATE moved to VERSION.
lock() {
  (cd "$1" && CARGO_HOME="$TMP/cargo" cargo update --quiet --workspace \
    && { [[ $# -lt 2 ]] || CARGO_HOME="$TMP/cargo" cargo update --quiet "$2" --precise "$3"; })
}

# smallvec 0.6.9 has GHSA-mm7v-vpv8-xfc3 and 0.6.14 has no advisory. Each is locked as Cargo writes it.
old=0.6.9 new=0.6.14
for version in $old $new; do
  mkdir -p "$TMP/$version/src"
  touch "$TMP/$version/src/lib.rs"
  manifest 'smallvec = "0.6.9"' >"$TMP/$version/Cargo.toml"
  lock "$TMP/$version" smallvec "$version"
done

# checkout NAME [BASE HEAD] makes a clone whose origin/HEAD has BASE's files, and moves into it with HEAD's in
# the tree, not yet committed. They default to the vulnerable smallvec and its fix.
checkout() {
  git init -q "$TMP/$1.origin"
  cp -R "$TMP/${2:-$old}/." "$TMP/$1.origin"
  git -C "$TMP/$1.origin" add -A
  git -C "$TMP/$1.origin" commit -qm base
  git clone -q "$TMP/$1.origin" "$TMP/$1"
  cd "$TMP/$1"
  cp -R "$TMP/${3:-$new}/." .
}

commit() { git add -A && git commit -qm change; }

run() {
  local rc=0
  "$here/audit-lockfiles" >"$TMP/stdout" 2>"$TMP/stderr" || rc=$?
  [[ $rc -eq $1 ]] || fail "$(basename "$PWD"): exit $rc, wanted $1: $(cat "$TMP/stderr")"
  [[ ! -s $TMP/stdout ]] || fail "$(basename "$PWD"): wrote to stdout"
  [[ -z $(git status --porcelain) ]] || fail "$(basename "$PWD"): left the tree dirty"
  [[ ! -e $TMP/ran ]] || fail "$(basename "$PWD"): it ran $(cat "$TMP/ran")"
  report=$(cat .git/dependency-audit.md)
}

has() { [[ $report == *"$1"* ]] || fail "$(basename "$PWD"): no '$1' in: $report"; }
hasnt() { [[ $report != *"$1"* ]] || fail "$(basename "$PWD"): '$1' in: $report"; }
swap() { sed "$1" Cargo.lock >"$TMP/l" && cp "$TMP/l" Cargo.lock; }

# A fix that Cargo made is cleared, by GitHub's id. No token reaches the scanner.
checkout clean-fix
commit
export GITHUB_TOKEN=planted-token
run 0
unset GITHUB_TOKEN
has 'osv-scanner finds 0 vulnerable package(s) left in 1 Cargo lockfile(s).'
has '`Cargo.lock`: 1 vulnerable package(s) before, 0 after, and Cargo resolves to it as written'
has 'Cleared by this change'
has 'GHSA-mm7v-vpv8-xfc3'
hasnt 'NOT'
hasnt 'RUSTSEC-'
hasnt 'rustc-serialize'
if grep -q planted-token "$TMP/scanner-env"; then fail "clean-fix: the scanner got the run's token"; fi

# The other way round it is added, and the next prompt says which.
checkout added $new $old
commit
run 1
has 'Added by this change'
grep -q 'GHSA-mm7v-vpv8-xfc3' "$TMP/stderr" || fail "added: the advisory is not in stderr"

# A second vulnerable version of a crate brings no new advisory, and still fails. The repository's own
# osv-scanner.toml can't hide what is left.
mkdir -p "$TMP/one/src" "$TMP/two/src"
touch "$TMP/one/src/lib.rs" "$TMP/two/src/lib.rs"
manifest 'smallvec = "=1.6.0"' >"$TMP/one/Cargo.toml"
manifest $'smallvec = "=1.6.0"\nolder = { package = "smallvec", version = "=0.6.13" }' >"$TMP/two/Cargo.toml"
lock "$TMP/one"
lock "$TMP/two"
checkout new-copy one two
printf '[[PackageOverrides]]\nname = "smallvec"\nignore = true\n' >osv-scanner.toml
commit
run 1
has 'a new copy, `smallvec` `0.6.13`'
hasnt 'a new copy, `smallvec` `1.6.0`'
hasnt 'Cleared by'

# One of two vulnerable copies fixed leaves the advisory in place, with the copy that has it.
checkout one-left two one
commit
run 0
hasnt 'Added by'
hasnt 'Cleared by'
has '  - `smallvec` `1.6.0`'

# RustSec says adler is unmaintained, which no version fixes. It doesn't stop the change.
cp -R "$TMP/$new" "$TMP/notice"
manifest $'smallvec = "0.6.9"\nadler = "=1.0.2"' >"$TMP/notice/Cargo.toml"
lock "$TMP/notice"
checkout notice-added $old notice
commit
run 0
hasnt 'adler'

# A crate the check adds to every audit is still reported when the repository has that version itself.
mkdir -p "$TMP/planted/src"
touch "$TMP/planted/src/lib.rs"
manifest 'time = "=0.1.43"' >"$TMP/planted/Cargo.toml"
lock "$TMP/planted"
checkout uses-planted planted planted
echo hello >README.md
commit
run 0
has '  - `time` `0.1.43`'

# Lockfiles that name the fixed version while Cargo would use something else, or refuse. None is cleared.
sum() { sed -n '/^name = "smallvec"/,/^checksum/s/^checksum = "\(.*\)"/\1/p' "$TMP/$1/Cargo.lock"; }

checkout pinned-in-manifest
manifest 'smallvec = "=0.6.10"' >Cargo.toml
commit
run 1
has 'it has `smallvec@0.6.14`, and Cargo doesn'"'"'t resolve to that'
has 'Cargo resolves to `smallvec@0.6.10`, and it doesn'"'"'t have that'
[[ $report == 'NOT FIXED: Cargo does not resolve to what a lockfile says.'* ]] || fail "pinned-in-manifest: $report"
hasnt 'Cleared by'
grep -q 'not by editing the' "$TMP/stderr" || fail "pinned-in-manifest: the next prompt is not in stderr"

# 0.6.9 was withdrawn from crates.io, so Cargo keeps it in a lockfile and won't put it in one.
checkout pinned-to-yanked
manifest 'smallvec = "=0.6.9"' >Cargo.toml
commit
run 1
has 'cargo could not resolve it, `failed?to?select?a?version'
hasnt 'Cleared by'

checkout old-checksum
swap "s/$(sum $new)/$(sum $old)/"
commit
run 1
has 'a checksum in it is not the one crates.io has'
hasnt 'Cleared by'

checkout no-checksum
swap "/$(sum $new)/d"
commit
run 1
hasnt 'Cleared by'

checkout entry-deleted
printf 'version = 4\n\n[[package]]\nname = "fx"\nversion = "0.1.0"\n' >Cargo.lock
commit
run 1
has 'and it doesn'"'"'t have that'
hasnt 'Cleared by'

checkout no-packages
echo 'version = 4' >Cargo.lock
commit
run 1
hasnt 'Cleared by'

# The lockfile keeps both versions, and the manifest's line for one of them is gone.
checkout unused-entry two two
manifest 'smallvec = "=1.6.0"' >Cargo.toml
commit
run 1
has 'it has `smallvec@0.6.13`, and Cargo doesn'"'"'t resolve to that'

# The same crates, with the line that says who uses one of them gone.
checkout edge-deleted two two
swap '/^ "smallvec 0.6.13",$/d'
commit
run 1
has 'Cargo writes it differently, with the same crates'

# A manifest that asks for the crate, in any table or under another name, and a lockfile without it.
mkdir -p "$TMP/none/src"
touch "$TMP/none/src/lib.rs"
manifest '' >"$TMP/none/Cargo.toml"
lock "$TMP/none"
for table in dev-dependencies build-dependencies "target.'cfg(windows)'.dependencies"; do
  checkout "table-${table%%-*}" $old none
  manifest '' "[$table]"$'\nother = { package = "smallvec", version = "=0.6.10" }' >Cargo.toml
  commit
  run 1
  has 'Cargo resolves to `smallvec@0.6.10`'
  hasnt 'Cleared by'
done

# With the crate gone from the manifest too, its advisory is cleared.
checkout removed $old none
commit
run 0
has 'Cleared by this change'

# Only crates.io counts. A git repository is not even fetched.
checkout git-source
swap '/^name = "smallvec"/,/^source/s|^source = .*|source = "git+https://example.invalid/smallvec#0123456789012345678901234567890123456789"|'
commit
run 3
has 'comes from `git+https?//example.invalid/smallvec'
hasnt 'Cleared by'

checkout git-in-manifest
mkdir -p "$TMP/smallvec/src"
touch "$TMP/smallvec/src/lib.rs"
printf '[package]\nname = "smallvec"\nversion = "0.6.14"\n' >"$TMP/smallvec/Cargo.toml"
git init -q "$TMP/smallvec"
git -C "$TMP/smallvec" add -A
git -C "$TMP/smallvec" commit -qm smallvec
manifest "smallvec = { git = \"file://$TMP/smallvec\" }" >Cargo.toml
commit
run 3
has 'cargo could not resolve it'
hasnt 'Cleared by'

checkout other-registry
swap '/^name = "smallvec"/,/^source/s|^source = .*|source = "registry+https://example.invalid/index"|'
commit
run 3
hasnt 'Cleared by'

# A copy in the repository itself is out of the database's sight, whatever version it says it is.
checkout vendored
mkdir -p vendor/smallvec/src
touch vendor/smallvec/src/lib.rs
printf '[package]\nname = "smallvec"\nversion = "0.6.14"\n' >vendor/smallvec/Cargo.toml
printf '[patch.crates-io]\nsmallvec = { path = "vendor/smallvec" }\n' >>Cargo.toml
lock .
commit
run 3
has '`smallvec` is a package in this repository, so osv-scanner can'"'"'t say its advisories are gone'
hasnt 'Cleared by'

# .cargo/config.toml can send Cargo elsewhere for its crates.
checkout config-changed
mkdir .cargo
echo 'net.retry = 1' >.cargo/config.toml
commit
run 3
has 'this change alters a `.cargo/config.toml`'
hasnt 'Cleared by'

cp -R "$TMP/$old" "$TMP/redirected"
mkdir "$TMP/redirected/.cargo"
printf '[source.crates-io]\nreplace-with = "mirror"\n' >"$TMP/redirected/.cargo/config.toml"
checkout config-redirects redirected
commit
run 3
has '`.cargo/config.toml` may change where crates come from'
hasnt 'Cleared by'

# A workspace: a crate that inherits its requirement, and another found by its path.
mkdir -p "$TMP/workspace/crates/app/src" "$TMP/workspace/lib/src"
touch "$TMP/workspace/crates/app/src/main.rs" "$TMP/workspace/lib/src/lib.rs"
printf '[workspace]\nresolver = "3"\nmembers = ["crates/*"]\n[workspace.dependencies]\nsmallvec = "0.6.9"\n' >"$TMP/workspace/Cargo.toml"
printf '[package]\nname = "app"\nversion = "0.1.0"\n[dependencies]\nsmallvec.workspace = true\nlib = { path = "../../lib" }\n' >"$TMP/workspace/crates/app/Cargo.toml"
printf '[package]\nname = "lib"\nversion = "0.1.0"\n' >"$TMP/workspace/lib/Cargo.toml"
cp -R "$TMP/workspace" "$TMP/workspace-fix"
lock "$TMP/workspace" smallvec $old
lock "$TMP/workspace-fix" smallvec $new
checkout clean-workspace workspace workspace-fix
commit
run 0
has 'Cleared by this change'

# Cargo ignores a lockfile in a member's folder, so a fix there fixes nothing.
checkout member-lockfile workspace workspace
cp "$TMP/$new/Cargo.lock" crates/app/Cargo.lock
commit
run 3
has '`crates/app/Cargo.lock`: Cargo uses the lockfile of a workspace above it'
hasnt 'Cleared by'

checkout no-manifest
mkdir other
cp Cargo.lock other/
commit
run 3
has '`other/Cargo.lock`: no Cargo.toml beside it'

# A mismatch the change didn't make is not the session's to fix.
mkdir -p "$TMP/stale/src"
touch "$TMP/stale/src/lib.rs"
cp "$TMP/$new/Cargo.lock" "$TMP/stale/"
manifest 'smallvec = "=0.6.10"' >"$TMP/stale/Cargo.toml"
checkout untouched stale stale
echo hello >README.md
commit
run 3
has 'and this change didn'"'"'t touch it'

# A database that can't be reached or is empty, and tools that aren't there, give no answer.
checkout no-answer
commit
touch "$TMP/unreachable"
run 3
rm "$TMP/unreachable"
[[ $(cat "$TMP/scanner-exit") == 127 ]] || fail "unreachable: the scanner exited $(cat "$TMP/scanner-exit")"
[[ $report == 'NOT CHECKED'* ]] || fail "unreachable: $report"
hasnt 'Cleared by'

mkdir -p "$TMP/empty/osv-scalibr/crates.io"
# A zip file with nothing in it.
printf 'PK\005\006\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0' >"$TMP/empty/osv-scalibr/crates.io/all.zip"
run 3
rm -r "$TMP/empty"
# The scanner itself calls that a clean result.
[[ $(cat "$TMP/scanner-exit") == 0 ]] || fail "empty: the scanner exited $(cat "$TMP/scanner-exit")"
[[ $report == 'NOT CHECKED'* ]] || fail "empty: $report"
has 'osv-scanner did not report a crate that is known to be vulnerable'
hasnt 'Cleared by'

saved=$PATH
for tool in cargo osv-scanner; do
  mkdir "$TMP/no-$tool"
  for other in node npm git cargo osv-scanner mill-box; do
    [[ $other == "$tool" ]] || ln -s "$(command -v "$other")" "$TMP/no-$tool/$other"
  done
  PATH=$TMP/no-$tool:/usr/bin:/bin
  run 3
  PATH=$saved
  [[ $report == 'NOT CHECKED'* ]] || fail "no $tool: $report"
  has "$tool did not finish, \`ENOENT\`"
done

echo "audit-lockfiles with the real Cargo and osv-scanner: ok"
