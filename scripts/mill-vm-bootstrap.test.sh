#!/usr/bin/env bash
set -euo pipefail

# What scripts/mill-vm-bootstrap does on the Mac, against a stub orb: how it creates the VM, and that
# it puts nothing in one with a hole in it. --verify and --drill check the VM itself.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/bin"

cat >"$TMP/bin/orb" <<STUB
#!/usr/bin/env bash
case "\$1" in
  list) cat "$TMP/list" ;;
  info) cat "$TMP/info" ;;
  create) echo "\$*" >>"$TMP/created"; echo "mill-runner running" >"$TMP/list" ;;
  -m)
    # With run-root, root's scripts run here, on the stubs in $TMP/vm.
    if [ -e "$TMP/run-root" ] && [ "\$4 \$5" = "root bash" ]; then export PATH="$TMP/vm:\$PATH"; exec bash "\${@:6}"; fi
    [ "\$5" != ss ] || { echo LISTEN; exit; }
    cat >>"$TMP/scripts"; echo "\$4" >>"$TMP/entered"; printf '%s\n' "\${@: -1}" >>"$TMP/last-args" ;;
  *) exit 1 ;;
esac
STUB
# GitHub's answer for a release, GitHub itself, and nothing served anywhere else.
cat >"$TMP/bin/curl" <<STUB
#!/usr/bin/env bash
case "\$*" in *api.github.com/repos/*/releases/tags/*) echo "\${!#}" >>"$TMP/asked"; cat "$TMP/http" ;; *api.github.com*) exit "\$(cat "$TMP/curl-rc")" ;; *) exit 7 ;; esac
STUB
chmod +x "$TMP/bin/orb" "$TMP/bin/curl"
echo 200 >"$TMP/http"
echo 0 >"$TMP/curl-rc"
export PATH="$TMP/bin:$PATH"

fails=0
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else
    echo "FAIL $1: want [$2] got [$3]"
    fails=$((fails + 1))
  fi
}
# run <orb list> <vm config> [args...]
run() {
  rm -f "$TMP"/{created,entered,scripts,last-args}
  echo "$1" >"$TMP/list"
  printf '{"record":{"config":%s}}' "$2" >"$TMP/info"
  shift 2
  rc=0
  "$here/mill-vm-bootstrap" "$@" </dev/null >"$TMP/out" 2>&1 || rc=$?
}
entered() { if [ -e "$TMP/entered" ]; then tr '\n' ' ' <"$TMP/entered"; fi; }
good='{"isolated":true,"isolate_network":true,"forward_ssh_agent":false}'

run "" "$good"
check "no VM: creates it isolated, network too, with no mounts, then sets up root and mill" \
  "0 create --isolated --isolate-network ubuntu:noble mill-runner|root mill " "$rc $(cat "$TMP/created")|$(entered)"
run "mill-runner running" "$good"
check "VM there: creates nothing" "0 no" "$rc $([ -e "$TMP/created" ] && echo yes || echo no)"

# A pin can be merged before its release is out. The bootstrap stops before it touches anything.
echo 404 >"$TMP/http"
run "" "$good"
check "a pinned release that isn't out: creates nothing, enters nothing" "1 no " \
  "$rc $([ -e "$TMP/created" ] && echo yes || echo no) $(entered)"
check "and says which" "yes" "$(grep -qE 'not released yet: steading-ai/mill v[0-9.]+ steading-ai/skift v[0-9.]+\. Nothing was changed' "$TMP/out" && echo yes || echo no)"
check "it asks about the versions in mise.toml" \
  "$(sed -n 's|^"github:\(.*\)" = "\(.*\)"|https://api.github.com/repos/\1/releases/tags/v\2|p' "$here/../mill/vm/mise.toml")" "$(tail -n2 "$TMP/asked")"
echo 200 >"$TMP/http"

for hole in '{"isolated":false,"isolate_network":true}' '{"isolated":true,"isolate_network":false}' \
  '{"isolated":true,"isolate_network":true,"mounts":[{"source":"/a","destination":"/a"}]}' \
  '{"isolated":true,"isolate_network":true,"forward_ssh_agent":true}'; do
  run "mill-runner running" "$hole"
  check "refuses a VM with $hole" "1 " "$rc $(entered)"
done

run "mill-runner stopped" "$good" --verify
check "--verify: a stopped VM fails" "1 vm running: FAIL" "$rc $(cat "$TMP/out")"
for args in "--try-app" "--try-app x;id" "--try-app a/b" "--nope"; do
  # shellcheck disable=SC2086 # the words are the arguments
  run "mill-runner running" "$good" $args
  check "refuses [$args]" "2 " "$rc $(entered)"
done

# The tick's unit is installed as it is in the checkout, and nothing the bootstrap sends to the VM
# enables or starts it. Only --verify, as mill, tries to start one, and must be refused.
run "mill-runner running" "$good"
unit=$here/../mill/vm/mill-tick@.service
check "installs the tick's unit, root's, 0644" "yes" \
  "$(grep -qxF "/etc/systemd/system/mill-tick@.service 644 $(base64 <"$unit" | tr -d '\n')" "$TMP/last-args" && echo yes || echo no)"
check "never enables or starts a tick" "0" "$(grep -cE 'systemctl[^|;]*(enable|start|restart)[^|;]*mill-tick' "$TMP/scripts" || true)"
check "the tick's unit has nothing to enable it by" "0" "$(grep -c '^\[Install\]' "$unit" || true)"
check "the tick's unit needs its token" "BindsTo=mill-token@%i.service After=mill-token@%i.service" \
  "$(grep -E '^(BindsTo|After)=' "$unit" | tr '\n' ' ' | sed 's/ $//')"
# Each line the tick's safety rests on, once and as written. Without User= the tick runs as root.
for want in User=mill "ExecStart=/opt/brined-almanac/scripts/mill-tick --run --repo %i" KillMode=mixed \
  TimeoutStartSec=6h5min TimeoutStopSec=2min EnvironmentFile=/etc/mill-tick/skift.env \
  Environment=CREDENTIALS_DIRECTORY=/run/mill-token/%i Environment=HOME=/ Type=oneshot \
  Environment=PATH=/usr/local/bin:/usr/bin:/bin \
  Environment=ALMANAC_BUDGET_TRANSCRIPTS=/var/lib/mill-budget; do
  check "the tick's unit has $want" "$want" "$(awk -v key="${want%=*}=" 'index($0, key) == 1' "$unit")"
done

# The box, and that it's up before anything can need it.
for file in "mill-box /usr/local/bin/mill-box 755" "mill-box@.socket /etc/systemd/system/mill-box@.socket 644" \
  "mill-box@.service /etc/systemd/system/mill-box@.service 644" "squid.conf /etc/squid/squid.conf 644" \
  "allowed-hosts /etc/squid/mill-allowed-hosts 644"; do
  check "installs ${file#* }" "yes" \
    "$(grep -qxF "${file#* } $(base64 <"$here/../mill/vm/box/${file%% *}" | tr -d '\n')" "$TMP/last-args" && echo yes || echo no)"
done
check "starts the box's sockets, now and at boot" "systemctl enable --quiet --now mill-box@3128.socket mill-box@8080.socket" \
  "$(grep -E '^systemctl.*mill-box@' "$TMP/scripts")"
check "only mill can use the box's sockets" "SocketUser=mill SocketMode=0600" \
  "$(grep -E '^Socket(User|Mode)=' "$here/../mill/vm/box/mill-box@.socket" | tr '\n' ' ' | sed 's/ $//')"

# mill's store: installed, and started without stopping a run that uses it.
for file in "mill-store.service /etc/systemd/system/mill-store.service" "postgres.conf /etc/postgresql/16/main/conf.d/mill.conf"; do
  check "installs ${file#* }" "yes" \
    "$(grep -qxF "${file#* } 644 $(base64 <"$here/../mill/vm/${file% *}" | tr -d '\n')" "$TMP/last-args" && echo yes || echo no)"
done
check "starts the store, now and at boot" "systemctl enable --quiet --now mill-store.service" \
  "$(grep -E '^[^#]*systemctl (enable|start|restart|stop).*mill-store' "$TMP/scripts")"
check "Postgres opens no port" "listen_addresses = ''" "$(grep -v '^#' "$here/../mill/vm/postgres.conf")"
store=$here/../mill/vm/mill-store.service
for want in User=mill Type=notify Requires=postgresql@16-main.service After=postgresql@16-main.service \
  RuntimeDirectory=mill RuntimeDirectoryMode=0750 WantedBy=multi-user.target \
  "ExecStart=/usr/local/bin/mill serve --socket /run/mill/mill.sock --workflows-root /opt/brined-almanac/mill/workflows"; do
  check "the store's unit has $want" "$want" "$(awk -v key="${want%%=*}=" 'index($0, key) == 1' "$store")"
done
check "the store's unit doesn't name the tick's, which --verify would refuse" 0 "$(grep -cF 'mill-tick@' "$store")"
# Last before the tick, so a stale transcript time doesn't restart it. The + is for root, as the tick is mill's.
check "a tick restarts the store just before it runs" "ExecStartPre=+/usr/bin/systemctl restart mill-store.service" \
  "$(grep -E '^Exec' "$unit" | grep -B1 '^ExecStart=' | head -n1)"

# npm's wait for new versions: root's file, and node's own global npmrc is a link to it.
check "installs npm's settings, root's, 0644" "yes" \
  "$(grep -qxF "/etc/npmrc 644 $(base64 <"$here/../mill/vm/npmrc" | tr -d '\n')" "$TMP/last-args" && echo yes || echo no)"
# shellcheck disable=SC2016 # the script's own text
check "node reads them as its global settings" 1 "$(grep -cF 'ln -sfn /etc/npmrc "$dir/etc/npmrc"' "$TMP/scripts")"

# --verify's root checks, run here against a stub systemctl: a tick that root started, and that
# failed or still runs, starts nothing by itself. An enabled unit does.
mkdir "$TMP/vm"
cat >"$TMP/vm/systemctl" <<STUB
#!/usr/bin/env bash
case "\$1" in
  is-enabled) if [ "\$2" = mill-store.service ]; then cat "$TMP/store-enabled"; else cat "$TMP/enabled"; fi ;;
  is-active) cat "$TMP/store-active" ;;
  list-units) echo "mill-tick@sb.service loaded failed failed mill tick on sb" ;;
esac
STUB
chmod +x "$TMP/vm/systemctl"
touch "$TMP/run-root"
echo enabled >"$TMP/store-enabled"
echo active >"$TMP/store-active"
for enabled in static enabled; do
  echo "$enabled" >"$TMP/enabled"
  run "mill-runner running" "$good" --verify
  case $enabled in static) want="no tick starts by itself: ok" ;; *) want="no tick starts by itself: FAIL mill-tick@sb.service is enabled" ;; esac
  check "--verify with a failed tick loaded and the unit $enabled" "$want" "$(grep '^no tick starts by itself' "$TMP/out")"
done

# A store that's off now, or after the next reboot, fails.
for state in "enabled active" "disabled active" "enabled failed"; do
  echo "${state% *}" >"$TMP/store-enabled"
  echo "${state#* }" >"$TMP/store-active"
  run "mill-runner running" "$good" --verify
  case $state in "enabled active") want="mill's store: ok" ;; *) want="mill's store: FAIL $state, want enabled active" ;; esac
  check "--verify with a store that's $state" "$want" "$(grep "^mill's store" "$TMP/out")"
done

# A curl that fails at everything can't tell a closed port from an open one.
echo 2 >"$TMP/curl-rc"
run "mill-runner running" "$good" --verify
check "--verify with a broken curl on the Mac" "no port served on the Mac: FAIL curl" \
  "$(grep '^no port served on the Mac' "$TMP/out" | cut -c1-36)"
echo 0 >"$TMP/curl-rc"
run "mill-runner running" "$good" --verify
check "--verify with a curl that works" "no port served on the Mac: ok" "$(grep '^no port served on the Mac' "$TMP/out")"

# --verify's checks as mill of what the store holds, on stubs. A workflow saved for one project as well
# would be the one a run takes.
cat >"$TMP/vm/mill" <<STUB
#!/usr/bin/env bash
[ "\$*" = "workflow list --socket /run/mill/mill.sock" ] && cat "$TMP/stored"
STUB
cat >"$TMP/vm/psql" <<STUB
#!/usr/bin/env bash
cat "$TMP/admin"
STUB
chmod +x "$TMP/vm/mill" "$TMP/vm/psql"
mkdir -p "$TMP/workflows"/{dependency-alerts,gated-quick-fix} "$TMP/release/sidecar" "$TMP/release/workflows/quick-fix/skills"/{commit,pr} \
  "$TMP/release/workflows/feature/skills"/{plan,review}
touch "$TMP/workflows/dependency-alerts/workflow.yaml" "$TMP/release/workflows/quick-fix/skills"/{commit,pr}/SKILL.md \
  "$TMP/release/workflows/feature/skills"/{plan,review}/SKILL.md
printf '    skill: quick-fix/commit\n    skill: quick-fix/pr\n    skill: feature/review\n' >"$TMP/workflows/gated-quick-fix/workflow.yaml"
# The step of root's script that borrows them, run twice as two bootstraps would.
sed -n '/^# gated-quick-fix borrows/,/^done/p' "$here/mill-vm-bootstrap" | sed "s|/usr/local/lib/mill-sidecar|$TMP/release/sidecar|" >"$TMP/borrow"
borrow() { checkout=$TMP/checkout bash -euc '. "$1"' _ "$TMP/borrow"; }
borrow && borrow
for lender in "quick-fix|commit pr" "feature|plan review"; do
  name=${lender%|*}
  check "the bootstrap borrows $name's skills alone" "skills|${lender#*|}" \
    "$(cd "$TMP/checkout/mill/workflows/$name" && echo *)|$(cd "$TMP/checkout/mill/workflows/$name/skills" && echo *)"
  mv "$TMP/checkout/mill/workflows/$name" "$TMP/workflows/"
done
# shellcheck disable=SC2016 # the pattern is the script's own text
sed -n '/^stored=\$(mill/,/^if \[ "\$admin"/p' "$here/mill-vm-bootstrap" | sed "s|/opt/brined-almanac/mill/workflows|$TMP/workflows|g; s|/usr/local/lib/mill-sidecar|$TMP/release/sidecar|" >"$TMP/store-checks"
store_checks() {
  printf '%s\n' "$1" >"$TMP/stored"
  echo "$2" >"$TMP/admin"
  PATH="$TMP/vm:$PATH" bash -c 'line() { printf "%s: %s\n" "$1" "$2"; }; . "$1"' _ "$TMP/store-checks" | sed -E 's/: (ok|FAIL).*/ \1/' | tr '\n' '|'
}
both=$'NAME SCOPE\ngated-quick-fix org\ndependency-alerts org'
check "--verify: the repository's workflows, and no rights" "workflows in mill's store ok|quick-fix's skills ok|feature's skills ok|no admin rights in Postgres ok|" "$(store_checks "$both" f)"
check "--verify: one is missing" "workflows in mill's store FAIL|quick-fix's skills ok|feature's skills ok|no admin rights in Postgres ok|" "$(store_checks "${both%$'\n'*}" f)"
check "--verify: one is there for a project too" "workflows in mill's store FAIL|quick-fix's skills ok|feature's skills ok|no admin rights in Postgres ok|" \
  "$(store_checks "$both"$'\ngated-quick-fix project:sb' f)"
