#!/usr/bin/env bash
set -euo pipefail

# scripts/mill-repo against a stub gh, skift and launchctl, with the real yq. One fixture repository
# that has everything; then each requirement broken once, and each read failed once.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/bin"

# The script under test, beside the mill-tick it loads, in a root whose tiers.toml each case writes.
mkdir -p "$TMP/root/scripts"
cp "$here/mill-repo" "$here/mill-tick" "$TMP/root/scripts/"
step=mill/workflows/gated-quick-fix/scripts
mkdir -p "$TMP/root/$step"
cp "$here/../$step/declared-test.py" "$TMP/root/$step/"

# gh answers from $CASE/api/<path without the query>. No file is a 404. Anything but a plain GET fails.
cat >"$TMP/bin/gh" <<'STUB'
#!/usr/bin/env bash
echo "gh $*" >>"$CASE/calls"
[ "$1" = api ] || { echo "not a read: $*" >&2; exit 9; }
path=${2%%\?*}
shift 2
slurp=
while [ $# -gt 0 ]; do
  case $1 in
    --paginate) shift ;;
    --slurp) slurp=1; shift ;;
    -H) [[ $2 == Accept:* ]] || exit 9; shift 2 ;;
    *) echo "not a read: $1" >&2; exit 9 ;;
  esac
done
file=$CASE/api/$path
[ -f "$file" ] || file=$file/index
[ -f "$file" ] || { echo "gh: Not Found (HTTP 404)" >&2; exit 1; }
if [ -n "$slurp" ]; then echo "[$(cat "$file")]"; else cat "$file"; fi
STUB
cat >"$TMP/bin/skift" <<'STUB'
#!/usr/bin/env bash
echo "skift $*" >>"$CASE/calls"
[ "$1 $2" = "project list" ] || { echo "not a read: $*" >&2; exit 9; }
cat "$CASE/projects" 2>/dev/null || { echo '{"code":"unavailable"}' >&2; exit 1; }
STUB
cat >"$TMP/bin/launchctl" <<'STUB'
#!/usr/bin/env bash
echo "launchctl $*" >>"$CASE/calls"
[ "$1" = print ] || { echo "not a read: $*" >&2; exit 9; }
exit "$(cat "$CASE/launchctl")"
STUB
chmod +x "$TMP/bin/"*
# Python itself, because a mise shim refuses to run under the HOME each case makes up. Asked from here, because a
# shim won't run in a checkout that mise doesn't trust.
ln -s "$(cd "$TMP" && python3 -c 'import sys; print(sys.executable)')" "$TMP/bin/python3"
export PATH="$TMP/bin:$PATH"

fails=0
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else
    echo "FAIL $1: want [$2] got [$3]"
    fails=$((fails + 1))
  fi
}

R=repos/technicalpickles/widget
# api <path> <body>: what gh answers for a path under the fixture repository.
api() {
  local file=$CASE/api/$R${1:+/$1}
  # A path that also has paths under it keeps its own answer in index.
  if [ -z "$1" ] || [ -d "$file" ]; then file=$file/index; fi
  # A path above this one that already answered moves to its index.
  local above=$CASE/api part
  for part in $(dirname "${file#"$CASE/api/"}" | tr '/' ' '); do
    above=$above/$part
    if [ -f "$above" ]; then
      mv "$above" "$above.index" && mkdir "$above" && mv "$above.index" "$above/index"
    else
      mkdir -p "$above"
    fi
  done
  printf '%s\n' "$2" >"$file"
}
# edit <path> <jq program>
edit() {
  local file=$CASE/api/$R${1:+/$1}
  [ -f "$file" ] || file=$file/index
  jq -c "$2" "$file" >"$file.new" && mv "$file.new" "$file"
}
tree() {
  api git/trees/main "$(printf '%s\n' "$@" | jq -Rcs '{truncated: false, tree: (split("\n") | map(select(. != "") | {path: ., type: "blob"}))}')"
}
FILES=(SECURITY.md package.json package-lock.json .github/workflows/ci.yml .github/workflows/owner-approved.yml
  .github/workflows/owner-approved-trigger.yml .github/workflows/publish.yml)
ADMIN='[{"actor_id":5,"actor_type":"RepositoryRole","bypass_mode":"always"}]'
tiers() {
  printf '[[repo]]\nname = "technicalpickles/widget"\ntiers = ["active"]\n%s\n' "$1" >"$TMP/root/tiers.toml"
}
plist() {
  mkdir -p "$CASE/home/Library/LaunchAgents"
  python3 -c 'import plistlib, sys; plistlib.dump({"ProgramArguments": ["/x/scripts/mill-start", *sys.argv[2:]]}, open(sys.argv[1], "wb"))' \
    "$CASE/home/Library/LaunchAgents/com.technicalpickles.brined-almanac.mill-start.plist" "$@"
}

