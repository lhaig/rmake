#!/bin/bash
# Commit the build toolchain (gcc, make, binutils, glibc-devel and what they
# need) to the hosted repository on its own label, localhost@bootstrap:fc45-devel,
# so the one-C-file hello recipe builds against it (driver.sh, E2E_REPO=hosted).
# Idempotent: when the label already holds exactly the capsules of
# manifest-devel.tsv, nothing is fetched or committed.
#
# manifest-devel.tsv is the delta of manifest.tsv (the local toolchain set)
# against localhost@bootstrap:fc45, the runtime label, which is never written:
#   * the names that label does not carry as binaries (18 of them), minus
#     systemd-standalone-sysusers: fc45's systemd provides sysusers, and the
#     standalone package would conflict with it;
#   * glibc-devel is pinned to 2.44-2.fc45, the glibc of the runtime label
#     (manifest.tsv has 2.44-3, which requires glibc = 2.44-3.fc45).  The rpm
#     is Fedora's signed build from Koji; its sha256 is the pin.
# A name on both labels would resolve to fc45 (it comes first in the install
# label path), so this script refuses to run if the runtime label carries any
# name of the delta: nothing is ever duplicated.
#
# The delta is not closed, so Warren's fetch-rpms.sh cannot fetch it
# (its oracle check would fail).  The rpms come from the full pinned set of
# prep-repo.sh ($E2E_STATE/work/rpms, fetched with --manifest if absent) and
# from Koji for glibc-devel.  Then Warren's make-capsules.py and
# commit-capsules.sh run on that subset; they commit exactly the manifest they
# are given, and verify that the label holds exactly it.
#
# Runs as the owner of $E2E_STATE (Conary refuses to cook as root).
# Environment from driver.sh: BOOT (a scratch directory in the container's
# /tmp, never the /build volume: repo_render_config writes the admin password
# into $BOOT/conaryrc and the per-capsule logs go to $BOOT/logs), DISTRO,
# E2E_STATE, REPO_MODE=hosted, REPO_URL, REPO_CA, REPO_PWFILE, PYTHONPATH.
set -euo pipefail
E2E=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[ "${REPO_MODE:-}" = hosted ] || { echo "prep-hosted-toolchain: REPO_MODE must be hosted" >&2; exit 2; }
export REPO_LABEL=localhost@bootstrap:fc45-devel
RUNTIME_LABEL=localhost@bootstrap:fc45
MANIFEST=$E2E/manifest-devel.tsv
FULL=$E2E_STATE/work
WORK=$E2E_STATE/work-devel   # rpms and capsule recipes only: no secrets
. "$E2E/common.sh"
. "$DISTRO/lib/repo.sh"

# the signed Fedora build of glibc-devel, same version as the runtime glibc
GLIBC_DEVEL_URL=https://kojipkgs.fedoraproject.org/packages/glibc/2.44/2.fc45/data/signed/f577861e/aarch64/glibc-devel-2.44-2.fc45.aarch64.rpm
# sha256 of that rpm: the line of glibc-devel in manifest-devel.tsv
sha_of() { awk -F'\t' -v n="$1" '$1 == n {print $6}' "$MANIFEST"; }

repo_init
repo_probe
mkdir -p "$BOOT/logs"

# the troves of one label of the hosted repository, name=label/version lines
rq_label() { repo_conary rq --labels --install-label "$1"; }

# refuse to duplicate: no name of the delta may be a binary on the runtime label
rq_label "$RUNTIME_LABEL" > "$BOOT/rq-runtime.txt"
[ -s "$BOOT/rq-runtime.txt" ] || die "$RUNTIME_LABEL lists no troves"
python3 - "$MANIFEST" "$BOOT/rq-runtime.txt" <<'PY' || die "a toolchain name is already on $RUNTIME_LABEL"
import sys
names = {l.split("\t")[0] for l in open(sys.argv[1])}
dup = sorted(n for n in (l.split("=")[0] for l in open(sys.argv[2])) if n in names)
if dup:
    sys.stderr.write("on the runtime label already: %s\n" % " ".join(dup))
    sys.exit(1)
