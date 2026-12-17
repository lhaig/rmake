# rMake test suite on Python 3: baseline

Recorded with `devenv/run bash /rmake/rmake_test/baseline.sh </dev/null` (plain
`devenv/run`, no extra capabilities). Task 6.2. The run takes about 8 minutes.

## Environment

- rmake HEAD ed8858d plus the uncommitted 6.2 changes; conary HEAD 933f6cad0
- Python 3.15.3 (Fedora 45 container, aarch64), uid 501, CapEff 0 (no CAP_SYS_ADMIN, no CAP_SYS_CHROOT)
- Harness from the conary checkout, confirmed in env.txt:
  `/src/testharness/testrunner`, `/src/testharness/testutils`, `/src/conary_test`
- Collection: 371 tests, 0 collection errors (`collect_ignore` is empty)
- Crashed or timed-out ids: none (every file wrote XML; no per-test timeouts)
- rmake/py3tests: 46 passed, 1 skipped (40 original, 6 new in
  test_rmake_test_harness.py, 1 skipped from 6.4's test_chroot_helper.py)

## Totals

371 ids: 130 passed, 219 failed, 22 skipped, 0 errors. The unit_test tree has
26 passed and 11 failed; most of the 219 failures are in functional_test and
share two root causes (A and B below).

## Per module

| module | passed | failed | skipped | errors |
|---|---|---|---|---|
| rmake_test_functional_test_authtest | 0 | 2 | 0 | 0 |
| rmake_test_functional_test_buildtest_buildcfgtest | 6 | 1 | 0 | 0 |
| rmake_test_functional_test_buildtest_buildertest | 0 | 15 | 2 | 0 |
| rmake_test_functional_test_buildtest_buildjobtest | 3 | 0 | 0 | 0 |
| rmake_test_functional_test_buildtest_buildtrovetest | 1 | 0 | 0 | 0 |
| rmake_test_functional_test_buildtest_crosscompiletest | 0 | 1 | 0 | 0 |
| rmake_test_functional_test_buildtest_dephandlertest | 25 | 28 | 1 | 0 |
| rmake_test_functional_test_buildtest_failuretest | 1 | 0 | 0 | 0 |
| rmake_test_functional_test_buildtest_loadtrovestest | 0 | 5 | 0 | 0 |
| rmake_test_functional_test_buildtest_restarttest | 0 | 2 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_buildtest | 2 | 21 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_changesettest | 0 | 1 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_chroottest | 0 | 0 | 4 | 0 |
| rmake_test_functional_test_cmdlinetest_cmdlinetest | 18 | 7 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_committest | 2 | 12 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_deletetest | 0 | 1 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_monitortest | 0 | 6 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_querytest | 1 | 7 | 0 | 0 |
| rmake_test_functional_test_cmdlinetest_restarttest | 0 | 8 | 1 | 0 |
| rmake_test_functional_test_cmdlinetest_stoptest | 0 | 1 | 1 | 0 |
| rmake_test_functional_test_compattest | 1 | 0 | 0 | 0 |
| rmake_test_functional_test_dbtest_databasetest | 1 | 0 | 0 | 0 |
| rmake_test_functional_test_dbtest_jobstoretest | 5 | 0 | 0 | 0 |
| rmake_test_functional_test_dbtest_schematest | 0 | 2 | 0 | 0 |
| rmake_test_functional_test_errorstest | 0 | 1 | 0 | 0 |
| rmake_test_functional_test_libtest_apirpctest | 3 | 3 | 0 | 0 |
| rmake_test_functional_test_libtest_apiutiltest | 4 | 0 | 0 | 0 |
| rmake_test_functional_test_libtest_daemontest | 0 | 0 | 2 | 0 |
| rmake_test_functional_test_libtest_flavorutiltest | 9 | 0 | 0 | 0 |
| rmake_test_functional_test_libtest_localrpctest | 0 | 1 | 0 | 0 |
| rmake_test_functional_test_libtest_logfiletest | 0 | 3 | 0 | 0 |
| rmake_test_functional_test_libtest_plugintest | 0 | 1 | 0 | 0 |
| rmake_test_functional_test_libtest_procutiltest | 0 | 2 | 0 | 0 |
| rmake_test_functional_test_libtest_recipeutiltest | 0 | 4 | 0 | 0 |
| rmake_test_functional_test_libtest_repocachetest | 2 | 3 | 0 | 0 |
| rmake_test_functional_test_libtest_servertest | 0 | 4 | 1 | 0 |
| rmake_test_functional_test_pluginstest_messagebustest_envelopetest | 1 | 14 | 0 | 0 |
| rmake_test_functional_test_pluginstest_messagebustest_messagebustest | 2 | 0 | 0 | 0 |
| rmake_test_functional_test_pluginstest_messagebustest_messagestest | 1 | 0 | 0 | 0 |
| rmake_test_functional_test_pluginstest_messagebustest_methodtest | 2 | 0 | 0 | 0 |
| rmake_test_functional_test_pluginstest_multinodetest_dispatchertest | 0 | 7 | 3 | 0 |
| rmake_test_functional_test_pluginstest_multinodetest_multinodetest | 0 | 4 | 0 | 0 |
| rmake_test_functional_test_pluginstest_nodetest_commandtest | 0 | 3 | 0 | 0 |
| rmake_test_functional_test_pluginstest_nodetest_nodecfgtest | 1 | 0 | 0 | 0 |
| rmake_test_functional_test_pluginstest_nodetest_nodetest | 0 | 7 | 0 | 0 |
| rmake_test_functional_test_pluginstest_plugintest | 1 | 1 | 0 | 0 |
| rmake_test_functional_test_rmaketest | 0 | 3 | 0 | 0 |
| rmake_test_functional_test_servertest_daemontest | 0 | 0 | 2 | 0 |
| rmake_test_functional_test_servertest_servertest | 0 | 5 | 0 | 0 |
| rmake_test_functional_test_workertest_cooktest | 5 | 3 | 1 | 0 |
| rmake_test_functional_test_workertest_resolvertest | 3 | 9 | 0 | 0 |
| rmake_test_functional_test_workertest_rootfactorytest | 1 | 6 | 3 | 0 |
| rmake_test_functional_test_workertest_rootmanagertest | 3 | 1 | 0 | 0 |
| rmake_test_functional_test_workertest_rootservertest | 0 | 0 | 1 | 0 |
| rmake_test_functional_test_workertest_workertest | 0 | 3 | 0 | 0 |
| rmake_test_unit_test_buildtest_buildertest | 0 | 2 | 0 | 0 |
| rmake_test_unit_test_buildtest_buildjobtest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_buildtest_buildstatetest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_buildtest_buildtrovetest | 4 | 0 | 0 | 0 |
| rmake_test_unit_test_buildtest_dephandlertest | 2 | 0 | 0 | 0 |
| rmake_test_unit_test_buildtest_imagetrovetest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_buildtest_rmakeconfigtest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_buildtest_trovesettingstest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_cmdlinetest_buildcmdtest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_cmdlinetest_cmdlinetest | 2 | 0 | 0 | 0 |
| rmake_test_unit_test_cmdlinetest_helpertest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_cmdlinetest_querytest | 0 | 1 | 0 | 0 |
| rmake_test_unit_test_dbtest_jobstoretest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_libtest_apiutilstest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_libtest_chrootcachetest | 1 | 4 | 0 | 0 |
| rmake_test_unit_test_libtest_recipeutiltest | 0 | 1 | 0 | 0 |
| rmake_test_unit_test_servertest_servercfgtest | 2 | 1 | 0 | 0 |
| rmake_test_unit_test_workertest_commandtest | 1 | 0 | 0 | 0 |
| rmake_test_unit_test_workertest_imagecommandtest | 1 | 1 | 0 | 0 |
| rmake_test_unit_test_workertest_rbuilderclienttest | 3 | 0 | 0 | 0 |
| rmake_test_unit_test_workertest_workertest | 1 | 1 | 0 | 0 |
| TOTAL | 130 | 219 | 22 | 0 |

## Failures by cause

Counts are triage signatures (a test can show more than one). The triage
classes `unknown` and `bytes/str: other` are mostly the causes below.

### A. rmakehelp starts the rMake server with a removed API (about 60 tests)

`rmakehelp.startRmakeServer`, `getRmakeHelper` and the node helpers were never
updated for the "Overhaul RPC server architecture" change. The server is now
`rMakeServer(cfg, serverLogger)` behind `rmake/server/wsgi_server.py`.

- 22 x `TypeError: rMakeServer.__init__() got an unexpected keyword argument 'pluginMgr'` (startRmakeServer)
- 29 x `TypeError: rMakeServer.__init__() got an unexpected keyword argument 'quiet'` (getRmakeHelper)
- 10 x `AttributeError: 'rMakeConfiguration' object has no attribute 'getServerUri'. Did you mean '.getServerUris'` (getNodeCfg)
- `RuntimeError: Server died with status 1` follows from the first (the child's
  traceback is now appended to the message from rmake-out.log)

Follow-up: port the server and client start-up in rmakehelp to the wsgi server.

### B. rMake's internal repository does not start (about 50 tests)

- 18 x `ValueError: too many values to unpack (expected 2)` at
  `rmake/server/repos.py:addUser` -> `conary/repository/netrepos/fsrepos.py:167`
  (the fsrepos constructor arguments changed in the Conary port)
- 31 x `conary.repository.errors.OpenError: ... http://rmake:<PASSWD>@localhost:N: Connection refused`
  at `rephelp_old.py:addComponent` / `Component`, the knock-on effect
- 4 x `AttributeError: 'NetworkRepositoryServer' object has no attribute 'repos'` (its `__del__`)
- 16 x `RuntimeError: No active exception to reraise` at
  `rmake/messagebus/busclient.py:_connect` (message bus start-up fails, Python 3 bare `raise`)

### C. bytes/str in rmake itself (about 20 tests)

- `rmake/messagebus/envelope.py` `write`/`thawFromStream`/`__call__`: `TypeError: a bytes-like object is required, not 'str'`, `string argument expected, got 'bytes'` (14 envelopetest tests)
- `repocachetest`: `assert b'hello world!\n' == 'hello world!\n'`, `string argument expected, got 'bytes'`
- `rootfactory.createConaryRc` (5): `AttributeError: 'NoneType' object has no attribute 'close'`

### D. Gaps in the rebuilt conary test harness (9 tests; conary-owned, not copied)

Closed in 6.3: `replaceFunctionOnce`, `mockFunction`, `_Manager.setReturns`,
`popCall` and the `mockMethod` default (see "After 6.3"). Still open:
`mockClass(mock_runInit=, mockEnable=)`, `sock_utils.findPorts`, `apache_server`.

- (closed in 6.3) `testutils.mock` lacked `replaceFunctionOnce` (chrootcachetest x4, servercfgtest), `mockFunction` (recipeutiltest), `_Manager.setReturns` and `popCall` (buildertest, imagecommandtest)
- (open) `testutils.mock` lacks the `mockClass(mock_runInit=, mockEnable=)` keywords
- `testutils.sock_utils.findPorts` missing (apirpctest x2; `testhelp.findPorts` exists)
- `testutils.apache_server` is absent from the rebuilt harness; the Apache server classes were removed from rephelp_old as in conary_test/rephelp.py

### E. Python 3 leftovers in tests and rmake

- `sys.exc_clear` (apirpctest.testFreezeThawException); `SyntaxError: Missing parentheses in call to 'print'` (2); `KeyError: 'cpu MHz'` in `rmake/lib/procutil.getCpuInfo` (aarch64 /proc/cpuinfo has no such field); `copyfile() missing 1 required positional argument: 'dst'` (2); `TypeError: find() argument 1 must be str, not bytes`
- `cookTrove() got an unexpected keyword argument 'builtTroves'`; `module 'rmake.build.builder' has no attribute 'EventHandler'` (builder moved EventHandler to builderproxy)
- `'<' not supported between instances of 'MockObject'` (unit buildertest.testInitializeBuild)
- dephandlertest `testLoadedSpecsRespectArch` expects x86 (container is aarch64)
- `OSError: [Errno 9] Bad file descriptor` (16 lines, mostly in log/daemon helpers) and `AssertionError: assert False/None` in checkCall (4): not yet triaged

### F. Not yet triaged

The remaining `unknown` failures (single occurrences, assertion mismatches in
buildcfgtest, dephandlertest, resolvertest, cmdlinetest) need reading one by
one once A and B are fixed, because most of them currently sit behind A or B.

## Skips by reason

- 7 x `needs CAP_SYS_ADMIN for chroothelper (mount and chroot); run as root with the rMake devenv entry point`:
  chroottest (4), rootfactorytest testChrootFactory, testChrootFactory2, testPerlReqs.
  The check is `rmakehelp.requireChrootPrivileges()`, on CapEff, and runs before any other work.
  Tests on the fake root (rootmanagertest.testFakeChroot) still run.
- 6 x `Skipped` with no reason: bare `raise testhelp.SkipTestException` in the tests (stoptest, restarttest, dispatchertest and others)
- 2 x `Fails in bamboo`, 2 x `Failing test in bamboo`, 2 x `Test is unreliable`: skips already in the test sources
- 1 x `rmake.worker.recorder no longer exists`: dispatchertest.testLogger (module removed in 4070fe2; needs porting to rmake.server.log_server)

Other chroot-related tests (cooktest, workertest, buildertest) fail before they
reach chroothelper, because of A and B. When those are fixed, re-run with the
6.4 entry point and add `requireChrootPrivileges()` to any that then fail on
mount or chroot.

## Collection fixes made in this task

rmake_test (harness level):

- `rephelp_old.py`: `import new` removed (`new.instancemethod(f, None, cls)` is plain `f`); `M2Crypto` import removed and the SSL test server uses conary's `makeServerContext`; the Apache server, proxy and mixin classes, server map and `useApache` option removed, as in conary_test/rephelp.py; `RepositoryServer.initPort` added (was in the old base_server); `os_utils.osExec` replaced by `os.execv`; pathId handled as bytes in `Component`; `_isIndividual()` returns False; undefined `e` in the repository open error path fixed; `testsuite` import dropped
- `rmakehelp.py`: `rMakeSqliteServer` (gone from sqlharness) replaced by a `RepositoryDatabase` subclass that creates the rmake and anonymous users; `requireChrootPrivileges`; server child traceback and rmake-out.log tail on startup failure
- `urllib2`, `file`, `time`, `testsuite`, `testsetup`, `asyncore`, `new`, `recorder` and `m2xmlrpclib` undefined or missing names fixed in authtest, buildcmdtest, daemontest, buildjobtest, logfiletest, commandtest, dispatchertest, rbuilderclienttest and the nine files that raised `testsuite.SkipTestException` (now `testhelp.SkipTestException`)

Under rmake/: none.

## Container note

`/rmake/commands/gen-cert.sh` prints `hostname: command not found` because the
devenv image has no `hostname`. It is not fatal (the common name falls back to
localhost.localdomain). Adding the package needs a Dockerfile change, which was
not made.

## After 6.3

Task 6.3 (unit and smoke tests). Re-run of `baseline.sh` once, same
environment as above (rmake HEAD a94956a plus uncommitted 6.2/6.3 changes).

Totals: 371 ids: 142 passed, 207 failed, 22 skipped, 0 errors as primary
outcomes (was 130 / 219 / 22 / 0). Two functional tests that already failed
(`nodetest.commandtest.testStopCommand`, one in `nodetest.nodetest`) now also
report a teardown error, `After test finished, pids ... were not dead!`; their
primary failure (cause A) is unchanged.

- unit_test: 37 passed, 0 failed, 0 skipped (was 26 / 11).
- smoke_test: 0 tests collected (the package holds only `__init__.py`).
- rmake/py3tests: 48 passed, 1 skipped (was 46 / 1): two new tests,
  `test_jobstore_unicode.py` and `test_wire.py::test_http_xmlrpc_bytes_and_str_fields_unchanged`.
  The skip is `test_chroot_helper.py:108`, needs root with CAP_SYS_ADMIN
  (run under `devenv/run-rmake --root`).
- functional_test: one module changed, `cmdlinetest.cmdlinetest` 18 -> 19
  passed (7 -> 6 failed), from the new harness helpers or the query.py output
  fix. All other functional modules have the same counts; they still fail on
  causes A, B and C (6.5-6.7).
- Skips: unchanged, the 22 listed under "Skips by reason". unit_test and
  smoke_test have none.

Fixes behind the 11 unit tests:

- Conary harness (`testharness/testutils/mock.py`, tests in
  `py3tests/test_testutils_mock.py`): `_Manager.setReturns` (queue, last value
  sticks), `_Manager.popCall`, `mockFunction`, `replaceFunctionOnce` (also
  undone by `unmockAll`), and `mockMethod` without a return value now returns
  a stable MockObject, as upstream did, instead of None
  (workertest.testStopCommand, buildertest.testBuild, imagecommandtest,
  recipeutiltest, servercfgtest).
- chrootcachetest (4): stale test. Production fingerprints are bytes
  (`sha1FromString`, `sha1ToString` needs bytes), so the tests now pass
  `b'hash' * 5`. testStore also expects the class as first argument of the
  patched classmethod `ChrootManifest.store`, which the harness keeps a
  classmethod. `chrootcache.py` docstrings now say bytes.
- buildertest.testInitializeBuild: the builder sorts BuildTroves, which define
  `__lt__`; Python 2 ordered the mocks by id. The test uses a MockObject
  subclass ordered by id.
- querytest.testDisplaySettings: real rMake defect. `rmake/cmdline/query.py`
  bound `out=sys.stdout` at import time, ignoring later redirection. The
  defaults are now `None`, resolved to `sys.stdout` at call time.
