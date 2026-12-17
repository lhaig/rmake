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


"""
Wrapper for starting the repository browser
"""
import os
import secrets
import signal
import sys

if __name__ == '__main__':
    if 'CONARY_PATH' in os.environ:
        sys.path.insert(0, os.environ['CONARY_PATH'])
    if 'RMAKE_PATH' in os.environ:
        sys.path.insert(0, os.environ['RMAKE_PATH'])

import time
import os

from conary import conarycfg
from conary import dbstore
from conary.repository import netclient
from conary.lib import log, util
from conary.repository.netrepos.netserver import NetworkRepositoryServer
from conary.repository.errors import UserNotFound
oldExcepthook = sys.excepthook
try:
    from conary.server import server
except:
    # some versions of conary.server.server set the sys.excepthook 
    # at the import level.  But it has important classes that I must
    # use as a library.  So I make sure to reset the excepthook after importing
    # it.
    sys.excepthook = oldExcepthook
    raise

sys.excepthook = oldExcepthook

from rmake import compat
from rmake import errors
from rmake.lib import logfile
from rmake.server import servercfg

conaryDir = sys.modules['conary'].__path__[0]

def makeRepositoryConfig(cfg):
    """Build the conary ServerConfig for rMake's internal repository."""
    serverConfig = os.path.join(cfg.getReposDir(), 'serverrc')
    if os.path.exists(serverConfig):
        os.unlink(serverConfig)
    serverCfg = server.ServerConfig(os.path.join(cfg.getReposDir(), 'serverrc'))
    serverCfg.repositoryDB = ('sqlite', cfg.getReposDbPath())
    # contentsDir is a CfgContentStore, so it has to go through the parser
    serverCfg.configKey('contentsDir', cfg.getContentsPath())
    serverCfg.port = cfg.getReposInfo()[1]
    serverCfg.configKey('serverName', cfg.reposName) # this works with either
                                                     # 1.0.16 or 1.0.17+
    serverCfg.logFile = cfg.getReposDir() + '/repos.log'
    serverCfg.logFile = None

    # Transfer SSL settings from rMake config object
    if hasattr(server, 'SSL') and server.SSL:
        # The server supports starting in SSL mode
        serverCfg.useSSL = cfg.reposRequiresSsl()
        serverCfg.sslCert = cfg.sslCertPath
        serverCfg.sslKey = cfg.sslCertPath
    elif cfg.reposRequiresSsl():
        raise errors.RmakeError('Tried to start repository at %s, but missing ssl server library: Please install m2crypto' % (cfg.getRepositoryUrl(),))
    return serverCfg

