#!/bin/bash
# End-to-end single-host build (US-005): a local Conary repository holding the
# build requirements as Warren's Fedora 45 capsules, rmake-server as root on a
# Unix socket, a one-C-file recipe built in a chroot, committed, listed by
# conary rq.  Prints "E2E <key>: <value>" lines that test_e2e.py checks.
#
#   cd <conary checkout> && devenv/run-rmake --root bash /rmake/rmake_test/e2e/driver.sh </dev/null
#   cd <conary checkout> && devenv/run-rmake --root env E2E_REPO=hosted \
#       bash /rmake/rmake_test/e2e/driver.sh </dev/null
#
# E2E_REPO=local (default) builds against a repository started here.
# E2E_REPO=hosted builds against Warren's hosted repository (the conary-repo VM,
# https://host.docker.internal:8443/conary/, CA and admin password in
# /distro/work/repo-vm/): the runtime build requirements come from the capsules
# on localhost@bootstrap:fc45, the toolchain (gcc, make, binutils, glibc-devel,
# ...) from localhost@bootstrap:fc45-devel, which prep-hosted-toolchain.sh
# fills, the result is committed to localhost@rmake:e2e, and the support troves
# (conary, conary-policy) to localhost@rmake:support.  The fc45 label and
# group-bootstrap are only read: the run checks that both are unchanged.
# Credentials stay in 0600 files in the
# container's /tmp and are removed at exit.  Exit status 77: the hosted
# repository, or its files, are not there.
#
# Needs root and CAP_SYS_ADMIN (chroothelper unshares and mounts).  All state is
# under $E2E_STATE (default /build/rmake-e2e, the container's named volume) except
# the rMake server's own directories, which stay in the container.  Warren's
# scripts are used unmodified, with their own state directory and port, so
# Warren's /build/bootstrap repository (port 17710) is never touched.
set -euo pipefail

E2E=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
RMAKE_SRC=$(cd "$E2E/../.." && pwd)
DISTRO=${DISTRO:-/distro}
E2E_STATE=${E2E_STATE:-/build/rmake-e2e}
E2E_REPO=${E2E_REPO:-local}
case $E2E_REPO in local|hosted) ;; *) echo "driver: E2E_REPO must be local or hosted" >&2; exit 2;; esac
export REPO_PORT=17720
WORK=$E2E_STATE/work
POLICY_SRC=${POLICY_SRC:-/policy}
export PYTHONPATH=/src:$RMAKE_SRC
export PYTHONDONTWRITEBYTECODE=1

BUS_PORT=50900
NODE_NAME=e2e-node
say() { echo "E2E $1: $2"; }
dump_logs() {
    local f
    for f in /var/log/rmake/*.log /var/log/rmake/*.out; do
        [ -s "$f" ] || continue
        case $f in */repos.log|*/messagebus.log|*/xmlrpc.log) continue;; esac
        # the proxy is the TLS endpoint of the hosted mode: its log tells why
        [ "$E2E_REPO" = hosted ] || case $f in */proxy.log) continue;; esac
        echo "---- $f (tail)" >&2
        tail -n 40 "$f" >&2
    done
}
die() {
    echo "driver: $*" >&2
    dump_logs
    # E2E_HOLD=1: keep the container for docker exec while debugging
    [ -z "${E2E_HOLD:-}" ] || sleep 3000
    exit 1
}
log() { echo "driver: $*" >&2; }

[ "$(id -u)" = 0 ] || die "run as root (devenv/run-rmake --root)"
grep -q '^CapEff:.*' /proc/self/status
capeff=$(awk '/^CapEff:/ {print $2}' /proc/self/status)
[ $(( (0x$capeff >> 21) & 1 )) = 1 ] || die "CAP_SYS_ADMIN missing (use devenv/run-rmake)"
[ -d "$DISTRO" ] || die "$DISTRO (warren checkout) is not mounted"
getent passwd rmake rmake-chroot >/dev/null || die "users rmake and rmake-chroot are missing from the image"

