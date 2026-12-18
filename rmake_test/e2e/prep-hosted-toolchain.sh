#!/bin/bash
# Commit the build toolchain (gcc, make, binutils, glibc-devel, cmake and what
# they need) to the hosted repository on its own label,
# localhost@bootstrap:fc45-devel, so the one-C-file hello recipe builds against
# it (driver.sh, E2E_REPO=hosted).  The toolchain is Warren's: the pinned
# manifest (devel/manifest-devel.tsv) and the script that commits it
# (commit-devel.sh) live in the Warren checkout ($DISTRO), which also builds
# zlib-ng-compat from source against the same label.  This wrapper only points
# it at this test's state.  Idempotent: nothing is fetched or committed when the
# label already holds exactly the manifest.
#
# Needs the Warren checkout at $DISTRO (devenv/run mounts it at /distro); the
# manifest test (test_manifest_devel.py) is skipped without it.
#
# Runs as the owner of $E2E_STATE (Conary refuses to cook as root).
# Environment from driver.sh: BOOT (a scratch directory in the container's
# /tmp, never the /build volume: the repository configuration holds the admin
# password), DISTRO, E2E_STATE, REPO_MODE=hosted, REPO_URL, REPO_CA,
# REPO_PWFILE, PYTHONPATH.
set -euo pipefail
[ "${REPO_MODE:-}" = hosted ] || { echo "prep-hosted-toolchain: REPO_MODE must be hosted" >&2; exit 2; }
[ -f "$DISTRO/commit-devel.sh" ] || { echo "prep-hosted-toolchain: no $DISTRO/commit-devel.sh (update the warren checkout)" >&2; exit 1; }
# the full pinned set of an earlier run is a source of the rpms before the
# network is
export DEVEL_RPM_POOL=$E2E_STATE/work/rpms
exec bash "$DISTRO/commit-devel.sh" "$E2E_STATE/work-devel"
