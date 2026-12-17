"""The message transcript never holds repository credentials: job
configurations travel over the bus, and the transcript logs payloads."""
import logging

import pytest

from rmake.build import buildcfg
from rmake.lib.apiutils import freeze
from rmake.messagebus import logger as bus_logger
from rmake.messagebus import messages
from rmake.lib import xmlrpc_null

SECRET = 'hunter2-not-a-real-password'


def _payload(**extra):
    cfg = buildcfg.BuildConfiguration(False, ignoreErrors=True)
    cfg.user.addServerGlob('localhost', 'admin', SECRET)
    cfg.entitlement.addEntitlement('localhost', 'ENT-' + SECRET)
    d = freeze('BuildConfiguration', cfg)
    d.update(extra)
    return xmlrpc_null.dumps(({'configs': [('', d)], 'rmakeUser': 'rmake ' + SECRET},),
                             allow_none=True).decode()


def test_secrets_are_redacted():
    text = bus_logger.redactSecrets(_payload())
    assert SECRET not in text
    # the structure around them survives
    assert '<name>user</name>' in text and '<name>configs</name>' in text
    assert '(hidden)' in text


@pytest.mark.parametrize('plain', ['<name>buildLabel</name><string>x@y:z</string>',
                                   'no markup at all'])
def test_other_text_is_untouched(plain):
    assert bus_logger.redactSecrets(plain) == plain


def test_logged_message_has_no_secret(tmp_path):
    log = bus_logger.MessageBusLogger('t') if hasattr(bus_logger, 'MessageBusLogger') else None
    assert log is not None
    path = str(tmp_path / 'm.log')
    log.logMessagesToFile(path)
    m = messages.Message()
    m.payload.configs = [('', {'user': ['localhost admin ' + SECRET]})]
    log.logMessage(m)
    for h in logging.getLogger('t-transcript').handlers:
        h.flush()
    assert SECRET not in open(path).read()