# ---- hosted mode: the repository VM's files and its port ---------------------
REPO_URL=${REPO_URL:-https://host.docker.internal:8443/conary/}
VM_DIR=$DISTRO/work/repo-vm
CA=$VM_DIR/ca.crt
PWFILE=$VM_DIR/admin-password
WRONG_CA=/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem
BOOTSTRAP_LABEL=localhost@bootstrap:fc45
DEVEL_LABEL=localhost@bootstrap:fc45-devel
if [ "$E2E_REPO" = hosted ]; then
    for f in "$CA" "$PWFILE"; do
        [ -s "$f" ] || { echo "driver: $f is missing or empty; on the host run warren's repo-vm.sh up" >&2; exit 77; }
    done
    [ -s "$WRONG_CA" ] || die "$WRONG_CA (the system CA bundle) is missing"
    # only an unreachable repository skips: a TLS or login failure later is a failure
    python3 - "$REPO_URL" <<'PY' || { echo "driver: the hosted repository $REPO_URL does not accept connections" >&2; exit 77; }
import socket, sys, urllib.parse
u = urllib.parse.urlsplit(sys.argv[1])
socket.create_connection((u.hostname, u.port or 443), timeout=5).close()
PY
fi

mkdir -p "$E2E_STATE"
SCRATCH=$(mktemp -d /tmp/rmake-e2e.XXXXXX)
SERVER_PID=
NODE_PID=
SAMPLER_PID=
TAP_PID=
BOOT_TMP=
if [ "$E2E_REPO" = hosted ]; then
    # repo_render_config writes the admin password into $BOOT/conaryrc: the
    # container's /tmp, never the /build volume
    BOOT_TMP=$(mktemp -d /tmp/rmake-e2e-boot.XXXXXX)
    export BOOT=$BOOT_TMP REPO_MODE=hosted REPO_URL REPO_CA=$CA REPO_PWFILE=$PWFILE
else
    export BOOT=$E2E_STATE/bootstrap
fi
. "$DISTRO/lib/repo.sh"

stop_rmake() {
    local pid
    [ -z "$TAP_PID" ] || kill -TERM -- "-$TAP_PID" 2>/dev/null || true
    TAP_PID=
    for pid in $NODE_PID $SERVER_PID; do
        kill -TERM -- "-$pid" 2>/dev/null || true
        for _ in $(seq 30); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
        kill -KILL -- "-$pid" 2>/dev/null || true
    done
    NODE_PID=
    SERVER_PID=
}

# kill_node_leftovers: after the node was killed, no process may keep a chroot
# as its root and no mount may stay below /var/rmake/chroots
kill_node_leftovers() {
    local p
    for p in /proc/[0-9]*; do
        case $(readlink "$p/root" 2>/dev/null) in
            /var/rmake/chroots/*) kill -KILL "${p#/proc/}" 2>/dev/null || true;;
        esac
    done
    sleep 1
    umount -R /var/rmake/chroots 2>/dev/null || true
}

cleanup() {
    local rc=$?
    set +e
    [ -z "$SAMPLER_PID" ] || kill -TERM -- "-$SAMPLER_PID" 2>/dev/null
    stop_rmake
    repo_stop
    # leftover chroot mounts would make the removal of /var/rmake follow them
    umount -R /var/rmake/chroots 2>/dev/null
    rm -rf "$SCRATCH"
    [ -z "$BOOT_TMP" ] || rm -rf "$BOOT_TMP"
    exit $rc
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# ---- 1. the repository: capsules, conary, conary-policy ----------------------
# Conary refuses to cook as root: prepare it as the owner of the state directory.
owner=$(stat -c %u:%g "$E2E_STATE")
[ "${owner%%:*}" != 0 ] || die "$E2E_STATE is owned by root; chown it to the invoking user"
as_owner() {
    setpriv --reuid "${owner%%:*}" --regid "${owner##*:}" --clear-groups \
        env E2E_STATE="$E2E_STATE" DISTRO="$DISTRO" POLICY_SRC="$POLICY_SRC" HOME=/tmp "$@"
}
# the bootstrap label as the hosted repository lists it, packages and groups
bootstrap_snapshot() {
    as_owner bash "$E2E/prep-hosted.sh" rq --full-versions --flavors \
        --install-label "$BOOTSTRAP_LABEL" > "$1"
}
# group-bootstrap and everything it contains, as the hosted repository lists it
group_snapshot() {
    as_owner bash "$E2E/prep-hosted.sh" rq --full-versions --flavors --troves \
        "group-bootstrap=$BOOTSTRAP_LABEL" > "$1"
}
if [ "$E2E_REPO" = hosted ]; then
    chown "$owner" "$BOOT"
    chmod 0700 "$BOOT"
    # the very first thing: what the bootstrap label holds before any write
    bootstrap_snapshot "$SCRATCH/bootstrap.before" 2> "$SCRATCH/bootstrap.err" || {
        cat "$SCRATCH/bootstrap.err" >&2; die "cannot list $BOOTSTRAP_LABEL on the hosted repository"; }
    [ -s "$SCRATCH/bootstrap.before" ] || die "$BOOTSTRAP_LABEL lists no troves: no capsules in the hosted repository"
    group_snapshot "$SCRATCH/group.before" 2> "$SCRATCH/bootstrap.err" || {
        cat "$SCRATCH/bootstrap.err" >&2; die "cannot list group-bootstrap on the hosted repository"; }
    [ -s "$SCRATCH/group.before" ] || die "group-bootstrap is not on $BOOTSTRAP_LABEL"
    # the toolchain goes on its own label, after both snapshots
    as_owner bash "$E2E/prep-hosted-toolchain.sh" >&2 || die "committing the toolchain to $DEVEL_LABEL failed"
    as_owner bash "$E2E/prep-hosted.sh" prep >&2 || die "preparing the hosted repository failed"
    say repository "hosted $REPO_URL"
else
    chown -R "$owner" "$E2E_STATE"
    as_owner bash "$E2E/prep-repo.sh" >&2 || die "preparing the repository failed"
    repo_init
    repo_start
    say repository "$(repo_conary rq --labels | grep -c "$REPO_LABEL") troves on $REPO_LABEL"
fi

# ---- 2. the rMake server -----------------------------------------------------
# Start from empty server state. The local and hosted modes both call their
# repository "localhost", so an internal repository, job database or cache
# left by the other mode in the same container points at the wrong upstream
# (a shadow whose history names troves the new upstream lacks: File Stream
# Missing). These directories are container-local.
umount -R /var/rmake/chroots 2>/dev/null || true
rm -rf /var/rmake /var/log/rmake /var/lib/rmake /srv/rmake
for d in /var/rmake /var/log/rmake /var/lib/rmake /srv/rmake /usr/libexec/rmake; do
    mkdir -p "$d"
done
chown rmake:rmake /var/rmake /var/log/rmake /var/lib/rmake /srv/rmake
chmod 0700 /var/rmake
# the build node insists on these, owned by rmake and mode 0700
for d in /var/rmake/chroots /var/rmake/archive /var/rmake/tmp; do
    install -d -o rmake -g rmake -m 0700 "$d"
done
# chroothelper must be setuid root and runnable by the rmake user only; it
# drops to rmake-chroot itself.  Installed in the container's own filesystem,
# never on the bind mount.
install -o root -g rmake -m 4750 "$RMAKE_SRC/commands/chroothelper" /usr/libexec/rmake/chroothelper
install -o root -g root -m 0755 "$RMAKE_SRC/commands/gen-cert.sh" /usr/libexec/rmake/gen-cert.sh

# Conary's configuration files where Conary looks for them (the rMake client
# and server read archDirs, useDirs and the rest from the default /etc/conary)
mkdir -p /etc/conary
cp -R /src/config/arch /src/config/use /src/config/components /src/config/site /etc/conary/
cp /src/config/macros /etc/conary/macros
find /etc/conary -name Makefile -delete

# The client and server configuration.  The repository password goes into
# 0600 files, written with builtins only: never into argv, never echoed.
umask 077
if [ "$E2E_REPO" = hosted ]; then
    PW=$(<"$PWFILE")
    [ -n "$PW" ] || die "$PWFILE is empty"
    # one-line pattern file for grep -f, trailing newline stripped (an empty
    # line would match everything)
    printf '%s\n' "$PW" > "$SCRATCH/pattern"
    # write_client_rc CA: the rMake client config
    write_client_rc() {
        cat > "$SCRATCH/rmakerc" <<RC
rmakeUrl            unix:///var/lib/rmake/socket
buildLabel          localhost@rmake:e2e
# the conary built from this checkout comes first: the hosted one predates it;
# the toolchain label is last, so a runtime name always resolves to fc45
installLabelPath    localhost@rmake:support $BOOTSTRAP_LABEL $DEVEL_LABEL
resolveTroves       []
repositoryMap       localhost $REPO_URL
trustedCerts        $1
# the client loads the recipe on this host, which has no installed policy
policyDirs          $POLICY_SRC/policy
enforceManagedPolicy False
buildFlavor         is: $REPO_ARCH
flavor              is: $REPO_ARCH
name                rMake End To End
contact             e2e@example.invalid
RC
        printf 'user                localhost admin %s\n' "$PW" >> "$SCRATCH/rmakerc"
    }
    # write_server_rc CA: the static settings plus the CA the proxy trusts and
    # the repository user
    write_server_rc() {
        printf 'includeConfigFile   %s\n' "$E2E/serverrc-hosted" > "$SCRATCH/serverrc"
        printf 'trustedCerts        %s\n' "$1" >> "$SCRATCH/serverrc"
        printf 'reposUser           localhost admin %s\n' "$PW" >> "$SCRATCH/serverrc"
    }
    write_client_rc "$CA"
    write_server_rc "$CA"
    SERVER_RC=$SCRATCH/serverrc
else
    cat > "$SCRATCH/rmakerc" <<RC
rmakeUrl            unix:///var/lib/rmake/socket
buildLabel          localhost@rmake:e2e
installLabelPath    $REPO_LABEL localhost@rmake:support
resolveTroves       []
repositoryMap       localhost http://127.0.0.1:$REPO_PORT/conary/
user                localhost $REPO_USER $(cat "$BOOT/etc/password")
# the client loads the recipe on this host, which has no installed policy
policyDirs          $POLICY_SRC/policy
enforceManagedPolicy False
buildFlavor         is: $REPO_ARCH
flavor              is: $REPO_ARCH
name                rMake End To End
contact             e2e@example.invalid
RC
    # the job database keeps no credentials: the server supplies the
    # repository user to the builds (reposUser), the client's own is for
    # its own use
    printf 'includeConfigFile   %s\n' "$E2E/serverrc" > "$SCRATCH/serverrc"
    printf 'reposUser           localhost %s %s\n' "$REPO_USER" "$(<"$BOOT/etc/password")" >> "$SCRATCH/serverrc"
    SERVER_RC=$SCRATCH/serverrc
fi
umask 022
mkdir -p "$SCRATCH/job"
cp "$E2E/hello.recipe" "$E2E/hello.c" "$SCRATCH/job/"
chmod 0755 "$SCRATCH" "$SCRATCH/job"

# rmake COMMAND ARGS...: the client against the server above.  The config
# options belong after the command name.
rmake() {
    local cmd=$1
    shift
    (cd "$SCRATCH/job" && HOME=$SCRATCH timeout "${RMAKE_TIMEOUT:-300}" \
        python3 "$RMAKE_SRC/commands/rmake" "$cmd" --skip-default-config \
        --build-config-file "$SCRATCH/rmakerc" "$@" </dev/null)
}

# write_node_rc: $SCRATCH/noderc, the node's own configuration with its
# repository accounts
write_node_rc() {
    (
        umask 077
        printf 'includeConfigFile   %s\n' "$E2E/noderc" > "$SCRATCH/noderc"
        printf 'reposUser           rmake-e2e rmake %s\n' "$(</srv/rmake/repos/password)" >> "$SCRATCH/noderc"
        if [ "$E2E_REPO" = hosted ]; then
            printf 'reposUser           localhost admin %s\n' "$PW" >> "$SCRATCH/noderc"
        else
            printf 'reposUser           localhost %s %s\n' "$REPO_USER" "$(<"$BOOT/etc/password")" >> "$SCRATCH/noderc"
        fi
    )
}

# start_rmake: the server, then the build node (the server does not start one)
start_rmake() {
    log "starting rmake-server"
    setsid python3 "$RMAKE_SRC/commands/rmake-server" start -n --skip-default-config \
        --config-file "$SERVER_RC" >> /var/log/rmake/server.out 2>&1 </dev/null &
    SERVER_PID=$!
    local pinged=
    for _ in $(seq 60); do
        if rmake ping > "$SCRATCH/ping.out" 2>&1; then pinged=1; break; fi
        kill -0 "$SERVER_PID" 2>/dev/null || break
        sleep 2
    done
    if [ -z "$pinged" ]; then
        cat "$SCRATCH/ping.out" /var/log/rmake/server.out >&2
        tail -n 40 /var/log/rmake/rmake-server.log >&2 || true
        die "rmake ping failed"
    fi
    say ping "$(cat "$SCRATCH/ping.out")"

    # Job configurations cross the message bus without credentials: the node
    # has its own, for the internal repository (the server made its password
    # when it started) and the repository the builds read from.  0600, never
    # in argv.
    [ -s /srv/rmake/repos/password ] || die "the internal repository has no password file"
    write_node_rc
    if [ "$E2E_REPO" = hosted ]; then
        # An ordinary bus session that listens on the command channel: the
        # bus does not authenticate, so this is what any local process can do.
        # It records what the dispatcher sends to the nodes, to scan for the
        # password.
        rm -f "$SCRATCH/bus.ready"
        setsid python3 "$E2E/bustap.py" 127.0.0.1 "$BUS_PORT" "$SCRATCH/bus.raw" \
            "$SCRATCH/bus.ready" >> "$SCRATCH/bustap.out" 2>&1 </dev/null &
        TAP_PID=$!
        for _ in $(seq 60); do [ -e "$SCRATCH/bus.ready" ] && break; sleep 0.5; done
        [ -e "$SCRATCH/bus.ready" ] || { cat "$SCRATCH/bustap.out" >&2; die "the bus tap did not connect"; }
    fi

    log "starting rmake-node"
    setsid python3 "$RMAKE_SRC/commands/rmake-node" start -n --skip-default-config \
        --config-file "$SCRATCH/noderc" >> /var/log/rmake/node.out 2>&1 </dev/null &
    NODE_PID=$!
    for _ in $(seq 60); do
        rmake list nodes > "$SCRATCH/nodes.out" 2>&1 && grep -q slot "$SCRATCH/nodes.out" && break
        kill -0 "$NODE_PID" 2>/dev/null || break
        sleep 2
    done
    grep -q slot "$SCRATCH/nodes.out" || {
        cat "$SCRATCH/nodes.out" /var/log/rmake/node.out >&2
        die "the build node did not register"; }
    say node "$(head -n 1 "$SCRATCH/nodes.out")"
    # the node registered under its configured name
    grep -q "$NODE_NAME" "$SCRATCH/nodes.out" || {
        cat "$SCRATCH/nodes.out" >&2; die "node $NODE_NAME is not in rmake list nodes"; }
    say node-name "$NODE_NAME"
    check_bus_bind
}

# check_bus_bind: the message bus listens on 127.0.0.1 and nowhere else
check_bus_bind() {
    local out
    out=$(python3 - "$BUS_PORT" <<'PY'
import socket, struct, sys
port = int(sys.argv[1])
found = []
for path in ('/proc/net/tcp', '/proc/net/tcp6'):
    try:
        lines = open(path).read().splitlines()[1:]
    except OSError:
        continue
    for line in lines:
        f = line.split()
        addr, p = f[1].rsplit(':', 1)
        if int(p, 16) == port and f[3] == '0A':
            found.append((path.rsplit('/', 1)[1], addr))
bad = [x for x in found if x[1] != '0100007F']
if not found:
    print('none')
elif bad:
    print('open ' + ' '.join('%s:%s' % x for x in bad))
else:
    print('127.0.0.1')
PY
)
    [ "$out" = 127.0.0.1 ] || die "the message bus on port $BUS_PORT is not bound to 127.0.0.1 only ($out)"
    say bus-bind "$out:$BUS_PORT, no other listener (tcp, tcp6)"
}

# ---- hosted: the secret scanners and the argv sampler ------------------------
# scan_files PATTERNFILE PATH...  names of the files holding a pattern
scan_files() {
    local pat=$1
    shift
    grep -rlaF -f "$pat" -- "$@" 2>/dev/null
}
# scan_db PATTERNFILE DBFILE  number of lines of the SQL dump with a pattern
scan_db() {
    python3 -c '
import sqlite3, sys
con = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
for line in con.iterdump():
    print(line)
' "$2" 2>/dev/null | grep -cF -f "$1" || true
}
# scan_argv PATTERNFILE  "pid:comm" of every process whose argv has a pattern
scan_argv() {
    local f p
    for f in $(grep -alF -f "$1" /proc/[0-9]*/cmdline 2>/dev/null); do
        p=${f#/proc/}
        p=${p%/cmdline}
        echo "$p:$(cat "/proc/$p/comm" 2>/dev/null)"
    done
}
sqlite_files() {
    local f
    for f in $(find /srv/rmake /var/lib/rmake -type f 2>/dev/null); do
        [ "$(head -c 15 "$f" 2>/dev/null)" = "SQLite format 3" ] && echo "$f"
    done
    return 0
}

hosted_checks_begin() {
    # positive controls: each scanner must find a canary, or its zero means nothing
    local canary=canary-$RANDOM-$RANDOM
    printf '%s\n' "$canary" > "$SCRATCH/canary"
    mkdir -p "$SCRATCH/control"
    printf 'x %s y\n' "$canary" > "$SCRATCH/control/file"
    scan_files "$SCRATCH/canary" "$SCRATCH/control" | grep -q control/file ||
        die "scanner control: the log scanner missed a canary"
    python3 -c '
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
con.execute("create table t (v text)")
con.execute("insert into t values (?)", (sys.argv[2],))
con.commit()
' "$SCRATCH/control/db" "$canary" || die "scanner control: no database"
    [ "$(scan_db "$SCRATCH/canary" "$SCRATCH/control/db")" -ge 1 ] ||
        die "scanner control: the database scanner missed a canary"
    bash -c 'sleep 3; :' "$canary" &
    local ctl=$!
    sleep 0.5
    [ -n "$(scan_argv "$SCRATCH/canary")" ] || die "scanner control: the argv scanner missed a canary"
    kill "$ctl" 2>/dev/null
    wait "$ctl" 2>/dev/null || true
    grep -qF -f "$SCRATCH/pattern" "$SCRATCH/rmakerc" ||
        die "scanner control: the password pattern does not match the client config"
    # argv sampler: names and pids only, never the matching line
    : > "$SCRATCH/argv.hits"
    cat > "$SCRATCH/sampler.sh" <<'SH'
#!/bin/bash
# sampler.sh PATTERNFILE OUTFILE: every 0.2 s, who has a pattern in argv
pat=$1
out=$2
while :; do
    for f in $(grep -alF -f "$pat" /proc/[0-9]*/cmdline 2>/dev/null); do
        p=${f#/proc/}
        p=${p%/cmdline}
        [ "$p" = "$$" ] || echo "$p:$(cat "/proc/$p/comm" 2>/dev/null)" >> "$out"
    done
    sleep 0.2
done
SH
    setsid bash "$SCRATCH/sampler.sh" "$SCRATCH/pattern" "$SCRATCH/argv.hits" </dev/null >/dev/null 2>&1 &
    SAMPLER_PID=$!
}

hosted_checks_end() {
    kill -TERM -- "-$SAMPLER_PID" 2>/dev/null
    SAMPLER_PID=
    local n files
    n=$(sort -u "$SCRATCH/argv.hits" | wc -l | tr -d ' ')
    say leak-argv "$n"
    [ "$n" = 0 ] || sort -u "$SCRATCH/argv.hits" | sed 's/^/driver: argv leak: /' >&2
    # the bus: what the tap saw, raw (the transcript log is redacted, so it
    # proves nothing about the wire), and the getRepositoryInfo reply
    n=$(grep -ac "'messageType': 'BUILD'" "$SCRATCH/bus.raw" || true)
    [ "$n" -ge 1 ] || die "the bus tap saw no build command"
    grep -aq 'repositoryMap' "$SCRATCH/bus.raw" || die "the bus tap saw no job configuration"
    say bus-captured "$n build commands, $(stat -c %s "$SCRATCH/bus.raw") bytes"
    n=$(scan_files "$SCRATCH/pattern" "$SCRATCH/bus.raw" | grep -c . || true)
    say leak-bus "$n"
    n=$(scan_files "$SCRATCH/pattern" "$SCRATCH/rpc.reply" | grep -c . || true)
    say leak-rpc "$n"
    # the SQLite files of the server: the job database, the repository, the proxy
    local dbs db total=0 c
    dbs=$(sqlite_files)
    [ -n "$dbs" ] || die "no sqlite database below /srv/rmake or /var/lib/rmake"
    printf '%s\n' $dbs > "$SCRATCH/dblist"
    # logs and every other file of rMake's directories: the build logs below
    # /var/log/rmake, configuration, job contents
    files=$(scan_files "$SCRATCH/pattern" /var/log/rmake /srv/rmake /var/lib/rmake |
        grep -vxF -f "$SCRATCH/dblist" || true)
    n=$(printf '%s' "$files" | grep -c . || true)
    say leak-logs "$n"
    [ "$n" = 0 ] || echo "$files" | sed 's/^/driver: log leak: /' >&2
    # the job database: the SQL dump, and the raw bytes (journals included)
    for db in $dbs; do
        c=$(scan_db "$SCRATCH/pattern" "$db")
        total=$((total + c))
        [ "$c" = 0 ] || echo "driver: db leak: $db" >&2
    done
    files=$(scan_files "$SCRATCH/pattern" $dbs $(find /srv/rmake /var/lib/rmake -type f \
        \( -name '*-wal' -o -name '*-journal' \) 2>/dev/null) || true)
    total=$((total + $(printf '%s' "$files" | grep -c . || true)))
    [ -z "$files" ] || echo "$files" | sed 's/^/driver: db file leak: /' >&2
    say leak-db "$total"
    # residual, informational: the credentials rMake copies into a chroot's
    # conaryrc for the cook (FR-5), if a chroot is still there
    files=$(scan_files "$SCRATCH/pattern" /var/rmake/chroots/*/etc/conaryrc /var/rmake/chroots/*/tmp/conaryrc || true)
    say residual-chroot "$(printf '%s' "$files" | grep -c . || true)"
}

# ---- 3. build, commit, query -------------------------------------------------
if [ "$E2E_REPO" = hosted ]; then
    # a cache from an earlier run must not stand in for the repository
    rm -rf /srv/rmake/proxy
    hosted_checks_begin
fi
start_rmake

rmake build --no-watch hello.recipe > "$SCRATCH/build.out" 2>&1 || {
    cat "$SCRATCH/build.out" >&2; die "rmake build failed"; }
cat "$SCRATCH/build.out" >&2
JOB=$(grep -oE 'Job [0-9]+|job [0-9]+|^[0-9]+$' "$SCRATCH/build.out" | grep -oE '[0-9]+' | tail -n 1)
[ -n "$JOB" ] || die "no job id in the build output"
say job "$JOB"

RMAKE_TIMEOUT=${E2E_BUILD_TIMEOUT:-1500} rmake poll "$JOB" > "$SCRATCH/poll.out" 2>&1 || {
    cat "$SCRATCH/poll.out" >&2
    rmake query "$JOB" --troves --info --logs --tracebacks >&2 || true
    die "job $JOB did not build"; }
cat "$SCRATCH/poll.out" >&2
state=$(rmake query "$JOB" --info | tr -s ' ' | head -n 1)
echo "$state" | grep -qE 'State: +Built' || { echo "$state" >&2; die "job $JOB is not Built"; }
say state Built
# the node log shows the chroot being created and the build cooked inside it
grep -q 'Creating chroot' /var/log/rmake/rmake-node.log ||
    die "the job was Built but no chroot was created"
say chroot yes
# and the node, not the server, ran it
grep -q 'Received build command' /var/log/rmake/rmake-node.log ||
    die "the node log shows no build command: the job did not run on the node"
say node-build "$NODE_NAME"

rmake commit "$JOB" -m "e2e commit" > "$SCRATCH/commit.out" 2>&1 || { cat "$SCRATCH/commit.out" >&2; die "rmake commit failed"; }
cat "$SCRATCH/commit.out" >&2
say commit "$(tr '\n' ' ' < "$SCRATCH/commit.out")"

if [ "$E2E_REPO" = hosted ]; then
    # what any client of the Unix socket gets from getRepositoryInfo
    (umask 077; python3 - > "$SCRATCH/rpc.reply" <<'PY'
import json
from rmake.server import client
reply = client.rMakeClient('unix:///var/lib/rmake/socket').proxy.getRepositoryInfo()
print(json.dumps(reply, default=repr))
PY
    ) || die "getRepositoryInfo failed"
    say rpc-users "$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))[2]))' "$SCRATCH/rpc.reply")"
    hosted_rq() { as_owner bash "$E2E/prep-hosted.sh" rq "$@"; }
    hosted_rq hello --labels --install-label localhost@rmake:e2e > "$SCRATCH/rq.out"
    cat "$SCRATCH/rq.out" >&2
    say rq "$(sed -n 's/^hello=//p' "$SCRATCH/rq.out" | head -n 1)"
    hosted_rq hello --full-versions --install-label localhost@rmake:e2e > "$SCRATCH/rqfull.out"
    cat "$SCRATCH/rqfull.out" >&2
    say rqfull "$(sed -n 's/^hello=//p' "$SCRATCH/rqfull.out" | head -n 1)"
    say committed "$(grep -oE '^ +hello=[^[ ]+' "$SCRATCH/commit.out" | head -n 1 | sed 's/^ *hello=//')"

    # where the build requirements came from: the troves the job log shows
    # installed into the chroot
    say buildreqs-bootstrap "$(grep -cE '^ +[A-Za-z0-9_.+-]+(:[a-z]+)?=localhost@bootstrap:fc45/' "$SCRATCH/poll.out" || true)"
    say buildreqs-bash "$(grep -m1 -E '^ +bash=localhost@bootstrap:fc45/' "$SCRATCH/poll.out" | tr -s ' ' || true)"
    say buildreqs-devel "$(grep -cE '^ +[A-Za-z0-9_.+-]+(:[a-z]+)?=localhost@bootstrap:fc45-devel/' "$SCRATCH/poll.out" || true)"
    say buildreqs-gcc "$(grep -m1 -E '^ +gcc=localhost@bootstrap:' "$SCRATCH/poll.out" | tr -s ' ' || true)"
    say buildreqs-glibc "$(grep -m1 -E '^ +glibc=localhost@bootstrap:' "$SCRATCH/poll.out" | tr -s ' ' || true)"
    say buildreqs-glibc-devel "$(grep -m1 -E '^ +glibc-devel=localhost@bootstrap:' "$SCRATCH/poll.out" | tr -s ' ' || true)"
    say buildreqs-conary "$(grep -m1 -E '^ +conary=localhost@rmake:support/' "$SCRATCH/poll.out" | tr -s ' ' || true)"

    # the proxy is the TLS endpoint to the hosted repository: it logged the
    # traffic and its changeset cache filled up
    plog=$(grep -c . /var/log/rmake/proxy.log || true)
    cache=$(find /srv/rmake/proxy/changesets /srv/rmake/proxy/contents -type f 2>/dev/null | wc -l | tr -d ' ')
    if [ "$plog" -gt 0 ] && [ "$cache" -gt 0 ]; then
        say proxy "used (proxy.log $plog lines, $cache cached files; proxyAllowedUpstreams host.docker.internal:8443)"
    else
        say proxy "bypassed (proxy.log $plog lines, $cache cached files)"
    fi

    # ---- wrong CA: the proxy must refuse the hosted repository's certificate.
    # Only the server (and so its proxy) gets the wrong CA: the client keeps
    # the right one, so a certificate error can only come from the proxy.
    stop_rmake
    : > /var/log/rmake/proxy.log
    # the first build's proxy cache and resolver cache would let this build
    # resolve and install without asking the repository: drop them so the
    # proxy has to reach it
    rm -rf /srv/rmake/proxy /srv/rmake/resolvercache
    write_server_rc "$WRONG_CA"
    start_rmake
    # a job id means the job runs on whatever the client's exit status:
    # wait for it, or the proxy's log is read before the proxy got that far
    rmake build --no-watch hello.recipe > "$SCRATCH/wrongca.out" 2>&1 || true
    WJOB=$(grep -oE 'Job [0-9]+|job [0-9]+|^[0-9]+$' "$SCRATCH/wrongca.out" | grep -oE '[0-9]+' | tail -n 1 || true)
    if [ -n "$WJOB" ]; then
        RMAKE_TIMEOUT=${E2E_BUILD_TIMEOUT:-1500} rmake poll "$WJOB" >> "$SCRATCH/wrongca.out" 2>&1 || true
        rmake query "$WJOB" --info --troves --tracebacks --logs >> "$SCRATCH/wrongca.out" 2>&1 || true
        state=$(rmake query "$WJOB" --info | tr -s ' ' | head -n 1)
        echo "$state" | grep -qE 'State: +(Built|Committed)' &&
            die "the build with the wrong CA succeeded: certificate verification is off"
    fi
    # the proxy is the side that refused: its log must carry the certificate
    # error (the client output may repeat it, but that alone does not count)
    phrase=
    for p in CERTIFICATE_VERIFY_FAILED 'certificate verify failed'; do
        if grep -qF "$p" /var/log/rmake/proxy.log 2>/dev/null; then phrase=$p; break; fi
    done
    if [ -z "$phrase" ]; then
        tail -n 30 "$SCRATCH/wrongca.out" >&2
        tail -n 30 /var/log/rmake/proxy.log >&2
        die "the wrong-CA build failed without a certificate error in proxy.log"
    fi
    say wrongca "proxy.log: $phrase"
    stop_rmake

    # ---- the checks: nothing leaked, the bootstrap label is untouched
    hosted_checks_end
    bootstrap_snapshot "$SCRATCH/bootstrap.after" 2> /dev/null || die "cannot list $BOOTSTRAP_LABEL again"
    cmp -s "$SCRATCH/bootstrap.before" "$SCRATCH/bootstrap.after" ||
        die "$BOOTSTRAP_LABEL changed during the run"
    say bootstrap unchanged
    group_snapshot "$SCRATCH/group.after" 2> /dev/null || die "cannot list group-bootstrap again"
    cmp -s "$SCRATCH/group.before" "$SCRATCH/group.after" ||
        die "group-bootstrap changed during the run"
    say group-bootstrap unchanged
else
    repo_conary rq hello --labels --install-label localhost@rmake:e2e > "$SCRATCH/rq.out"
    cat "$SCRATCH/rq.out" >&2
    say rq "$(sed -n 's/^hello=//p' "$SCRATCH/rq.out" | head -n 1)"
    say committed "$(grep -oE '^ +hello=[^[ ]+' "$SCRATCH/commit.out" | head -n 1 | sed 's/^ *hello=//')"

    # ---- node loss: the node dies under a running build.  The job must fail
    # with a message that names the node; the server and its dispatcher keep
    # running.  The sleeper is built only: it goes to the internal repository
    # of rMake and is never committed.
    cp "$E2E/sleeper.recipe" "$SCRATCH/job/"
    rmake build --no-watch sleeper.recipe > "$SCRATCH/sleeper.out" 2>&1 || {
        cat "$SCRATCH/sleeper.out" >&2; die "rmake build of the sleeper failed"; }
    SJOB=$(grep -oE 'Job [0-9]+|job [0-9]+|^[0-9]+$' "$SCRATCH/sleeper.out" | grep -oE '[0-9]+' | tail -n 1)
    [ -n "$SJOB" ] || die "no job id for the sleeper"
    building=
    for _ in $(seq 300); do
        rmake query "$SJOB" --troves > "$SCRATCH/sleeper.q" 2>&1 || true
        if grep -qE 'Building' "$SCRATCH/sleeper.q"; then building=1; break; fi
        grep -qE 'Failed|Built' "$SCRATCH/sleeper.q" && break
        sleep 2
    done
    [ -n "$building" ] || { cat "$SCRATCH/sleeper.q" >&2; die "the sleeper never reached Building"; }
    # let the cook start inside the chroot
    sleep 5
    kill -KILL -- "-$NODE_PID" 2>/dev/null || die "cannot kill the node"
    NODE_PID=
    kill_node_leftovers
    failed=
    for _ in $(seq 90); do
        rmake query "$SJOB" --info --troves --tracebacks > "$SCRATCH/sleeper.q" 2>&1 || true
        if grep -qE 'State: +Failed' "$SCRATCH/sleeper.q"; then failed=1; break; fi
        sleep 2
    done
    [ -n "$failed" ] || { cat "$SCRATCH/sleeper.q" >&2; die "the job did not fail after the node was killed"; }
    grep -q "$NODE_NAME" "$SCRATCH/sleeper.q" || {
        cat "$SCRATCH/sleeper.q" >&2; die "the failure does not name the node $NODE_NAME"; }
    say node-loss-failure "$(grep -m1 "$NODE_NAME" "$SCRATCH/sleeper.q" | tr -s ' ')"
    # the server and the dispatcher survived, and forgot the node
    kill -0 "$SERVER_PID" 2>/dev/null || die "the server died with the node"
    rmake ping > "$SCRATCH/ping.out" 2>&1 || die "rmake ping failed after the node was killed"
    rmake list nodes > "$SCRATCH/nodes.out" 2>&1 || true
    ! grep -q "$NODE_NAME" "$SCRATCH/nodes.out" || {
        cat "$SCRATCH/nodes.out" >&2; die "the killed node is still listed"; }
    say node-loss ok
fi