def setupReposUser(cfg):
    """Make sure cfg.reposUser names the account rMake uses on its internal
    repository, creating the password on first use.

    Call it in the server process before forking the repository and the RPC
    server, so that both see the same user list; a user added only in the
    forked repository process never reaches the clients (getRepositoryInfo).
    """
    reposDir = '%s/repos' % cfg.serverDir
    util.mkdirChain(reposDir)
    # reposUser may also hold credentials for upstream repositories
    if cfg.reposUser.find(cfg.reposName):
        return
    passwordFile = reposDir + '/password'
    if os.path.exists(passwordFile):
        with open(passwordFile) as f:
            password = f.readline()[:-1]
    else:
        password = secrets.token_hex(8)
        fd = os.open(passwordFile, os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                     0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(password + '\n')
    cfg.reposUser.addServerGlob(cfg.reposName, 'rmake', password)


def startRepository(cfg, fork = True, logger=None):
    global conaryDir
    if logger is None:
        logger = log

    setupReposUser(cfg)

    serverCfg = makeRepositoryConfig(cfg)

    (driver, database) = serverCfg.repositoryDB
    db = dbstore.connect(database, driver)

    # Note - this will automatically migrate this repository! 
    # Since this is a throwaway repos anyway, I think that's
    # acceptable.
    compat.ConaryVersion().loadServerSchema(db)
    db.commit()
    db.close()

    user, password = cfg.reposUser.find(cfg.reposName)
    addUser(serverCfg, user, password, write=True)
    if not serverCfg.useSSL:
        # allow anonymous access if we're not securing this repos
        # by using SSL - no use securing access if it's all going to be
        # viewable via tcpdump.
        addUser(serverCfg, 'anonymous', 'anonymous')

    if fork:
        pid = os.fork()
        if pid:
            try:
                pingServer(cfg)
            except:
                killServer(pid)
                raise
            logger.info('Started repository "%s" on port %s (pid %s)' % (
                                                            cfg.reposName,
                                                            serverCfg.port,
                                                            pid))
            return pid
        elif hasattr(logger, 'close'):
            logger.close()
    try:
        os.chdir(cfg.getReposDir())
        serverrc = open(cfg.getReposConfigPath(), 'w')
        serverCfg.store(serverrc, includeDocs=False)
        util.mkdirChain(os.path.dirname(cfg.getReposLogPath()))
        logFile = logfile.LogFile(cfg.getReposLogPath())
        logFile.redirectOutput(close=True)
        serverrc.close()
        os.execv('%s/server/server.py' % conaryDir,
                 ['%s/server/server.py' % conaryDir,
                  '--config-file', cfg.getReposConfigPath()])
    except Exception as err:
        print('Could not start repository server: %s' % err, file=sys.stderr)
        os._exit(1)

def makeProxyConfig(cfg):
    """The server configuration of the internal proxy."""
    serverCfg = server.ServerConfig(cfg.getProxyConfigPath())
    serverCfg.serverName = []
    serverCfg.proxyDB = ('sqlite', cfg.getProxyPath())
    serverCfg.changesetCacheDir = cfg.getProxyChangesetPath()
    serverCfg.proxyContentsDir = cfg.getProxyContentsPath()
    serverCfg.proxyAllowedUpstreams = cfg.getProxyUpstreams()
    serverCfg.trustedCerts = list(cfg.trustedCerts)
    serverCfg.port = cfg.getProxyInfo()[1]
    serverCfg.logFile = None

    # Transfer SSL settings from rMake config object
    if hasattr(server, 'SSL') and server.SSL:
        # The server supports starting in SSL mode
        serverCfg.useSSL = cfg.proxyRequiresSsl()
        serverCfg.sslCert = cfg.sslCertPath
        serverCfg.sslKey = cfg.sslCertPath
    return serverCfg

def startProxy(cfg, fork = True, logger=None):
    global conaryDir
    baseDir = cfg.getProxyDir()
    proxyPort = cfg.getProxyInfo()[1]

    util.mkdirChain('%s/repos' % baseDir)

    if os.path.exists(cfg.getProxyConfigPath()):
        os.unlink(cfg.getProxyConfigPath())
    serverCfg = makeProxyConfig(cfg)

    if fork:
        pid = os.fork()
        if pid:
            try:
                pingServer(cfg, cfg.getProxyUrl())
            except:
                killServer(pid)
                raise
            if logger:
                logger.info('Started proxy on port %s (pid %s)' % (proxyPort,
                                                                   pid))
            return pid
        elif hasattr(logger, 'close'):
            logger.close()
    try:
        util.mkdirChain(cfg.getProxyDir())
        os.chdir(cfg.getProxyDir())
        serverrc = open(cfg.getProxyConfigPath(), 'w')
        serverCfg.store(serverrc, includeDocs=False)
        util.mkdirChain(os.path.dirname(cfg.getProxyLogPath()))
        util.mkdirChain(cfg.getProxyContentsPath())
        logFile = logfile.LogFile(cfg.getProxyLogPath())
        logFile.redirectOutput(close=True)
        serverrc.close()
        os.execv('%s/server/server.py' % conaryDir,
                 ['%s/server/server.py' % conaryDir,
                  '--config-file', cfg.getProxyConfigPath()])
    except Exception as err:
        print('Could not start proxy server: %s' % err, file=sys.stderr)
        os._exit(1)

def pingServer(cfg, proxyUrl=None):
    conaryCfg = conarycfg.ConaryConfiguration(False)
    conaryCfg.repositoryMap = cfg.getRepositoryMap()
    conaryCfg.user = cfg.reposUser
    if proxyUrl:
        if hasattr(conaryCfg,'proxyMap'):
            conaryCfg.proxyMap.addStrategy('*', [proxyUrl],
                    replaceScheme='conary')
        else:
            conaryCfg.conaryProxy['http'] = proxyUrl
            conaryCfg.conaryProxy['https'] = proxyUrl

    # Only the repository is needed; ConaryClient would also open the local
    # conary database, which may not exist on a build server.
    repos = netclient.NetworkRepositoryClient(conaryCfg)
    lastErr = None
    for i in range(0,20000):
        try:
            repos.c[cfg.reposName].checkVersion()
        except Exception as err:
            lastErr = err
            time.sleep(.1)
        else:
            return True
    raise lastErr

def killServer(*pids):
    for pid in pids:
        os.kill(pid, signal.SIGTERM)

def addUser(cfg, name, password=None, write=False):
    baseUrl="http://127.0.0.1:%s/" % (cfg.port,)
    netRepos = NetworkRepositoryServer(cfg, baseUrl)
    try:
        netRepos.auth.userAuth.getUserIdByName(name)
    except UserNotFound: # yuck, we need a hasUser interface
        netRepos.auth.addUser(name, password)
        if hasattr(netRepos.auth, 'addRole'):
            netRepos.auth.addRole(name)
            netRepos.auth.addRoleMember(name, name)
        netRepos.auth.addAcl(name, None, None, write, False)
    else:
        netRepos.auth.changePassword(name, password)

if __name__ == '__main__':
    sys.excepthook = util.genExcepthook()
    rmakeConfig = servercfg.rMakeConfiguration(True)
    startRepository(rmakeConfig, fork=False)
