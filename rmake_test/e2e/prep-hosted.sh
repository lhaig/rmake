#!/bin/bash
# Hosted-repository side of the end-to-end test (driver.sh, E2E_REPO=hosted).
# Conary refuses to cook as root and the generated conaryrc belongs to the
# invoking user, so driver.sh runs every call here as the owner of $E2E_STATE.
#
#   prep-hosted.sh prep              commit the conary snapshot and conary-policy
#                                    to localhost@rmake:support
#   prep-hosted.sh rq ARGS...        conary rq ARGS... against the hosted repository
#
# Nothing is ever written to the bootstrap label (localhost@bootstrap:fc45):
# commit-capsules.sh is not run here (prep-hosted-toolchain.sh runs it, on
# localhost@bootstrap:fc45-devel only), and commit-conary.sh only with
# REPO_LABEL=localhost@rmake:support.  The conary recipe clears its build
# requirements, so it cooks on a label that has no capsules.
#
# Environment from driver.sh: BOOT (a scratch directory in the container, never
# the /build volume: repo_render_config writes the admin password into
# $BOOT/conaryrc), DISTRO, POLICY_SRC, REPO_MODE=hosted, REPO_URL, E2E_SCRATCH.
set -euo pipefail
E2E=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[ "${REPO_MODE:-}" = hosted ] || { echo "prep-hosted: REPO_MODE must be hosted" >&2; exit 2; }
WORK=$BOOT/work
SNAP=$BOOT/conary-src
. "$E2E/common.sh"
. "$DISTRO/lib/repo.sh"

cmd=${1:-}
[ $# -eq 0 ] || shift
case $cmd in
rq)
    repo_init
    repo_conary rq "$@"
    ;;
prep)
    snapshot_conary
    export SRC=$SNAP PYTHONPATH=$SNAP
    repo_init
    repo_probe
    mkdir -p "$WORK"
    # conary: Warren's script, on the test label only
    REPO_LABEL=$POLICY_LABEL timeout 1500 bash "$DISTRO/commit-conary.sh" "$WORK" >&2 ||
        die "commit-conary failed on $POLICY_LABEL"
    # commit-conary.sh re-rendered conaryrc for its label
    repo_init
    commit_policy > "$BOOT/logs/conary-policy.log" 2>&1 || {
        tail -n 30 "$BOOT/logs/conary-policy.log" >&2
        die "committing conary-policy failed"
    }
    ;;
*)
    echo "usage: prep-hosted.sh prep | rq ARGS..." >&2
    exit 2
    ;;
esac