# A repository with everything mill needs, shaped like the one that uses it.
new() {
  CASE=$(mktemp -d "$TMP/case.XXXXXX")
  export CASE
  tiers $'fair_game = ["mill"]\nuntrusted_input = ["mill"]'
  echo 0 >"$CASE/launchctl"
  plist widget
  echo '{"projects":[{"slug":"widget","vcs_url":"https://github.com/technicalpickles/widget.git"}]}' >"$CASE/projects"
  api '' '{"full_name":"technicalpickles/widget","default_branch":"main","private":false,"archived":false}'
  tree "${FILES[@]}"
  api contents/SECURITY.md 'Who can merge, tag and publish.'
  api contents/package.json '{"scripts":{"test":"node --test"}}'
  api contents/.github/workflows/ci.yml $'name: CI\non:\n  push:\n    branches: [main]\n  pull_request:\njobs:\n  t:\n    steps: [{run: npm test}]'
  api contents/.github/workflows/owner-approved-trigger.yml $'name: owner-approved trigger\non:\n  pull_request:\n    types: [opened, auto_merge_enabled]\n  pull_request_review:\njobs: {}'
  api contents/.github/workflows/owner-approved.yml $'name: owner-approved\non:\n  workflow_run:\n    workflows: [owner-approved trigger]\npermissions:\n  statuses: write\njobs:\n  decide:\n    steps: [{run: node owner-approved.mjs}]'
  api contents/.github/workflows/publish.yml $'name: Publish\non:\n  release:\n    types: [published]\njobs:\n  publish:\n    environment: release\n    steps: [{run: npm publish}]'
  api rules/branches/main '[{"type":"required_status_checks","ruleset_id":1,"parameters":{"required_status_checks":[{"context":"owner-approved","integration_id":15368}]}}]'
  api rulesets '[{"id":1,"name":"main-owner-approved","target":"branch","enforcement":"active"},{"id":2,"name":"release-tags","target":"tag","enforcement":"active"}]'
  api rulesets/1 "{\"name\":\"main-owner-approved\",\"bypass_actors\":$ADMIN}"
  api rulesets/2 "{\"name\":\"release-tags\",\"bypass_actors\":$ADMIN,\"conditions\":{\"ref_name\":{\"include\":[\"refs/tags/v*\"],\"exclude\":[]}},\"rules\":[{\"type\":\"creation\"},{\"type\":\"update\"},{\"type\":\"deletion\"}]}"
  api actions/permissions/workflow '{"default_workflow_permissions":"read","can_approve_pull_request_reviews":false}'
  api environments '{"total_count":1,"environments":[{"name":"release","deployment_branch_policy":{"custom_branch_policies":true}}]}'
  api environments/release/deployment-branch-policies '{"total_count":1,"branch_policies":[{"name":"v*","type":"tag"}]}'
}
run() {
  : >"$CASE/calls"
  rc=0
  out=$(HOME=$CASE/home "$TMP/root/scripts/mill-repo" check "${@:-widget}" 2>&1) || rc=$?
}
# The status on the line of one requirement.
status() { sed -n "s/^  \([a-z]*\) *$1: .*/\1/p" <<<"$out"; }
line() { grep "^  [a-z]* *$1: " <<<"$out" || true; }
statuses() { grep -E '^  (ok|missing|unknown) ' <<<"$out" | sed 's/: .*//; s/^  //; s/  */ /'; }

# --- everything in place ------------------------------------------------------------------------------

new
run
check "complete: exit 3, for what only the App and the VM know" 3 "$rc"
check "complete: unknown lines" "unknown trusted publisher|unknown mill's GitHub App|unknown VM checkout|" \
  "$(statuses | grep -v '^ok ' | tr '\n' '|')"
check "complete: the other twelve are ok" 12 "$(statuses | grep -c '^ok ')"
check "complete: lockfiles" "  lockfiles: package-lock.json" "$(grep '^  lockfiles' <<<"$out")"
check "complete: what sets off what" \
  "  on push to a branch: ci.yml (pull request), owner-approved-trigger.yml (pull request)|  on merge into main: ci.yml|  on tag: no workflow|  on release: publish.yml|  on another workflow: owner-approved.yml after owner-approved trigger|" \
  "$(grep '^  on ' <<<"$out" | tr '\n' '|')"
check "complete: no gh call carries a method or a field" "" "$(grep -E ' (-X|-f|-F|--method|--field|--raw-field|--input) ' "$CASE/calls" || true)"
check "complete: skift is only listed, launchd only asked" "launchctl print skift project list " \
  "$(grep -v '^gh ' "$CASE/calls" | awk '{print $1, $2 ($1 == "skift" ? " " $3 : "")}' | sort | tr '\n' ' ' | sed 's/ $//; s/$/ /')"