check "--verify: the store doesn't answer" "workflows in mill's store FAIL|quick-fix's skills ok|feature's skills ok|no admin rights in Postgres ok|" "$(store_checks "" f)"
check "--verify: mill may make roles" "workflows in mill's store ok|quick-fix's skills ok|feature's skills ok|no admin rights in Postgres FAIL|" "$(store_checks "$both" t)"

check "--verify: quick-fix itself is in the store" "workflows in mill's store FAIL|quick-fix's skills ok|feature's skills ok|no admin rights in Postgres ok|" \
  "$(store_checks "$both"$'\nquick-fix org' f)"
skills_verdict() { store_checks "$both" f | tr '|' '\n' | sed -n "s/^quick-fix's skills //p"; }
rm "$TMP/release/workflows/feature/skills/review/SKILL.md"
check "--verify: the release lacks the review skill" FAIL \
  "$(store_checks "$both" f | tr '|' '\n' | sed -n "s/^feature's skills //p")"
touch "$TMP/release/workflows/feature/skills/review/SKILL.md"
rm "$TMP/release/workflows/quick-fix/skills/pr/SKILL.md"
check "--verify: the release lacks a borrowed skill" FAIL "$(skills_verdict)"
touch "$TMP/release/workflows/quick-fix/skills/pr/SKILL.md"
mv "$TMP/workflows/quick-fix" "$TMP/unborrowed"
check "--verify: the skills aren't there" FAIL "$(skills_verdict)"
cp -RL "$TMP/unborrowed" "$TMP/workflows/quick-fix"
check "--verify: a copy, which a mill upgrade would leave behind" FAIL "$(skills_verdict)"

