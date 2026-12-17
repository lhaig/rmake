"""XML-invalid characters must never break XML-RPC, messages or failures."""
import io
import xmlrpc.client

import pytest

from conary import versions
from conary.deps import deps

from rmake import failure
from rmake.lib import apiutils
from rmake.lib import xmlrpc_null
from rmake.messagebus import messageprocessor
from rmake.messagebus import messages

NASTY = 'boom\x00 ansi \x1b[31mred\x1b[0m \x01\x02 end'


def _wire(value):
    body = xmlrpc_null.dumps((value,), methodresponse=1)
    return xmlrpc_null.loads(body)[0][0]


def _failures():
    dep = ((('foo:runtime', versions.VersionFromString(
            '/localhost@rpl:1/1.0-1-1'), deps.parseFlavor('is: x86')),
            deps.parseFlavor('use: ssl')),)
    return [
        failure.BuildFailed('boom', 'Traceback\n  line'),
        failure.BuildFailed(NASTY, NASTY),
        failure.CommandFailed('cmd1', NASTY, NASTY),
        failure.ChrootFailed(NASTY, 'tb'),
        failure.LoadFailed(NASTY, 'tb'),
        failure.InternalError(NASTY, 'tb'),
        failure.Stopped(NASTY),
        failure.MissingBuildreqs([('foo:runtime', None, None),
                                  ('bar:runtime', '1.0', 'is: x86')]),
        failure.MissingDependencies(dep),
    ]


@pytest.mark.parametrize('reason', _failures(),
        ids=lambda r: type(r).__name__)
def test_frozen_failure_survives_xmlrpc(reason):
    frz = apiutils.freeze('FailureReason', reason)
    got = apiutils.thaw('FailureReason', _wire(list(frz)))
    assert type(got) is type(reason)
    assert str(got) == str(reason)
    assert got.getReason() == reason.getReason()
    assert apiutils.freeze('FailureReason', got) == frz


def test_failure_freeze_is_xml_safe():
    frz = failure.freezeFailureMethod(failure.BuildFailed(NASTY, NASTY))
    assert xmlrpc_null.sanitize(frz[1]) == frz[1]


def test_failure_through_messagebus_message():
    reason = failure.BuildFailed(NASTY, NASTY)
    m = messages.MethodCall('target', 'x',
            [list(apiutils.freeze('FailureReason', reason))])
    m.stamp('<id>', 'sess', 1.0)
    proc = messageprocessor.MessageProcessor()
    proc.sendMessage(m)
    sink = io.BytesIO()
    sock = type('S', (), {'send': lambda self, d: sink.write(d)})()
    while proc.hasData():
        proc.sendData(sock)
    reader = io.BytesIO(sink.getvalue())
    got = None
    proc2 = messageprocessor.MessageProcessor()
    while got is None:
        got = proc2.processData(reader.read, 16384)
    frz = got.getParams()[0]
    assert apiutils.thaw('FailureReason', frz) == reason


@pytest.mark.parametrize('text', [NASTY, '\x00', '\x1b[1m', 'ok ￾'])
def test_fault_with_invalid_characters_roundtrips(text):
    body = xmlrpc_null.dumps(xmlrpc.client.Fault(1, text))
    with pytest.raises(xmlrpc.client.Fault) as exc:
        xmlrpc.client.loads(body)
    assert exc.value.faultCode == 1
    assert '\x00' not in exc.value.faultString
    assert '\x1b' not in exc.value.faultString


def test_plain_strings_and_dict_keys_are_sanitized():
    assert _wire({'k\x00': 'a\x1bb'}) == {'k�': 'a�b'}


def test_valid_text_is_untouched():
    text = 'tab\t nl\n cr\r café \U0001f600'
    assert _wire(text) == text


@pytest.mark.parametrize('first', ['xmlrpc_null', 'apiutils'])
def test_protected_string_marshals_in_any_import_order(first):
    import subprocess
    import sys
    imports = ['from rmake.lib import xmlrpc_null', 'from rmake.lib import apiutils']
    if first == 'apiutils':
        imports.reverse()
    code = '\n'.join(imports + [
        'from conary.lib import util',
        'v = util.ProtectedString("s3cret")',
        'got = xmlrpc_null.loads(xmlrpc_null.dumps((v,), methodresponse=1))[0][0]',
        'assert got == "s3cret" and type(got) is str',
    ])
    r = subprocess.run([sys.executable, '-c', code], capture_output=True,
            text=True, env=dict(__import__('os').environ,
                PYTHONPATH=__import__('os').pathsep.join(
                    x for x in sys.path if x)))
    assert r.returncode == 0, r.stderr.replace('s3cret', '***')


def test_sanitize_logs_without_the_value(caplog):
    caplog.set_level('DEBUG', logger='rmake.lib.xmlrpc_null')
    xmlrpc_null.sanitize('hunter2\x00')
    assert caplog.records
    assert 'hunter2' not in caplog.text


class _Plain(object):
    def __init__(self):
        self.name = 'n'
        self.count = 2


def test_plain_instance_marshals_as_struct():
    from rmake.lib import xmlrpc_null
    params, _ = xmlrpc_null.loads(xmlrpc_null.dumps((_Plain(),)))
    assert params[0] == {'name': 'n', 'count': 2}
