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

## After 6.5a

Task 6.5a (functional harness and server start-up). Re-run of `baseline.sh`
once, same environment as above (rmake HEAD 66e055b plus uncommitted
6.2-6.5a changes). No Conary production change.

Totals: 371 ids: 199 passed, 149 failed, 22 skipped, 1 error as primary
outcomes (was 142 / 207 / 22 / 0 after 6.3). The one error is a teardown error
in `workertest.rootfactorytest` (`OSError: [Errno 9] Bad file descriptor`,
cause E below). No `pids ... were not dead` teardown errors, and no leftover
processes after a run: `stopRmakeServer` now SIGTERMs the server and sweeps its
process group.

Causes A, B and C are gone from the re-run. Greps over the JUnit XML find none
of: `unexpected keyword argument 'pluginMgr'`, `getServerUri`,
`too many values to unpack`, `No active exception to reraise`,
`'NoneType' object has no attribute 'close'`, `no attribute 'repos'`.
`unexpected keyword argument 'quiet'` still appeared in rmaketest (testBasic,
testMultipleContexts: the tests built `rMakeServer(uri, cfg, None, quiet=True)`
themselves); both tests were ported to `startRmakeServer(protocol='unix')`
after the run and now fail later (see G). Their acceptance rests on a
targeted re-run of rmaketest, not the full baseline: no `quiet`, `pluginMgr`,
`getServerUri`, unpack or reraise signature; testBasic times out (I),
testExternalServer fails on `UserInformation.remove`, testMultipleContexts on
ECONNREFUSED. envelopetest: 15 passed.

Per-module changes (passed, compared with the 6.2 table above): authtest
0 -> 2; envelopetest 1 -> 15; cmdlinetest.buildtest 2 -> 9; cmdlinetest.cmdlinetest
18 -> 19 (6.3); committest 2 -> 3; querytest 1 -> 6; restarttest 0 -> 5;
dephandlertest 25 -> 28; servertest 0 -> 3; cooktest 5 -> 6; resolvertest
3 -> 6; multinodetest 0 -> 2; dispatchertest 0 -> 6; nodetest.commandtest
0 -> 1. The message bus tests were already passing. Unit tests: 37 passed.
rmake/py3tests: 68 passed, 1 skipped (root-only).

### What fixed A, B and C (and what was found on the way)

- B: `repos.startRepository` assigned a plain string to `contentsDir`, which is a
  `CfgContentStore` (parsed form `('legacy', [path])`); now set with
  `configKey`. The config builder is `repos.makeRepositoryConfig`.
  `pingServer` opened the local conary database through `ConaryClient` (fails
  with no `/var/lib/conarydb`) and ended with a bare `raise`; it now uses
  `NetworkRepositoryClient` and re-raises the last error.
- Conary's proxy refuses every upstream unless listed in
  `proxyAllowedUpstreams`; rMake's own proxy ping hung for ever. New
  `rMakeConfiguration.proxyAllowedUpstreams` (default empty) plus the rMake
  repository host are written to the proxy config (`getProxyUpstreams`). The
  test helper allows `localhost:*` and `127.0.0.1:*`. Operators must now list
  the external repositories builds pull from (documented in rmake-server.8).
- C: `busclient._connect` re-raises the refused error; envelopetest was a Python
  2 test file (str payloads and frozen data) and was ported to bytes, the
  production envelope was already bytes (only `Envelope.truncate` changed: it
  now leaves the position at the new end and updates the payload size, as the
  test expects); `createConaryRc` uses `with`
  so a failed open is logged instead of masked, and `canChroot` is False when
  there is no `rmake` user.
- A: `rmakehelp.startRmakeServer` starts `daemon.RmakeServerProc` in its own
  process group with `rmakeUrl = [uri]`; gunicorn's config reload is pointed
  at the test cfg in the child only. `getRmakeHelper` builds
  `rMakeServer(cfg, ServerLogger)`; `getServerUri` calls use
  `getServerUris()[0]`. Helper bugs fixed: `waitThenKill` compared the
  `signal` module, `checkRmakeServer` used `errno.ESEARCH`, and tearDown stopped
  the servers after the repository teardown had deleted their directories (now
  before).