# --verify's checks as mill of npm's wait. The stub npm reads the test registry's own dates, waits as many
# days as $TMP/npm-wait says, and minds the exclusion unless $TMP/npm-no-exclude is there.
cat >"$TMP/vm/npm" <<STUB
#!/usr/bin/env python3
import calendar, json, sys, time, urllib.request
from pathlib import Path
TMP = Path("$TMP")
STUB
cat >>"$TMP/vm/npm" <<'STUB'
args = sys.argv[2:]
flags = dict(a.split("=", 1) for a in args if "=" in a)
name, _, asked = next(a for a in args if not a.startswith("--")).partition("@")
days = int((TMP / "npm-wait").read_text())
if flags.get("--min-release-age-exclude") == name and not (TMP / "npm-no-exclude").exists():
    days = 0
at = json.load(urllib.request.urlopen(flags["--registry"] + name))["time"]
age = lambda v: (time.time() - calendar.timegm(time.strptime(at[v], "%Y-%m-%dT%H:%M:%S.000Z"))) / 86400
old = [v for v in sorted(at) if age(v) >= days and asked in ("", v)]
if not old:
    sys.exit("npm error code ETARGET\nnpm error notarget No matching version found")
json.dump({"packages": {f"node_modules/{name}": {"version": old[-1]}}}, open("package-lock.json", "w"))
STUB
printf '#!/bin/sh\nshift\nexec "$@"\n' >"$TMP/vm/timeout"
chmod +x "$TMP/vm/npm" "$TMP/vm/timeout"
sed -n "/^# npm's wait, as the model meets it/,/^rm -rf \"\$registry\"/p" "$here/mill-vm-bootstrap" >"$TMP/wait-checks"
# shellcheck disable=SC2016 # the inner script's own text
wait_checks() {
  echo "$1" >"$TMP/npm-wait"
  PATH="$TMP/vm:$PATH" bash -c 'line() { printf "%s: %s\n" "$1" "$2"; }; . "$1"' _ "$TMP/wait-checks" 2>/dev/null | tr '\n' '|'
}
waits="npm waits 7 days for a new version" takes="npm takes a newer one it's told to"
check "--verify: npm waits 7 days" "$waits: ok|$takes: ok|" "$(wait_checks 7)"
check "--verify: npm doesn't wait" "$waits: FAIL want [1.0.0 ETARGET] got [1.0.1 1.0.1]|$takes: ok|" "$(wait_checks 0)"
check "--verify: npm waits 5 days" "$waits: FAIL want [1.0.0 ETARGET] got [1.0.1 1.0.1]|$takes: ok|" "$(wait_checks 5)"
check "--verify: npm waits 9 days" "$waits: FAIL want [1.0.0 ETARGET] got [ETARGET ETARGET]|$takes: ok|" "$(wait_checks 9)"
touch "$TMP/npm-no-exclude"
check "--verify: npm has no exception" "$waits: ok|$takes: FAIL want [1.0.1] got [ETARGET]|" "$(wait_checks 7)"