PY

# idempotent skip: the devel label holds exactly the manifest
rq_label "$REPO_LABEL" > "$BOOT/rq-devel.txt"
if python3 "$DISTRO/capsule_state.py" verify "$MANIFEST" "$REPO_LABEL" < "$BOOT/rq-devel.txt" >/dev/null 2>&1; then
    log "$REPO_LABEL already holds the $(wc -l < "$MANIFEST") toolchain capsules"
    exit 0
fi

mkdir -p "$WORK/rpms"
# stage_full: copy the delta's rpms out of the full pinned set where the
# sha256 matches; prints the names still missing
stage_full() {
    python3 - "$MANIFEST" "$FULL/rpms" "$WORK/rpms" <<'PY'
import hashlib, os, shutil, sys
manifest, src, dst = sys.argv[1:4]
for line in open(manifest):
    name, _, ver, rel, arch, sha = line.rstrip("\n").split("\t")
    fn = "%s-%s-%s.%s.rpm" % (name, ver, rel, arch)
    out = os.path.join(dst, fn)
    for path in (out, os.path.join(src, fn)):
        if os.path.isfile(path) and hashlib.sha256(open(path, "rb").read()).hexdigest() == sha:
            if path != out:
                shutil.copyfile(path, out)
            break
    else:
        print(name)
PY
}
missing=$(stage_full | grep -vx glibc-devel || true)
if [ -n "$missing" ]; then
    if python3 "$DISTRO/manifest.py" verify "$E2E/manifest.tsv" "$FULL/rpms" >/dev/null 2>&1; then
        die "pinned rpms of the full set are present but not these: $missing"
    fi
    log "fetching the pinned rpms (missing: ${missing//$'\n'/ })"
    mkdir -p "$FULL"
    timeout 1800 bash "$DISTRO/fetch-rpms.sh" --manifest "$E2E/manifest.tsv" "$E2E/roots.txt" "$FULL" ||
        die "could not fetch the pinned NEVRAs of $E2E/manifest.tsv (a mirror may have dropped one)"
    missing=$(stage_full | grep -vx glibc-devel || true)
    [ -z "$missing" ] || die "not in the pinned set: $missing"
fi

# glibc-devel: Koji, pinned by sha256 and Fedora's signature
if [ -n "$(stage_full | grep -x glibc-devel || true)" ]; then
    tmp=$(mktemp -d "$WORK/fetch.XXXXXX")
    log "downloading glibc-devel-2.44-2.fc45 from Koji"
    curl -fsS --proto '=https' --tlsv1.2 -o "$tmp/glibc-devel.rpm" "$GLIBC_DEVEL_URL" ||
        { rm -rf "$tmp"; die "cannot download $GLIBC_DEVEL_URL"; }
    got=$(sha256sum "$tmp/glibc-devel.rpm" | cut -d' ' -f1)
    [ "$got" = "$(sha_of glibc-devel)" ] || { rm -rf "$tmp"; die "glibc-devel sha256 $got is not the pinned one"; }
    # the Fedora 45 key is in the container's rpm database
    sig=$(rpm -K "$tmp/glibc-devel.rpm" 2>&1 || true)
    case $sig in
    *'signatures OK'*) ;;
    *) rm -rf "$tmp"; die "glibc-devel is not signed by a key the container trusts: $sig" ;;
    esac
    mv "$tmp/glibc-devel.rpm" "$WORK/rpms/glibc-devel-2.44-2.fc45.aarch64.rpm"
    rm -rf "$tmp"
fi

# everything checked before the first commit: a wrong capsule on the label
# cannot be deleted again
python3 "$DISTRO/manifest.py" verify "$MANIFEST" "$WORK/rpms" || die "the staged rpms are not the manifest"
cp -f "$MANIFEST" "$WORK/manifest.tsv"
python3 "$DISTRO/make-capsules.py" "$WORK" >&2
timeout 3000 bash "$DISTRO/commit-capsules.sh" "$WORK" >&2 || die "commit-capsules failed on $REPO_LABEL"
