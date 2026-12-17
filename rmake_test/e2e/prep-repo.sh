#!/bin/bash
# Fill the local Conary repository of the end-to-end test: Warren's Fedora 45
# capsules (pinned by manifest.tsv), conary and conary-policy.  Idempotent.
# Conary refuses to cook as root, so driver.sh runs this as the owner of the
# state directory.  Environment from driver.sh: BOOT, REPO_PORT, E2E_STATE,
# DISTRO, POLICY_SRC, PYTHONPATH.
set -euo pipefail
E2E=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WORK=$E2E_STATE/work
log() { echo "prep: $*" >&2; }
die() { echo "prep: $*" >&2; exit 1; }

# The conary trove must be the checkout under test, uncommitted changes
# included, but commit-conary.sh archives git HEAD.  So Warren's scripts run
# against a snapshot: a copy of /src whose tracked-file changes (prds/ aside)
# are committed with a fixed identity and date, which makes the commit id,
# and so the trove version, a function of the tree alone.
SNAP=$E2E_STATE/conary-src
snapshot_conary() {
    rm -rf "$SNAP"
    cp -a /src "$SNAP"
    git -C "$SNAP" add -u -- . ':!prds'
    if ! git -C "$SNAP" diff --cached --quiet; then
        GIT_AUTHOR_NAME=e2e GIT_AUTHOR_EMAIL=e2e@example.invalid \
        GIT_COMMITTER_NAME=e2e GIT_COMMITTER_EMAIL=e2e@example.invalid \
        GIT_AUTHOR_DATE='2000-01-01T00:00:00Z' GIT_COMMITTER_DATE='2000-01-01T00:00:00Z' \
            git -C "$SNAP" commit -q --no-verify -m 'e2e snapshot of the working tree'
    fi
}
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


# conary-policy goes on its own label: commit-capsules.sh verifies that
# $REPO_LABEL holds exactly the capsules (and conary) and would reject it.
POLICY_LABEL=localhost@rmake:support
# conary-policy: a git archive of the checkout, committed as conary-policy:source
commit_policy() {
    local commit makever version out=$WORK/conary-policy dir=$BOOT/checkouts/conary-policy
    commit=$(git -C "$POLICY_SRC" rev-parse --short=12 HEAD)
    makever=$(sed -n 's/^VERSION=//p' "$POLICY_SRC/Makefile")
    version=${makever}_git$commit
    if repo_conary rq "conary-policy=$POLICY_LABEL" --labels 2>/dev/null | grep -q "=$POLICY_LABEL/$version-"; then
        log "conary-policy $version is already on $POLICY_LABEL"
        return 0
    fi
    log "committing conary-policy $version"
    mkdir -p "$out"
    git -C "$POLICY_SRC" archive --format=tar --prefix="conary-policy-$version/" HEAD policy |
        gzip -n > "$out/conary-policy-$version.tar.gz"
    sed "s/@VERSION@/$version/" "$E2E/conary-policy.recipe" > "$out/conary-policy.recipe"
    rm -rf "$dir"
    mkdir -p "$dir"
    cp "$out/conary-policy.recipe" "$out/conary-policy-$version.tar.gz" "$dir/"
    (cd "$dir" && repo_cvc newpkg --config "buildLabel $POLICY_LABEL" --dir . conary-policy &&
        repo_cvc add "conary-policy-$version.tar.gz" &&
        repo_cvc commit -m "conary-policy $version") || return 1
    (cd "$BOOT/tmp" && repo_cvc cook --config "buildLabel $POLICY_LABEL" conary-policy) || return 1
    rm -rf "$dir"
}
repo_init
trap repo_stop EXIT
repo_start
commit_policy > "$BOOT/logs/conary-policy.log" 2>&1 || {
    tail -n 30 "$BOOT/logs/conary-policy.log" >&2
    die "committing conary-policy failed, log $BOOT/logs/conary-policy.log"
}