# The VM's tailnet node and the opening for skift, on stubs, with the VM's paths moved under $TMP/root.
root=$TMP/root
mkdir -p "$root"
in_root() { sed "s#/root/[.]#$root/.#g; s#/etc/#$root/etc/#g; s#-o root -g root ##"; }
cat >"$TMP/vm/tailscale" <<STUB
#!/usr/bin/env bash
case "\$1 \$2" in
  "status --json") cat "$TMP/tailnet" ;;
  "debug prefs") cat "$TMP/prefs" ;;
  *) echo "\$*" >>"$TMP/tailscale-calls"; [ "\$1" != up ] || cp "$TMP/joined" "$TMP/tailnet" ;;
esac
STUB
printf '#!/bin/sh\ncat "%s"\n' "$TMP/loaded" >"$TMP/vm/nft"
printf '#!/bin/sh\ncat "%s"\n' "$TMP/wanted" >"$TMP/vm/unshare"
# shellcheck disable=SC2016 # the stub's own text
printf '#!/bin/sh\n[ -e "$3" ] && echo root 644\n' >"$TMP/vm/stat"
chmod +x "$TMP/vm"/{tailscale,nft,unshare,stat}
# shellcheck disable=SC2016,SC2028 # the scripts' own text
{
  echo 'set -euo pipefail; user=mill; say() { printf "%s\n" "$*"; }'
  sed -n '/^# put <path> <mode>/,/^}/p; /^load_firewall() {/,/^# Root.s checkout/p' "$here/mill-vm-bootstrap" | in_root
} >"$TMP/join"
# shellcheck disable=SC2016,SC2028
{
  echo 'set -uo pipefail; line() { printf "%s: %s\n" "$1" "$2"; }'
  sed -n '/^# What the files load/,/^\[ ! -e .*tailscale-authkey/p; /^if \[ ! -e "\$address" \]/,/^else line "skift address"/p' "$here/mill-vm-bootstrap" | in_root
} >"$TMP/tailnet-checks"
join() { rc=0; PATH="$TMP/vm:$PATH" bash "$TMP/join" >"$TMP/out" 2>&1 || rc=$?; }
verify() { PATH="$TMP/vm:$PATH" bash "$TMP/tailnet-checks" 2>&1; }
verdict() { verify | sed -n "s/^$1: //p"; }
# node <tag> <peers>
peer() { printf '"%s": {"HostName": "%s", "Tags": ["%s"], "TailscaleIPs": ["%s", "fd7a::1"]}' "$1" "$1" "$2" "$3"; }
node() { printf '{"BackendState": "Running", "Self": {"Tags": ["%s"]}, "Peer": {%s}}' "$1" "$2"; }
fresh() {
  rm -rf "$root" "$TMP/tailscale-calls"
  mkdir -p "$root/etc/mill-token" "$root/etc/mill-tick"
  echo '{"BackendState": "NeedsLogin"}' >"$TMP/tailnet"
  echo '{"NetfilterMode": 0, "CorpDNS": false, "RouteAll": false, "ShieldsUp": true, "RunSSH": false}' >"$TMP/prefs"
  echo "policy drop" >"$TMP/loaded"
  cp "$TMP/loaded" "$TMP/wanted"
}
opening='oifname "tailscale0" meta skuid mill ip daddr 100.64.0.9 tcp dport 80 accept'
key=$root/etc/mill-token/tailscale-authkey
files() { (cd "$root/etc" && find . -type f | sort | tr '\n' ' '); }

