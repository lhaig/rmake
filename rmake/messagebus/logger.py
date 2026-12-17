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


import logging
from logging import handlers
import os
import re
import traceback

from conary.lib import util

from rmake.lib import logger


# Job configurations travel over the bus as XML-RPC and carry repository
# credentials (user, entitlement, rmakeUser); the transcript must not.
_SECRET_MEMBER = re.compile(
        r'(<name>(?:user|entitlement|rmakeUser)</name>\s*)'
        r'(<value>(?:<array><data>.*?</data></array>|<string>.*?</string>)</value>)',
        re.DOTALL)


def redactSecrets(text):
    """Replace the value of every user, entitlement and rmakeUser member."""
    return _SECRET_MEMBER.sub(
            r'\1<value><string>(hidden)</string></value>', text)


def _indent(text):
    return ' '*4 + '\n    '.join(text.split('\n'))


class MessageBusLogger(logger.ServerLogger):
    name = 'messagebus'
    messageFormat = '%(asctime)s - %(message)s'

    def __init__(self, name=None, logPath=None):
        logger.ServerLogger.__init__(self, name, logPath)
        self.messageLogger = logging.getLogger(self.name + '-transcript')
        self.messageLogger.setLevel(logging.WARNING)
        self.messageLogger.parent = None
        self._loggers.append(self.messageLogger)
        self.messageFileHandler = None
        self.messageConsole = logging.StreamHandler()
        self.messageConsole.setFormatter(
                                     self.formatterClass(self.messageFormat,
                                                      self.consoleDateFormat))
        self.messageConsole.setLevel(logging.INFO)
        self.messageHandler = None

    def _getTraceback(self):
        return traceback.format_exc()

    def logMessagesToFile(self, logPath):
        if self.messageHandler:
            self.messageLogger.removeHandler(self.messageHandler)
        util.mkdirChain(os.path.dirname(logPath))
        fileHandler = handlers.WatchedFileHandler(logPath)
        fileHandler.setFormatter(self.formatterClass(self.messageFormat,
                                                     self.dateFormat))
        self.messageHandler = fileHandler
        self.messageLogger.addHandler(self.messageHandler)
        self.messageLogger.setLevel(logging.INFO)

    def enableMessageConsole(self):
        self.messageLogger.setLevel(logging.INFO)
        self.messageLogger.addHandler(self.messageConsole)

    def disableMessageConsole(self):
        if not self.messageHandler:
            self.messageLogger.setLevel(logging.WARNING)
        self.messageLogger.removeHandler(self.messageConsole)

    def connectionFailed(self, caddr):
        self.error("Connection failed from address %s:%s - %s" % 
                   (caddr[0], caddr[1], self._getTraceback()))

    def readFailed(self, session):
        self.error("Reading from sessionId %s failed: %s" %
                   (session.sessionId, self._getTraceback()))

    def writeFailed(self, session):
        self.error("Writing to sessionId %s failed: %s" %
                   (session.sessionId, self._getTraceback()))

    def logMessage(self, m, fromSession=None):
        if fromSession:
            m.headers.sessionId = fromSession.sessionId
        payload = m.getPayloadStream().read().decode('utf-8', 'replace')
        txt = _indent(str(m)) + _indent(redactSecrets(payload))
        txt = 'Received Message:\n' + txt
        self.messageLogger.info(txt)
