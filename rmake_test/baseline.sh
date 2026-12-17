#!/bin/bash
# Baseline run of rmake_test, inside the Conary devenv container:
#   cd <conary checkout> && devenv/run bash /rmake/rmake_test/baseline.sh [outdir] </dev/null
# One pytest process per test file, bounded by an outer timeout, JUnit XML per
# file in <outdir> (default /build/rmake_test_baseline, on the container's
# case-sensitive volume). A file whose process dies without writing XML is
# re-run one test id per process; ids that die are recorded in crashed.txt.
# pytest runs from a scratch cwd so stray files (testcase.recipe) stay out of
# the repository roots. Prerequisites are checked, not built.
set -u
OUT=${1:-/build/rmake_test_baseline}
case "$OUT" in
  /build/*) ;;
  *) echo "outdir must be under /build: $OUT" >&2; exit 2;;
esac
case "$OUT" in
  *..*|*[!A-Za-z0-9._/-]*) echo "outdir must not contain spaces or '..': $OUT" >&2; exit 2;;
esac

missing=
for f in /src/conary_test/_norpmlock.so /rmake/rmake/lib/osutil.so \
         /rmake/commands/chroothelper /rmake/rmake/constants.py; do
  [ -e "$f" ] || missing="$missing $f"
done
ls /src/conary/lib/ext/*.so >/dev/null 2>&1 || missing="$missing /src/conary/lib/ext/*.so"
if [ -n "$missing" ]; then
  echo "missing build prerequisites:$missing" >&2
  echo "build them with:" >&2
  echo "  devenv/run sh -c 'make -C conary/lib/ext && make -C conary_test'" >&2
  echo "  devenv/run env PYTHONPATH=/src:/rmake sh -c 'cd /rmake && make'" >&2
  exit 2
fi

mkdir -p "$OUT"
rm -f "$OUT"/*.xml "$OUT"/*.log "$OUT"/rc.txt "$OUT"/crashed.txt "$OUT"/collect.txt
SCRATCH=$(mktemp -d /build/rmake_test_scratch.XXXXXX) || exit 2
trap 'rm -rf "$SCRATCH"' EXIT
cd "$SCRATCH" || exit 2
export PYTHONDONTWRITEBYTECODE=1
INI="-c /rmake/pytest.ini --rootdir=/rmake"

{ date -u +%FT%TZ; python3 -VV
  echo "rmake git HEAD: $(git -c safe.directory=/rmake -C /rmake rev-parse HEAD 2>&1)"
  echo "rmake dirty: $(git -c safe.directory=/rmake -C /rmake status --short -- rmake rmake_plugins rmake_test pytest.ini | wc -l) changed paths"
  echo "conary git HEAD: $(git -c safe.directory=/src -C /src rev-parse HEAD 2>&1)"
  echo "uid: $(id -u)"
  grep '^Cap' /proc/self/status
  echo "harness (must be under /src): $(PYTHONPATH=/rmake:/src:/src/testharness python3 -c 'import testrunner, testutils, conary_test; print(testrunner.__file__, testutils.__file__, conary_test.__file__)' 2>&1)"
} > "$OUT/env.txt" 2>&1

run() { # run <name> <timeout> <pytest target...>
  local n=$1 t=$2; shift 2
  timeout -k 10 "$t" python3 -m pytest $INI "$@" -q -rA --tb=native \
      --timeout=120 --timeout-method=signal --junitxml="$OUT/$n.xml" \
      </dev/null > "$OUT/$n.log" 2>&1
}

python3 -m pytest $INI --collect-only -q /rmake/rmake_test </dev/null > "$OUT/collect.txt" 2>&1
errs=$(grep -c '^ERROR ' "$OUT/collect.txt")
echo "collection errors: $errs" >> "$OUT/env.txt"

for f in $(grep "::" "$OUT/collect.txt" | cut -d: -f1 | sort -u); do
  n=$(echo "$f" | tr / _ | sed "s/\.py$//")
  start=$(date +%s)
  run "$n" 1800 "/rmake/$f"
  rc=$?
  echo "$f rc=$rc secs=$(( $(date +%s) - start ))" >> "$OUT/rc.txt"
  if [ ! -f "$OUT/$n.xml" ]; then
    i=0
    for id in $(grep "^$f::" "$OUT/collect.txt"); do
      i=$((i+1))
      run "${n}__$i" 300 "/rmake/$id"
      irc=$?
      [ -f "$OUT/${n}__$i.xml" ] || echo "$id rc=$irc" >> "$OUT/crashed.txt"
    done
  fi
done
echo DONE >> "$OUT/rc.txt"
python3 /rmake/rmake_test/triage.py "$OUT" | tee "$OUT/summary.md"