fresh
join
check "no auth key: joins nothing, opens nothing" "0  " "$rc $(cat "$TMP/tailscale-calls" 2>/dev/null) $(files)"
check "--verify, before the tailnet" "none|pending: Josh|pending: Josh" \
  "$(verdict "firewall exceptions")|$(verdict "tailnet node")|$(verdict "skift address")"

fresh
echo secret >"$key"
node tag:mill "$(peer skift tag:skift 100.64.0.9)" >"$TMP/joined"
join
check "an auth key: joins and removes the key" "0 no" "$rc $([ -e "$key" ] && echo yes || echo no)"
check "tailscaled leaves the firewall, DNS and routes alone, and lets nothing in" \
  "up --timeout=60s --auth-key=file:$key --hostname=mill-runner --netfilter-mode=off --accept-dns=false --accept-routes=false --shields-up=true --ssh=false" \
  "$(cat "$TMP/tailscale-calls")"
check "opens skift's address for mill, on the tailnet interface" "$opening" "$(cat "$root/etc/nftables.d/skift.nft")"
check "and gives the tick the same address" "SKIFT_ADDRESS=http://100.64.0.9" "$(cat "$root/etc/mill-tick/skift.env")"
check "--verify, after" "" "$(verify | grep -vE ': ok')"
join
check "again: sets the node's settings, joins nothing" "0 set" "$rc $(tail -n1 "$TMP/tailscale-calls" | cut -d' ' -f1)"