baseline=$(statuses)

# --- each requirement broken once ---------------------------------------------------------------------

# broken <requirement> <who> <what to break, as shell>
broken() {
  new
  eval "$3"
  run
  check "broken $1 [$3]: missing" missing "$(status "$1")"
  check "broken $1 [$3]: says who" 1 "$(line "$1" | grep -c "\[.*$2.*\]$" || true)"
  check "broken $1 [$3]: exit 1" 1 "$rc"
}
broken repository Josh "edit '' '.archived = true'"
broken "merge lock" Josh "api rules/branches/main '[]'"
broken "merge lock" Josh "edit rules/branches/main '.[0].parameters.required_status_checks[0].integration_id = null'"
broken "merge lock" Josh "edit rulesets/1 '.bypass_actors += [{actor_id: 9, actor_type: \"Integration\"}]'"
broken "merge lock" Josh "tree \"\${FILES[@]/.github\\/workflows\\/owner-approved-trigger.yml}\""
broken "merge lock" Josh "tree \"\${FILES[@]/.github\\/workflows\\/owner-approved.yml}\""
broken "merge lock" Josh "api contents/.github/workflows/owner-approved-trigger.yml \$'name: owner-approved trigger\\non: [pull_request]\\njobs: {}'"
broken "Actions token" Josh "edit actions/permissions/workflow '.default_workflow_permissions = \"write\"'"
broken "tag lock" Josh "edit rulesets '.[1].enforcement = \"disabled\"'"
broken "tag lock" Josh "edit rulesets/2 '.rules |= .[1:]'"
broken "publish environment" Josh "edit environments/release/deployment-branch-policies '.branch_policies[0].type = \"branch\"'"
broken "publish environment" Josh "edit environments '.environments[0].deployment_branch_policy = null'"
broken "publish environment" agent "api contents/.github/workflows/publish.yml \$'on: release\\njobs:\\n  p:\\n    steps: [{run: npm publish}]'"
broken "publish environment" agent "api contents/.github/workflows/publish.yml \$'on: release\\njobs:\\n  a: {environment: release}\\n  p:\\n    steps: [{run: npm publish}]'"
broken SECURITY.md agent "tree \"\${FILES[@]/SECURITY.md}\""
broken SECURITY.md agent "api contents/SECURITY.md 'Who can merge.'"
broken "tiers.toml" Josh "tiers ''"
broken "findings opt-in" Josh "tiers 'fair_game = [\"mill\"]'"
broken "findings lockfiles" agent "tree \"\${FILES[@]}\" svc/uv.lock"
broken "findings lockfiles" agent "tree \"\${FILES[@]}\" Cargo.lock"
broken "findings lockfiles" agent "tree \"\${FILES[@]/package-lock.json}\""
broken "skift project" agent "echo '{}' >\"\$CASE/projects\""
broken "skift project" agent "echo '{\"projects\":[{\"slug\":\"widget\",\"vcs_url\":\"https://github.com/technicalpickles/other\"}]}' >\"\$CASE/projects\""
broken "test command" agent "tree \"\${FILES[@]/package.json}\""
broken "test command" agent "tree \"\${FILES[@]/package-lock.json}\""
broken "test command" agent "api contents/package.json '{}'"
broken "Mac starter" agent "plist other"
broken "Mac starter" agent "rm \"\$CASE\"/home/Library/LaunchAgents/*"
broken "Mac starter" agent "echo 113 >\"\$CASE/launchctl\""
new
plist other widget
run
check "a starter that serves several: ok" ok "$(status "Mac starter")"
new
plist other another
run
check "adding one to the starter keeps the others" 1 \
  "$(line "Mac starter" | grep -c "install-mill-start other another widget," || true)"

# A lock that is there but switched off is not a lock, and the line names it.
new
api rules/branches/main '[]'
edit rulesets '.[0].enforcement = "disabled"'
run
check "disabled lock is named" yes "$(line 'merge lock' | grep -q 'not switched on: main-owner-approved' && echo yes || echo no)"

# --- a repository tested by a mise task -----------------------------------------------------------------

new
tree "${FILES[@]/package.json}" mise.toml
api contents/mise.toml $'[tools]\ngo = "1.26"\n[tasks.test]\nrun = "go test ./..."'
run
check "a mise task named test is a test command" ok "$(status 'test command')"
check "and it says where" 1 "$(line 'test command' | grep -c 'mise run test, declared in mise.toml' || true)"
new
tree "${FILES[@]/package.json}" mise-tasks/test
run
check "so is a file task" ok "$(status 'test command')"
new
tree "${FILES[@]/package.json}" mise.toml
api contents/mise.toml $'[tasks.lint]\nrun = "x"'
run
check "another task is not one" missing "$(status 'test command')"
new
tree "${FILES[@]}" mise.toml
api contents/mise.toml 'not toml ['
run
check "a mise config that isn't TOML" missing "$(status 'test command')"
new
tree "${FILES[@]}" mise.toml
run
check "a mise config that can't be read" unknown "$(status 'test command')"

