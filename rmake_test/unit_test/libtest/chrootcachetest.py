#
# Copyright (c) SAS Institute Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

from testutils import mock

from rmake_test import rmakehelp
from rmake.lib import chrootcache
from rmake.lib import locking
from rmake.worker.chroot.rootmanifest import ChrootManifest
from conary.lib import util
import subprocess
import os
import tempfile


class LocalChrootCacheTest(rmakehelp.RmakeHelper):
    def setUp(self):
        rmakehelp.RmakeHelper.setUp(self)
        self.cacheDir = self.workDir + '/chrootcache'
        self.chrootCache = chrootcache.LocalChrootCache(self.cacheDir)

    def _mkdirChain(self, *args, **kw):
        self.assertTrue(len(args) == 1)
        self.assertTrue(args[0].endswith('/work/chrootcache'))

    def testStore(self):
        def call(*args, **kw):
            expected = 'tar -cC /some/dir . | gzip -1 - > %s/6861736868617368686173686861736868617368.ABC123.tar.gz' %self.cacheDir
            self.assertEqual(args, (expected,))
            self.assertTrue(kw == dict(shell=True))

        def mkstemp(*args, **kw):
            return (
                os.open('/dev/null', os.O_WRONLY),
                '%s/6861736868617368686173686861736868617368.ABC123.tar.gz' %
                    self.cacheDir)

        def rename(*args, **kw):
            pass

        mock.replaceFunctionOnce(subprocess, 'call', call)
        mock.replaceFunctionOnce(util, 'mkdirChain', self._mkdirChain)
        mock.replaceFunctionOnce(tempfile, 'mkstemp', mkstemp)
        mock.replaceFunctionOnce(os, 'rename', rename)
        mock.mock(ChrootManifest, 'store')
        mock.mock(locking, 'LockFile')
        self.chrootCache.store(b'hash' * 5, '/some/dir')
        # ChrootManifest.store is a classmethod; the harness keeps a patched
        # classmethod a classmethod, so the class is the first argument.
        ChrootManifest.store._mock.assertCalled(ChrootManifest, '/some/dir', '%s/6861736868617368686173686861736868617368.tar.gz' % self.cacheDir)
        locking.LockFile._mock.assertCalled('%s/6861736868617368686173686861736868617368.tar.gz.lock' % self.cacheDir)

    def testRestore(self):
        def call(*args, **kw):
            expected = 'zcat %s/6861736868617368686173686861736868617368.tar.gz | tar -xmC /some/dir' %self.cacheDir
            self.assertEqual(args, (expected,))
            self.assertTrue(kw == dict(shell=True))

        mock.replaceFunctionOnce(subprocess, 'call', call)
        self.chrootCache.restore(b'hash' * 5, '/some/dir')

    def testHasChroot(self):
        def isfile(*args, **kw):
            self.assertTrue(kw == {})
            expected = '%s/6861736868617368686173686861736868617368.tar.gz' %self.cacheDir
            self.assertEqual(args, (expected,))
            return True

        mock.replaceFunctionOnce(os.path, 'isfile', isfile)
        self.assertTrue(self.chrootCache.hasChroot(b'hash' * 5))

        def isfile(*args, **kw):
            self.assertTrue(len(args) == 1)
            self.assertTrue(kw == {})
            self.assertTrue(args[0].endswith('/work/chrootcache/6861736868617368686173686861736868617368.tar.gz'))
            return False

        mock.replaceFunctionOnce(os.path, 'isfile', isfile)
        self.assertTrue(not self.chrootCache.hasChroot(b'hash' * 5))

    def test_fingerPrintToPath(self):
        path = self.chrootCache._fingerPrintToPath(b'hash' * 5)
        self.assertEqual(path, self.cacheDir + '/6861736868617368686173686861736868617368.tar.gz')


class ChrootCacheInterfaceTest(rmakehelp.RmakeHelper):
    def testChrootCacheInterface(self):
        intf = chrootcache.ChrootCacheInterface()
        self.assertRaises(NotImplementedError, intf.store, 'foo', 'dir')
        self.assertRaises(NotImplementedError, intf.restore, 'foo', 'dir')
        self.assertRaises(NotImplementedError, intf.hasChroot, 'foo')