echo "ip daddr 10.0.0.1 accept" >"$root/etc/nftables.d/other.nft"
check "--verify: a second opening" FAIL "$(verdict "firewall exceptions" | head -n1 | cut -d' ' -f1)"
rm "$root/etc/nftables.d/other.nft"
echo "older rules, policy drop" >"$TMP/loaded"
check "--verify: older rules still loaded" FAIL "$(verdict firewall | cut -d' ' -f1)"
printf 'policy drop\ntable ip filter {\n}\ntable ip6 nat {\n}\n' >"$TMP/loaded"
check "--verify: empty tables, as tailscaled leaves them" ok "$(verdict firewall)"
printf 'policy drop\ntable ip nat {\n\tchain out {\n\t}\n}\n' >"$TMP/loaded"
check "--verify: a table with a chain in it" FAIL "$(verdict firewall | cut -d' ' -f1)"
echo >"$TMP/loaded"
check "--verify: no rules loaded" "FAIL not loaded" "$(verdict firewall)"
cp "$TMP/wanted" "$TMP/loaded"
sed 's/"NetfilterMode": 0/"NetfilterMode": 2/' "$TMP/prefs" >"$TMP/prefs2" && mv "$TMP/prefs2" "$TMP/prefs"
check "--verify: tailscaled manages the firewall" FAIL "$(verdict "tailnet settings" | cut -d' ' -f1)"
node tag:mill "$(peer skift tag:skift 100.64.0.9), $(peer laptop tag:other 100.64.0.2)" >"$TMP/tailnet"
check "--verify: another machine in sight" "FAIL laptop" "$(verdict "no tailnet machine but skift")"
node tag:skift "$(peer skift tag:skift 100.64.0.9)" >"$TMP/tailnet"
check "--verify: another tag" "FAIL tagged [tag:skift], want tag:mill" "$(verdict "tailnet node")"

