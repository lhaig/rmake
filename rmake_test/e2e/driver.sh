#!/bin/bash
# End-to-end single-host build (US-005): a local Conary repository holding the
# build requirements as Warren's Fedora 45 capsules, rmake-server as root on a
# Unix socket, a one-C-file recipe built in a chroot, committed, listed by
# conary rq.  Prints "E2E <key>: <value>" lines that test_e2e.py checks.
#
#   cd <conary checkout> && devenv/run-rmake --root bash /rmake/rmake_test/e2e/driver.sh </dev/null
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
export BOOT=$E2E_STATE/bootstrap REPO_PORT=17720
WORK=$E2E_STATE/work
POLICY_SRC=${POLICY_SRC:-/policy}
export PYTHONPATH=/src:$RMAKE_SRC
export PYTHONDONTWRITEBYTECODE=1

say() { echo "E2E $1: $2"; }
dump_logs() {
    local f
    for f in /var/log/rmake/*.log /var/log/rmake/*.out; do
        [ -s "$f" ] || continue
        case $f in */repos.log|*/proxy.log|*/messagebus.log|*/xmlrpc.log) continue;; esac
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

mkdir -p "$E2E_STATE"
SCRATCH=$(mktemp -d /tmp/rmake-e2e.XXXXXX)
SERVER_PID=
NODE_PID=
. "$DISTRO/lib/repo.sh"

cleanup() {
    local rc=$?
    set +e
    local pid
    for pid in $NODE_PID $SERVER_PID; do
        kill -TERM -- "-$pid" 2>/dev/null
        for _ in $(seq 30); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
        kill -KILL -- "-$pid" 2>/dev/null
    done
    repo_stop
    # leftover chroot mounts would make the removal of /var/rmake follow them
    umount -R /var/rmake/chroots 2>/dev/null
    rm -rf "$SCRATCH"
    exit $rc
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# ---- 1. the repository: capsules, conary, conary-policy ----------------------
# Conary refuses to cook as root: prepare it as the owner of the state directory.
owner=$(stat -c %u:%g "$E2E_STATE")
[ "${owner%%:*}" != 0 ] || die "$E2E_STATE is owned by root; chown it to the invoking user"
chown -R "$owner" "$E2E_STATE"
setpriv --reuid "${owner%%:*}" --regid "${owner##*:}" --clear-groups \
    env E2E_STATE="$E2E_STATE" DISTRO="$DISTRO" POLICY_SRC="$POLICY_SRC" HOME=/tmp \
    bash "$E2E/prep-repo.sh" >&2 || die "preparing the repository failed"

repo_init
repo_start
say repository "$(repo_conary rq --labels | grep -c "$REPO_LABEL") troves on $REPO_LABEL"

# ---- 2. the rMake server -----------------------------------------------------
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

# client config; the repository password goes into a 0600 file, not into argv
umask 077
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

log "starting rmake-server"
setsid python3 "$RMAKE_SRC/commands/rmake-server" start -n --skip-default-config \
    --config-file "$E2E/serverrc" > /var/log/rmake/server.out 2>&1 </dev/null &
SERVER_PID=$!

pinged=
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

# the build node; the server does not start one itself
log "starting rmake-node"
setsid python3 "$RMAKE_SRC/commands/rmake-node" start -n --skip-default-config \
    --config-file "$E2E/noderc" > /var/log/rmake/node.out 2>&1 </dev/null &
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

# ---- 3. build, commit, query -------------------------------------------------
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

rmake commit "$JOB" -m "e2e commit" > "$SCRATCH/commit.out" 2>&1 || { cat "$SCRATCH/commit.out" >&2; die "rmake commit failed"; }
cat "$SCRATCH/commit.out" >&2
say commit "$(tr '\n' ' ' < "$SCRATCH/commit.out")"

repo_conary rq hello --labels --install-label localhost@rmake:e2e > "$SCRATCH/rq.out"
cat "$SCRATCH/rq.out" >&2
say rq "$(sed -n 's/^hello=//p' "$SCRATCH/rq.out" | head -n 1)"
say committed "$(grep -oE '^ +hello=[^[ ]+' "$SCRATCH/commit.out" | head -n 1 | sed 's/^ *hello=//')"