- Production start-up bugs the new helper exposed: `nodestore.getSlotCount`
  (`max(None, 1)` when no node is active, killed the server main loop);
  no-proxy config started a proxy that died (`_startProxy`, `isExternalProxy`);
  blocking waits that Python 3 no longer interrupts on a signal (message bus
  `poll2(timeout=None)`, dispatcher 10 s, server 10 s) made every shutdown take
  the 20 s kill timeout, now 1 s; `procutil.getCpuInfo` raised `KeyError` on
  aarch64 (no `cpu MHz` or `model name`), which stopped worker nodes from
  starting; `ShimTransport` lacked `ok`, which `rMakeServer._dispatch` needs.

py3tests added in rmake/py3tests: `test_internal_repos.py` (2),
`test_busclient_connect.py` (1), `test_rootfactory_conaryrc.py` (3),
`test_proxy_upstreams.py` (4), `test_server_startup.py` (5),
`test_shim_transport.py` (3), `test_procutil_cpuinfo.py` (2). Functional tests
used as the failing tests: envelopetest (14), authtest (2),
committest/deletetest/stoptest/multinodetest start-up.

### Next causes now visible

G. Message bus not reachable from tests that do not start a server (about 30):
`ConnectionRefusedError: [Errno 111] ECONNREFUSED` at
`rmake/lib/_asyncore.py:connect` (22: buildertest 15, crosscompiletest,
loadtrovestest, restarttest, rmaketest-style in-process builders) and
`RuntimeError: Exception from server: ... ECONNREFUSED` at
`multinode/server/subscriber.py:stopJob` (3: stoptest.testStopQueuedJob and two
more). The tests build a `Builder` or a `getRmakeHelper()` shim server in the
test process; in the merged architecture those talk to a message bus that the
harness does not start. Needs a bus started by the helper (`startMessageBus`
exists) and `messageBusPort` pointed at it.