# An untagged key makes a node that acts as a person.
fresh
echo secret >"$key"
echo '{"BackendState": "Running", "Self": {}, "Peer": {}}' >"$TMP/joined"
join
check "a key without the tag: logs out, removes the key, opens nothing" "1 logout " \
  "$rc $(tail -n1 "$TMP/tailscale-calls") $(files)"
for peers in "" "$(peer a tag:skift 100.64.0.9), $(peer b tag:skift 100.64.0.8)"; do
  fresh
  node tag:mill "$peers" >"$TMP/tailnet"
  join
  check "not one skift in sight: opens nothing" "0 " "$rc $(files)"
done

# Which principal the VM is, by what skift says to a patch that can't succeed.
cat >"$TMP/vm/skift" <<STUB
#!/usr/bin/env bash
case "\$*" in *"project list") cat "$TMP/projects" ;; *) cat >/dev/null; cat "$TMP/answer" >&2; exit 1 ;; esac
STUB
printf '#!/bin/sh\nshift\nexec "$@"\n' >"$TMP/vm/timeout"
chmod +x "$TMP/vm/skift" "$TMP/vm/timeout"
# shellcheck disable=SC2016,SC2028
{
  echo 'line() { printf "%s: %s\n" "$1" "$2"; }'
  sed -n '/^if \[ -e \/etc\/mill-tick\/skift.env \]/,/^else line "reads skift"/p' "$here/mill-vm-bootstrap" | in_root
} >"$TMP/principal-checks"
principal() { echo "$1" >"$TMP/projects"; echo "$2" >"$TMP/answer"; PATH="$TMP/vm:$PATH" bash "$TMP/principal-checks" 2>&1 | cut -c1-60 | tr '\n' '|'; }
some='{"projects": [{"slug": "sb"}]}'
fresh
check "--verify: no address yet" "reads skift: pending: Josh|" "$(principal "$some" '{}')"
echo "SKIFT_ADDRESS=http://100.64.0.9" >"$root/etc/mill-tick/skift.env"
check "--verify: an agent" "reads skift: ok|can't answer skift's gates: ok|" "$(principal "$some" '{"code":"permission_denied"}')"
check "--verify: a person" "reads skift: ok|can't answer skift's gates: FAIL skift takes this VM for a p|" \
  "$(principal "$some" '{"code":"not_found"}')"
check "--verify: a node skift doesn't know" 'reads skift: FAIL {"code":"unauthenticated"}|can'"'"'t answer skift'"'"'s gates: FAIL {"code":"unauthenticated"}|' \
  "$(principal '{"code":"unauthenticated"}' '{"code":"unauthenticated"}')"

[ "$fails" -eq 0 ] || exit 1