# --- other locks that hold ----------------------------------------------------------------------------

new
api rules/branches/main '[{"type":"update","ruleset_id":1}]'
run
check "admins-only lock is ok" ok "$(status 'merge lock')"

new
api contents/.github/workflows/owner-approved.yml $'on:\n  workflow_run:\n    workflows: [owner-approved trigger]\njobs:\n  owner-approved-shared:\n    permissions: {statuses: write}\n    uses: technicalpickles/brinestead/.github/workflows/owner-approved.yml@0000000000000000000000000000000000000000'
run
check "a caller of a shared owner-approved workflow is ok" ok "$(status 'merge lock')"

# --- a failed, refused or partial read is unknown -----------------------------------------------------

# Every line is either what it was with a whole read, or unknown. At least one is unknown because of it.
never_wrong() {
  local changed
  changed=$(diff <(echo "$baseline") <(statuses) | sed -n 's/^> //p' || true)
  check "$1: nothing turns ok or missing" "" "$(grep -v '^unknown ' <<<"$changed" || true)"
  check "$1: something turns unknown" yes "$([ -n "$changed" ] && echo yes || echo no)"
  check "$1: not exit 0" 3 "$rc"
}
new
endpoints=$(cd "$CASE/api/$R" && find . -type f | sed 's|^\./||' | sort)
for endpoint in $endpoints; do
  what=${endpoint/#index/the repository}
  new
  rm "$CASE/api/$R/$endpoint"
  run
  never_wrong "no answer for $what"
  # Any text is a whole SECURITY.md, and a broken package.json is the repository's own.
  [[ $endpoint == contents/SECURITY.md || $endpoint == contents/package.json ]] && continue
  new
  printf '{"tru' >"$CASE/api/$R/$endpoint"
  run
  never_wrong "half an answer for $what"
done

new
edit git/trees/main '.truncated = true'
run
never_wrong "a cut-off file list"
new
edit rulesets/1 'del(.bypass_actors)'
run
never_wrong "a ruleset that hides who bypasses it"
new
edit environments '.total_count = 40'
run
never_wrong "a list shorter than its count"
new
rm "$CASE/projects"
run
never_wrong "skift down"
new
echo '{"projects":"nope"}' >"$CASE/projects"
run
never_wrong "skift talking nonsense"
new
echo 1 >"$CASE/launchctl"
run
never_wrong "launchctl refusing"
new
echo 'not toml [' >"$TMP/root/tiers.toml"
run
check "unreadable tiers.toml" "unknown unknown" "$(status tiers.toml) $(status 'findings opt-in')"

new
rm -r "$CASE/api"
run
check "a repository GitHub won't show is unknown, not missing" unknown "$(status repository)"
check "and so is its lock" unknown "$(status 'merge lock')"

# --- several, and usage -------------------------------------------------------------------------------

new
run widget technicalpickles/widget
check "several repositories: a report each" 2 "$(grep -c '^technicalpickles/widget$' <<<"$out")"
check "several repositories: skift is asked once" 1 "$(grep -c '^skift ' "$CASE/calls")"
run 'a/b/c'
check "a bad name is a usage error" 2 "$rc"
run '..'
check "dots are a usage error" 2 "$rc"

# --- what this copies from elsewhere ------------------------------------------------------------------

cjs=$here/../mill/workflows/dependency-alerts/scripts/audit-lockfiles.cjs
check "the lockfiles are the audit's" "" "$(python3 - "$here/mill-repo" "$cjs" <<'PY'
import re, sys
ours, theirs = (open(p).read() for p in sys.argv[1:])
quoted = lambda text, start, end: set(re.findall(r'"([^"]+)"', text[text.index(start):].split(end)[0]))
pairs = [("NPM_LOCKS = ", "}", "locks: [", "]"), ("OTHER_LOCKS = {", "}", "const OTHER = new Set([", "]")]
for a, b, c, d in pairs:
    print(*sorted(quoted(ours, a, b) ^ quoted(theirs, c, d)), end="")
PY
)"
check "the starter's label is the installer's" 1 \
  "$(grep -c '^label=com.technicalpickles.brined-almanac.mill-start$' "$here/install-mill-start")"

if ((fails)); then
  echo "$fails failed"
  exit 1
fi
echo "all passed"
