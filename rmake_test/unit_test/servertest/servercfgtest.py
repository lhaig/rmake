#!/usr/bin/python3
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


import pwd

from testutils import mock
from rmake_test import rmakehelp
from rmake.server import servercfg
from rmake.lib import chrootcache
from rmake import errors, constants
from conary.lib import cfgtypes

class CfgChrootCacheTest(rmakehelp.RmakeHelper):
    def testCfgChrootCache(self):
        c = servercfg.CfgChrootCache()
        self.assertEqual(c.parseString('local /path/to/cache'),
                             ('local', '/path/to/cache'))
        self.assertRaises(cfgtypes.ParseError, c.parseString, 'foo')
        self.assertRaises(cfgtypes.ParseError, c.parseString, 'foo bar baz bork')

        self.assertEqual(c.format(('local', '/path/to/cache')),
                             'local /path/to/cache')

class rMakeBuilderConfigurationTest(rmakehelp.RmakeHelper):
    def testGetChrootCache(self):
        c = servercfg.rMakeBuilderConfiguration()

        # test no setting
        self.assertEqual(c.getChrootCache(), None)
        self.assertEqual(c._getChrootCacheDir(), None)

        # test a valid setting
        c.configLine('chrootcache local /path/to/cache')
        chrootCache = c.getChrootCache()
        self.assertTrue(isinstance(chrootCache, chrootcache.LocalChrootCache))
        self.assertEqual(c._getChrootCacheDir(), '/path/to/cache')

        # test checkBuildSanity - need to mock out some bits for that
        def getpwuid(*args):
            class struct_passwd:
                pass
            p = struct_passwd()
            p.pw_name = constants.rmakeUser
            return p
        mock.replaceFunctionOnce(pwd, 'getpwuid', getpwuid)
        mock.mockMethod(c._checkDir, True)
        c.checkBuildSanity()
        self.assertEqual(c._checkDir._mock.calls,
                             [
            (('buildDir', '/var/rmake'), ()),
            (('chroot dir (subdirectory of buildDir)', '/var/rmake/chroots', 'rmake', 448), ()),
            (('chroot archive dir (subdirectory of buildDir)', '/var/rmake/archive', 'rmake', 448), ()),
            (('chroot cache dir (subdirectory of buildDir)', '/path/to/cache', 'rmake', 448), ())
            ])

        # test an invalid setting
        c.configLine('chrootcache unknown /path/to/cache')
        try:
            c.getChrootCache()
            self.fail('exception expected was not raised')
        except Exception as e:
            self.assertTrue(isinstance(e, errors.RmakeError))
            start = "Unknown chroot cache type of 'unknown' specified. Valid types are:"
            if not str(e).startswith(start):
                self.fail("%r should start with %r" % (str(e), start))

    def testLocalRepoMap(self):
        """
        Test that single-node servers are configured to use 'localhost' for
        contacting the repository.
        """
        cfg = servercfg.rMakeConfiguration()
        self.assertEqual(cfg.hostName, 'localhost')
