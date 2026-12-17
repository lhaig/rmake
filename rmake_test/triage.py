"""Summarise an rmake_test baseline run (JUnit XML per module).

Usage: python3 /rmake/rmake_test/triage.py [outdir]
       (default /build/rmake_test_baseline)

Reuses the failure classification of the conary checkout's devenv/triage.py
(mounted at /src) with rmake's source roots, and adds a table of passed,
failed, skipped and error counts per module before the class report.
"""
import collections
import sys

sys.path.insert(0, '/src/devenv')
import triage  # noqa: E402  (conary's devenv/triage.py)

DEFAULT_OUTDIR = '/build/rmake_test_baseline'

triage.SRC_ROOTS = (
    ('rmake', '/rmake/rmake/'),
    ('rmake_plugins', '/rmake/rmake_plugins/'),
    ('rmake_test', '/rmake/rmake_test/'),
    ('conary', '/src/conary/'),
    ('conary_test', '/src/conary_test/'),
    ('testharness', '/src/testharness/'),
)
_MOUNTS = ('/rmake/', '/src/')


def innermost(frames):
    """(tag, 'path:func') for the innermost frame under the first matching
    root in SRC_ROOTS, with the mount point (/rmake/ or /src/) stripped."""
    for tag, root in triage.SRC_ROOTS:
        for path, _line, func in reversed(frames):
            if path.startswith(root):
                for mount in _MOUNTS:
                    if path.startswith(mount):
                        path = path[len(mount):]
                        break
                return tag, '%s:%s' % (path, func)
    return 'none', '-'


triage.innermost = innermost


def module_table(results):
    """Markdown table of outcome counts per module (XML file)."""
    counts = collections.defaultdict(collections.Counter)
    for rec in results.values():
        status = rec['status']
        counts[rec['module']]['skipped' if status == 'xfail' else status] += 1
    rows = ['| module | passed | failed | skipped | errors |',
            '|---|---|---|---|---|']
    total = collections.Counter()
    for mod in sorted(counts):
        c = counts[mod]
        total.update(c)
        rows.append('| %s | %d | %d | %d | %d |' % (
            mod, c['passed'], c['failed'], c['skipped'], c['error']))
    rows.append('| TOTAL | %d | %d | %d | %d |' % (
        total['passed'], total['failed'], total['skipped'], total['error']))
    return '\n'.join(rows)


def main(outdir):
    results, _dups = triage.load(outdir)
    print('## Per module\n')
    print(module_table(results))
    print()
    print(triage.report(outdir)[0])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUTDIR)
