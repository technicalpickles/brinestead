# shellcheck shell=bash
# The two prod stacks, and what the scripts that work on them share. Sourced, never run.
# select_stack rust|go sets what differs between them, as stack_* variables.
# shellcheck disable=SC2034
select_stack() {
  case $1 in
    rust)
      # What a printed command needs to name this stack.
      stack_flag=--rust
      stack_runbook=docs/runbooks/prod-on-the-mac.md
      stack_project=brined-almanac-prod
      stack_file=compose.prod.yaml
      stack_state_var=BRINED_ALMANAC_STATE
      stack_state_default=$HOME/.local/share/brined-almanac
      stack_image=brined-almanac
      stack_puller_image=brined-almanac-puller
      stack_containerfile=Containerfile
      # Its database, and the role that owns it.
      stack_db=almanac
      # Its newest migration. sqlx keeps the broker log's in the same table, from 20000000000001 up.
      stack_migration_sql='select coalesce(max(version), 0) from _sqlx_migrations where version < 20000000000000'
      ;;
    go)
      stack_flag=--go
      stack_runbook=docs/runbooks/go-prod.md
      stack_project=brined-almanac-go-prod
      stack_file=compose.go.prod.yaml
      stack_state_var=BRINED_ALMANAC_GO_STATE
      stack_state_default=$HOME/.local/share/brined-almanac-go
      stack_image=brined-almanac-go
      # The Rust stack's puller fills the directories both stacks read.
      stack_puller_image=''
      stack_containerfile=go.Containerfile
      stack_db=brined_almanac_go
      # goose keeps the broker log's versions apart, in deliveries_schema_version.
      stack_migration_sql='select coalesce(max(version_id), 0) from store_schema_version where is_applied'
      ;;
  esac
}

# inside DIR PARENT: DIR, an absolute path, is PARENT or under it. -ef compares inodes, so a symlink
# or another letter case cannot hide it.
inside() {
  local dir=$1
  while [[ ! $dir -ef $2 ]]; do
    [[ $dir != / ]] || return 1
    dir=$(dirname "$dir")
  done
}

# live_stack RUST-STATE-DIR: which stack is meant to file for real. scripts/switch writes it to
# live-stack there, as rust, go, or switching-to-<one>, and then the id of the switch that did it.
# Mid-switch the id of the one before follows. No file means rust.
live_stack() {
  local live=''
  if [[ -e $1/live-stack ]]; then
    read -r live _ <"$1/live-stack" || true
    echo "${live:-unreadable}"
  else
    echo rust
  fi
}

# live_go PROJECT [-a]: prints the id of a running Go almanac that files for real, and nothing for
# one that is a read-only dry run. With -a, of a stopped one too, which would file if started. The
# template prints an x per setting, never the environment, which holds the tokens. Fails when docker
# cannot say.
live_go() {
  local id marks
  for id in $(docker ps -q ${2:+"$2"} --filter "label=com.docker.compose.project=$1" --filter label=com.docker.compose.service=almanac || echo failed); do
    [[ $id != failed ]] || return 1
    marks=$(docker inspect --format '{{range .Config.Env}}{{if or (eq . "ALMANAC_MODE=live") (eq . "ALMANAC_READ_ONLY=0")}}x{{end}}{{end}}' "$id") || return 1
    [[ $marks != xx ]] || echo "$id"
  done
}

# take_lock FILE FD: this script has the lock for as long as it, or anything it started, has FD open.
# It fails when another process has it, with that one's pid in $lock_holder.
#
# The lock is a flock on the open file, which the kernel frees when the last process that has it open
# is gone. So a killed run leaves none behind, but a docker command it started keeps it until that is
# done too. A script that inherits FD has the lock already. The file stays: deleting it would let two
# processes lock two files of that name. macOS has no flock command, so this goes through perl.
#
# Whatever is meant to outlive the script has to be started with FD closed.
lock_fd() {
  # Exits 3 when FD is not open on FILE.
  perl -e 'use Fcntl ":flock";
    my ($file, $fd, $pid) = @ARGV;
    open(my $lock, ">>&=", $fd) or exit 3;
    my @open = stat $lock; my @named = stat $file;
    exit 3 unless @named && "@open[0, 1]" eq "@named[0, 1]";
    flock($lock, LOCK_EX | LOCK_NB) or exit 1;
    truncate $lock, 0; syswrite $lock, "$pid\n"; exit 0' "$1" "$2" $$
}
take_lock() {
  local rc=0
  lock_holder=''
  lock_fd "$1" "$2" || rc=$?
  if ((rc == 3)); then
    eval "exec $2>>\"\$1\"" || return 1
    rc=0
    lock_fd "$1" "$2" || rc=$?
  fi
  ((rc)) || return 0
  [[ $rc != 1 ]] || lock_holder=$(<"$1") lock_holder=${lock_holder:-unknown}
  return 1
}

# take_switch_lock RUST-STATE-DIR: held by a switch, by a restore, and by a live deploy from its last
# look at the other stack until it ends, so none acts on what another is changing. It is on descriptor
# 9, which the deploy that scripts/switch calls inherits.
take_switch_lock() {
  switch_lock=$1/switch.flock
  take_lock "$switch_lock" 9
}
switch_lock_refusal() {
  if [[ -n $lock_holder ]]; then
    echo "a switch, a restore or another live deploy is running, as process $lock_holder or, if that is gone, as a command it started, which lsof $switch_lock lists"
  else
    echo "could not take the lock $switch_lock"
  fi
}

# reserve_port FIRST FD: sets reserved_port to the first loopback port from there on that is free and
# that no other rehearsal or drill on this machine has reserved, since they bind theirs only after a
# build. It is this script's until it ends. The lock is in /tmp, because TMPDIR can differ between
# sessions.
reserve_port() {
  for ((reserved_port = $1; reserved_port < $1 + 100; reserved_port++)); do
    take_lock "${port_locks:-/tmp}/brined-almanac-port-$reserved_port.flock" "$2" || continue
    nc -z 127.0.0.1 "$reserved_port" 2>/dev/null || return 0
  done
  echo "no free port from $1 to $((reserved_port - 1))" >&2
  return 1
}

# shares_rust_state DIR RUST_DIR...: the Go state dir DIR, or its backups dir, is one of these Rust
# state dirs or its backups dir, or is inside one. Both stacks name a day's dump almanac-<date>.sql,
# so one would take the other's for its own.
shares_rust_state() {
  local own=$1 dir rust
  shift
  for dir in "$own" "$own/backups"; do
    [[ -d $dir ]] || continue
    # A dir that cannot be entered cannot be ruled out, so it counts as shared.
    dir=$(cd "$dir" && pwd -P) || return 0
    for rust in "$@"; do
      if inside "$dir" "$rust" || inside "$dir" "$rust/backups"; then return 0; fi
    done
  done
  return 1
}
