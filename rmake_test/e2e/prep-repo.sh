#!/bin/bash
# Fill the local Conary repository of the end-to-end test: Warren's Fedora 45
# capsules (pinned by manifest.tsv), conary and conary-policy.  Idempotent.
# Conary refuses to cook as root, so driver.sh runs this as the owner of the
# state directory.  Environment from driver.sh: BOOT, REPO_PORT, E2E_STATE,
# DISTRO, POLICY_SRC, PYTHONPATH.
set -euo pipefail
E2E=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WORK=$E2E_STATE/work

. "$E2E/common.sh"
SNAP=$E2E_STATE/conary-src
snapshot_conary
export SRC=$SNAP
export PYTHONPATH=$SNAP
. "$DISTRO/lib/repo.sh"

if python3 "$DISTRO/manifest.py" verify "$E2E/manifest.tsv" "$WORK/rpms" >/dev/null 2>&1; then
    log "pinned rpms already in $WORK/rpms"
else
    log "fetching the pinned rpms"
    timeout 1800 bash "$DISTRO/fetch-rpms.sh" --manifest "$E2E/manifest.tsv" "$E2E/roots.txt" "$WORK" \
        || die "could not fetch the pinned NEVRAs of $E2E/manifest.tsv (a mirror may have dropped one); see the output above"
fi
cp -f "$E2E/manifest.tsv" "$WORK/manifest.tsv"
python3 "$DISTRO/make-capsules.py" "$WORK" >&2
timeout 3000 bash "$DISTRO/commit-capsules.sh" "$WORK" >&2 || die "commit-capsules failed"
timeout 1500 bash "$DISTRO/commit-conary.sh" "$WORK" >&2 || die "commit-conary failed"


repo_init
trap repo_stop EXIT
repo_start
commit_policy > "$BOOT/logs/conary-policy.log" 2>&1 || {
    tail -n 30 "$BOOT/logs/conary-policy.log" >&2
    die "committing conary-policy failed, log $BOOT/logs/conary-policy.log"
}