H. Tests written for the removed in-process server (about 25):
`AttributeError: module 'rmake.build.subscriber' has no attribute
'_RmakeServerPublisherProxy'` (5, committest, monitortest `_subscribeServer`),
`ModuleNotFoundError: No module named 'rmake_plugins.multinode'` (2),
`module 'rmake.build.builder' has no attribute 'EventHandler'` (2, now
`builderproxy.EventHandler`), `cookTrove() got an unexpected keyword argument
'builtTroves'` (2), `TypeError: rMakeServer.__init__() got an unexpected
keyword argument 'quiet'` (rmaketest, ported afterwards), `'UserInformation'
object has no attribute 'remove'` at `servercfg.setServerName` (rmaketest
testExternalServer; conary's user list type changed).

I. Builds that need a chroot or the rmake users (about 20): `KeyError:
"getpwnam(): name not found: 'rmake'"` at `rootfactory.createRmakeUsers` (5) and
`Failed: Timeout (>120.0s) from pytest-timeout` (9: servertest.testFailingJobs,
committest.testCommitSource, buildtest.testCookBinaryGroup, rmaketest build
tests). The container has no `rmake` and `rmake-chroot` users (Dockerfile
change, needs approval) and no CAP_SYS_ADMIN outside `devenv/run-rmake`;
`CookError ... buildcmd._getPathList` (8) turned out to be tab-indented test
recipes, not the chroot (see After 6.5).
multinodetest tests that wait for a built job loop for ever without a chroot.

J. Event and assertion mismatches once the server runs: `AssertionError`
(9, nodetest.NodeTest2 testNodeServerFull and others), `assert False` (7,
multinodetest.testMultinodeStartNodeLate and others), committest output text
(`'\nCommitted ...' != ...`, 5), dephandlertest set comparisons (about 12,
BuildTrove sets; x86 expectation on aarch64 for testLoadedSpecsRespectArch),
`assert None` in servertest.testCollectChildren (3).

K. Harness gaps still open (conary-owned): `mockClass() got an unexpected
keyword argument 'mock_runInit'/'getCommandId'/'mockEnable'` (6, nodetest,
commandtest), `testutils.sock_utils.findPorts` (2, apirpctest),
`apache_server`.

E (still open): `sys.exc_clear`, `copyfile() missing 1 required positional
argument: 'dst'` (2, schematest.testMigrateAll), bytes/str in repocachetest
(`assert b'hello world!\n' == 'hello world!\n'` x2, `string argument expected,
got 'bytes'`), `encode() argument 'encoding' must be str, not None`
(localrpctest), `string indices must be integers` (buildcfgtest.testSubscribe),
`OSError: [Errno 9] Bad file descriptor` (3, rootfactorytest), recipeutiltest
`IndexError` (4).

## After 6.5

Task 6.5 (single-host build into a local repository). Two runs of `baseline.sh`
were made, both non-root under `devenv/run` like every earlier row. The first
exposed a regression of mine (`repos.setupReposUser` returned before creating
`<serverDir>/repos` when a repository user was already configured, so 22 tests
died with `unable to open database file`); the section below is the second run,
after the fix and its py3test. Afterwards eight test-side fixes were made in
`cmdlinetest/buildtest.py` and re-verified with a targeted run of that file
only (22 passed, `testCookBinaryGroup` excluded, see below); the totals here
are the baseline run, the buildtest effect is added separately.

Totals (baseline run): 375 ids: 211 passed, 138 failed, 26 skipped, 0 errors
(After 6.5a: 199 / 149 / 22 / 1). With the targeted buildtest.py re-run folded
in: 222 passed, 127 failed, 26 skipped. Unit tests: 37 passed. rmake/py3tests:
91 passed, 1 skipped (root-only). `devenv/test_run.sh`: all cases passed.

The 222 / 127 / 26 figure is derived, not a fresh run; treat it as provisional
until the next full baseline.

Cause I `CookError ... buildcmd._getPathList` (8) was not the chroot: the recipe
strings in `cmdlinetest/buildtest.py` were tab-indented, which Python 3 rejects
when loading the recipe. Fixed with the other buildtest.py test-side changes;
that file now passes 22 of 22 with `testCookBinaryGroup` excluded.

Per-module changes in passed (After 6.5a -> now): authtest 0 -> 2;
dephandlertest 25 -> 28; cmdlinetest.buildtest 6 -> 22 (with the test-side
fixes); committest 2 -> 3; cmdlinetest.restarttest 1 -> 5; the 16 "Bad file
descriptor" errors in workertest are gone (`testFakeChroot` restores the
redirected output in a `finally`, which pytest's capture needs).

### The end-to-end build (own subsection, needs root and CAP_SYS_ADMIN)

`rmake_test/e2e/` holds the recipe (`hello.recipe`, `hello.c`), `serverrc`,
`noderc`, the driver (`driver.sh`) and the pytest test (`test_e2e.py`). It runs
only under `devenv/run-rmake --root`; under `devenv/run` its 4 tests are
skipped (CapEff has no CAP_SYS_ADMIN, which implies non-root here):

    devenv/run-rmake --root sh -c 'mkdir -p /scratch && cd /scratch && \
        python3 -m pytest -c /rmake/pytest.ini /rmake/rmake_test/e2e'

Result: 4 passed in 32 s (repository already prepared; first run adds the
rpm fetch and the capsule/conary/conary-policy commits). What it does:

- Warren's scripts, unmodified, build a repository of 146 Fedora 45 capsules
  (294 troves with components) on `localhost@bootstrap:fc45` under
  `/build/rmake-e2e/bootstrap`, served on port 17720 (the baseline's 17710
  bootstrap is untouched). The commit-capsules verify step rejects any extra
  trove on that label, so `conary-policy` (git archive of `/policy`, built with
  `recipe conary-policy.recipe`) lives on a second label,
  `localhost@rmake:support`; the built package lives on `localhost@rmake:e2e`.
  The conary trove used in the chroot is committed from a snapshot of the
  checkout (uncommitted tracked changes included, `prds/` excluded) so that the
  chroot runs the Conary under test.
- `rmake-server` starts as root on `unix:///var/lib/rmake/socket` with its
  internal repository (`rmake-e2e`, port 7777) and proxy (7778); `rmake ping`
  succeeds. The merged architecture needs a separate `rmake-node`
  (`noderc`), which the driver starts too.
- `rmake build hello.recipe` creates the chroot, installs the buildreqs
  (gcc, glibc-devel, make, ...) from the capsule repository, cooks in it and the
  job reaches `Built`; `rmake commit` puts `hello=/localhost@rmake:e2e/1.0-N-1`
  into the local repository and `conary rq hello` lists exactly that version. N
  counts up on rerun because the repository outlives a run; the test pins the
  shape and that rq equals what commit reported.
- The Fedora `filesystem` capsule logs `cpio: mkdir failed on /afs - Device or
  resource busy` and rpm reports it failed to unpack. It is a warning
  here: `/afs` cannot be created in the container, the directory skeleton
  (bin, usr, etc, var, ...) is complete, and nothing in the build needs it. It is
  not hidden, it is in the job log.
- `chroothelper` must be setuid root, mode 4750 `root:rmake`, in
  `/usr/libexec/rmake`; the driver installs it there (container overlay; a bind
  mount would ignore the bit) and chroots, mounts and PID namespaces work
  within the `--cap-add SYS_ADMIN` that `run-rmake` adds, nothing wider.

Chroot-only functional tests under `run-rmake --root` (targeted run, 21 tests
selected, 10 passed, 11 failed): the failures are fixtures of the old rMake test
world and not the server: chroottest (3) needs the legacy message bus and
x86 `rpl:linux` repository from the harness (`IndexError` at chroottest.py:109
and timeouts; not examined further),
rootfactorytest testChrootFactory, testChrootFactory2 and testPerlReqs fail with
`No Such Arch aarch64` (the harness world has no arch dirs), testChrootCache
compares a hash computed from an x86 world, rootmanagertest.testFakeChroot
`assert False` (not examined further), and buildtest.testCookBinaryGroup,
committest.testCommitSource and testCommitSourceOnly time out in
`_asyncore.poll2` waiting for events (the same message bus gap as cause G).

### Production changes in 6.5 (each has a py3test in rmake/py3tests)

- `rmake/server/client.py` `ping()`: raised a bare `raise` outside an except
  (`No active exception to reraise`); now re-raises the last error or
  `OpenError`. `rmake/worker/chroot/rootserver.py` (ChrootClient.ping) and
  `rmake/multinode/admin.py` had the same bug. py3test: `test_ping_command.py`.
- New `rmake ping [--wait=SECONDS]` command (`cmdline/command.py`, `man/rmake.1`):
  step 2 of US-005 needs it.
- `rmake/lib/chrootcache.py` `findPartialMatch`: no cache dir is no match, not
  an exception. py3test: `test_chrootcache_empty.py`.
- `rmake/server/repos.py` new `setupReposUser(cfg)` (password from `secrets`,
  mode 0600 rather than 0700, created once), also called from
  `server/daemon.py` before the fork, otherwise the RPC server handed clients no
  repository user ("Insufficient permission to access repository"). py3tests:
  `test_internal_repos.py` (2 new).
- `rmake/lib/flavorutil.py` `getArch`: falls back to the first sorted Arch (an
  aarch64 flavor has none of the x86 ones the old code looked for) instead of
  None, which crashed recipe loading. py3test: `test_flavorutil_arch.py`.
- `rmake/lib/localrpc.py`: AF_UNIX sockets reject `TCP_NODELAY`
  (`disable_nagle_algorithm = False` on the Unix handler); `ServerProxy`
  encoding defaults to utf-8. py3test: `test_localrpc_unix.py`.
- `ChrootClient.checkSubscription`: `recv()` returns `b''` on Python 3, the
  assertion compared with `''` and killed the build after the cook finished.
  py3test: `test_chroot_checksubscription.py`.
- `rootfactory.clean`: the RPM `filesystem` package makes the chroot root
  0555, `rm -rf` of `tmp` then failed with Permission denied and the job
  failed after a successful cook. Directories owned by the cleaning user are
  made writable and the removal retried. py3test: `test_rootfactory_clean.py`.
- Conary (outside rmake): `conary/lib/util.py` `loadSourceModule` passed a
  `cfgtypes._Path` (a str subclass) to the loader; with bytecode caching on, the
  code object's `co_filename` is that subclass and `marshal` raises `ValueError:
  unmarshallable object`. This is why every cook in the chroot failed while
  `PYTHONDONTWRITEBYTECODE=1` hid it everywhere else. The path is now
  `str(path)`. py3test: `conary/py3tests/test_loadsourcemodule_path_subclass.py`.
- Test side: `workertest/rootmanagertest.py` `testFakeChroot` restores output;
  `cmdlinetest/buildtest.py` appended recipe lines with a tab (valid only in
  Python 2), used `.next()`, compared bytes with str, expected the Python 2
  `NameError` text and had a leading slash in `get_archive`.
- `devenv/Dockerfile` (conary): system users `rmake` and `rmake-chroot`, nothing
  else. Cause I "no rmake users" is gone: the createRmakeUsers `KeyError`s no longer
  appear.

### Remaining failures in buildtest, workertest and servertest, with reasons

None of these blocked the end-to-end build. Reasons marked "not diagnosed"
were not investigated in 6.5.

- buildtest.buildertest (15), crosscompiletest.testBasic, loadtrovestest (5),
  restarttest (2): `ConnectionRefusedError` to the message bus. These tests build
  a `Builder` in the test process; in the merged architecture it needs a bus the
  harness does not start (cause G, unchanged).
- buildtest.dephandlertest (25 of 54): set and order comparisons of BuildTrove
  sets (`x86`/`x86_64` expectations on an aarch64 host, testLoadedSpecsRespectArch)
  and cycle-message text. Not triaged one by one.
- buildtest.buildcfgtest.testSubscribe: `TypeError: string indices must be
  integers` (not diagnosed).
- cmdlinetest.buildtest.testCookBinaryGroup: waits for events from a server the
  test does not start (timeout), see above.
- servertest.servertest.testFailingJobs: times out waiting for BUILDING (not
  diagnosed; the test server has no build node); testListChroots: expects a
  chroot `foo` that is not reported (`[] != ['foo']`, not diagnosed).
- libtest.servertest (4: testCollectChildren, testKillPid, testKillPidHarder,
  testTry): `assert None` / empty log (not diagnosed).
- workertest.cooktest (2): `cookTrove()` no longer takes `builtTroves` (stale
  API); workertest.resolvertest (6): `assert result.success` is False (not
  diagnosed); workertest.workertest (3):
  `rmake.build.builder.EventHandler` moved to `builderproxy`, and
  `testWorker` `assert False`; rootfactorytest.testChrootCache: hash mismatch (not diagnosed);
  rootmanagertest.testFakeChroot: see above.
- Other: apirpctest `sock_utils.findPorts` (harness), `sys.exc_clear` (Python 2);
  committest/monitortest `_subscribeServer` (module removed with the in-process
  server); repocachetest bytes/str (3); logfiletest (3), schematest (2),
  rmaketest (3), nodetest (6), commandtest (2), multinodetest (2).

## After 6.7

Task 6.7 (multinode build, US-007, and the 6.6 security findings). rmake HEAD
3a4a592 plus uncommitted changes. No Conary production change.

### Multinode functional tests (pluginstest)

Targeted run of multinodetest, nodetest and messagebustest (45 ids): 31
passed, 11 failed, 3 skipped. The per-module counts equal After 6.5a, so the
bind and credential changes cost no test.

| module | passed | failed | skipped |
|---|---|---|---|
| multinodetest.dispatchertest | 6 | 1 | 3 |
| multinodetest.multinodetest | 2 | 2 | 0 |
| nodetest.nodetest | 1 | 6 | 0 |
| nodetest.commandtest | 1 | 2 | 0 |
| nodetest.nodecfgtest | 1 | 0 | 0 |
| messagebustest (all four files) | 20 | 0 | 0 |

Each failure and its reason (all as before 6.7, none from the bus bind, the
sanitized configs or the node credentials):

- dispatchertest.testNodeMessagesOutOfSync: after a node stops reporting CMD-1
  the test expects CMD-2 to stay queued (`[('CMD-2', 'session1')] != []`); the
  second command is assigned at once, the load-threshold gating the test
  relies on is not reproduced (not diagnosed).
- multinodetest.testMultinode, testMultinodeStartNodeLate: `assert False`
  waiting for a built job; the recipe fails to load in the aarch64 container
  (`No Such Arch x86_64`), and the node has no chroot there.
- nodetest.NodeTest.testNodePidDied, commandtest.testFailedBuildCommand,
  testPassedBuildCommand: `mockClass() got an unexpected keyword argument
  'mock_runInit'` (stale mock API in the rebuilt harness).
- nodetest.NodeTest2.testNodeServer, testNodeServerFull,
  testNodeServerInitializationFailure: `mockClass()` rejects `getCommandId`
  and `mockEnable` (same harness cause).
- nodetest.NodeTest2.testNodeRPCClient, testNodeServerSlowToConnect: `mock`
  `RuntimeError: connect to server error` (same harness cause).
- 3 skipped in dispatchertest: two bare `SkipTestException`, and testLogger
  (`rmake.worker.recorder` was removed).

The multinode path itself is covered by the end-to-end test (below), which
runs the dispatcher, the bus and the build node as separate processes in one
container and was green in both modes.

### End-to-end (US-007)

- The node registers under its configured name (`name e2e-node` in noderc):
  `rmake list nodes` shows it and the driver asserts the name (`node-name`).
  The node log shows `Received build command` for the build (`node-build`).
  The hosted build runs on the node and commits to localhost@rmake:e2e as before.
- Node loss: the driver builds `sleeper.recipe` (sleeps 120 s, local mode,
  built only, never committed), waits for Building, then `kill -KILL` on the
  node's process group. The job fails with `Worker node e2e-node disconnected
  while running sleeper:source`; the server pid is alive, `rmake ping` works
  and `rmake list nodes` no longer lists the node (`node-loss ok`). Chroot
  processes and mounts are cleaned up (`kill_node_leftovers`).
  Not covered by the e2e: a graceful SIGTERM of the node (the node then
  reports its own commandErrored, which does not name the node; the
  dispatcher's message is sent for whatever it still had assigned).
- Message bus bind: `bus-bind 127.0.0.1:50900, no other listener`, from
  /proc/net/tcp and tcp6 (LISTEN, address 0100007F only), in both modes.
- Bus traffic: in hosted mode a tap (bustap.py) subscribes to the command
  channel as an ordinary session and records raw payloads to a 0600 file.
  `bus-captured` shows the build commands it saw; `leak-bus 0` and
  `leak-rpc 0` (the getRepositoryInfo reply) hold, with the existing scanner
  control. The messagebus.log transcript is redacted and was not used as proof.

### Production changes in 6.7 (each has a py3test)

- server/server.py getRepositoryInfo: returns only the reposUser entry whose
  server is the internal repository (reposName), not the hosted/upstream
  account. getMessageBusInfo: for a bus rMake starts itself it returns
  127.0.0.1 instead of the container host name.
- server/servercfg.py: MESSAGE_BUS_BIND = '127.0.0.1'. server/daemon.py:
  the bus is bound to it (was '' on an AF_INET6 socket: every interface).
- multinode/server/messagebus.py: the listener picks AF_INET6 only when the
  host contains ':'; the standalone `--bind` default is 127.0.0.1 (was `::`).
- multinode/messages.py: BUILD, ACTION, LOAD and RESOLVE commands freeze their
  configurations as SanitizedBuildConfiguration (no user, entitlement,
  rmakeUser). ResolveJob.__freeze__ itself is unchanged.
- node/nodecfg.py: `reposUser` (same syntax as serverrc). multinode/
  workernode.py: the node adds its reposUser to each received configuration.
- multinode/server/dispatcher.py: nodeDisconnected reports every command the
  node still had as errored, naming the node (new DispatcherNodeClient.
  commandLost); NodeList.remove returns (node, commands) and no longer crashes
  for an unknown session.
- multinode/server/builderproxy.py: a second status for a settled command was
  a KeyError (the membership check came after the lookup); now it is ignored.

### Security findings

1. The message bus neither authenticates nor encrypts. ConnectionRequest
   carries user and password headers, but messagebus.handleMessage and
   completeConnection never check them; the transport is plain TCP; any
   registered session can subscribe to any destination. Any local process can
   connect, register as a worker node, subscribe to the command and event
   channels and read build commands (recipes, job configurations, trove
   data), or publish forged command status and events to fail or corrupt
   jobs. Binding to loopback (done here) limits this to local users;
   deployments with messageBusHost set expose it on the network. Recommend a
   per-node shared secret or mTLS session authentication plus TLS before any
   multi-host use. Not implemented in 6.7.
2. Residual: getRepositoryInfo still returns the internal repository account
   (`rmake`) to any client of the Unix socket, because `rmake build` commits
   the recipe source to the internal repository with it (the `anonymous`
   account there is read-only and absent over SSL). Any local user who can
   reach the socket has write access to the internal repository. Options:
   (i) as now (recommended); (ii) the server commits sources for the client
   (large change); (iii) anonymous write on the internal repository (weakens
   it, not recommended).
3. The node's configuration (noderc) now holds repository passwords. It must
   be 0600 and owned by the node's user.
