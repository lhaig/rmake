"""Bytes/str boundary tests for the wire formats rMake uses."""
import io
import os
import xmlrpc.client

import pytest

from rmake.lib import pipereader
from rmake.lib import rpcproxy
from rmake.lib import xmlrpc_null
from rmake.messagebus import envelope
from rmake.messagebus import messageprocessor
from rmake.messagebus import messages


def test_xmlrpc_null_roundtrip_is_bytes():
    body = xmlrpc_null.dumps(({'a': 'b', 'n': 3, 'raw': xmlrpc.client.Binary(
        b'\x00\xff')},), 'method')
    assert isinstance(body, bytes)
    params, method = xmlrpc_null.loads(body)
    assert method == 'method'
    assert params[0]['a'] == 'b'
    assert params[0]['raw'].data == b'\x00\xff'


def test_xmlrpc_null_non_ascii_text():
    body = xmlrpc_null.dumps((u'café',), methodresponse=1)
    assert xmlrpc_null.loads(body)[0][0] == u'café'


def test_message_roundtrip_through_envelope():
    m = messages.MethodCall('target', 'doIt', ['a', 1, {'k': 'v'}])
    m.stamp('<id>', 'sess', 12.5)
    proc = messageprocessor.MessageProcessor()
    proc.sendMessage(m)
    sink = io.BytesIO()
    while proc.hasData():
        proc.sendData(type('S', (), {'send': lambda self, d: sink.write(d)})())
    wire = sink.getvalue()
    assert isinstance(wire, bytes)
    assert wire.startswith(envelope.PLead.magic)

    reader = io.BytesIO(wire)
    proc2 = messageprocessor.MessageProcessor()
    got = None
    while got is None:
        got = proc2.processData(reader.read, 16384)
    assert got.getMethodName() == 'doIt'
    assert got.getParams() == ['a', 1, {'k': 'v'}]
    assert got.getMessageId() == '<id>'


def test_pipe_roundtrip():
    r, w = os.pipe()
    reader = pipereader.MarshalPipeReader(r)
    writer = pipereader.MarshalPipeWriter(w)
    writer.send(('job', 12, b'raw'))
    writer.flush()
    got = None
    while got is None:
        got = reader.handleReadIfReady()
    assert got == ('job', 12, b'raw')
    writer.close()
    reader.close()


def test_http_basic_authorization_header():
    addr = rpcproxy.parseAddress('http://user:pass@localhost:1234/')
    assert addr.getHTTPAuthorization() == 'Basic dXNlcjpwYXNz'


def test_address_equality_and_hash():
    a = rpcproxy.parseAddress('http://user:pass@localhost:1234/')
    b = rpcproxy.parseAddress('http://user:pass@localhost:1234/')
    assert a == b
    assert hash(a) == hash(b)


def test_log_store_roundtrip(tmp_path):
    from rmake.db import logstore
    store = logstore.LogStore(str(tmp_path))
    logHash = 'ab' * 20
    w = store.openForWriting(logHash)
    w.write(b'line one \xff\n')
    w.close()
    assert store.hasTroveLog(logHash)
    assert store.openTroveLog(logHash).read() == b'line one \xff\n'
    assert len(store.getLogAuth(logHash)) == 40


def test_chroot_manifest_fingerprint(tmp_path):
    from rmake.worker.chroot import rootmanifest
    m = rootmanifest.ChrootManifest(['aa', 'bb'], [], [], [])
    fp = m.getFingerprint()
    assert isinstance(fp, bytes) and len(fp) == 20
    m.write(str(tmp_path))
    again = rootmanifest.ChrootManifest.read(str(tmp_path))
    assert again.getFingerprint() == fp


def test_plugin_import_hook(tmp_path):
    from rmake.lib import pluginlib
    import sys
    (tmp_path / 'hello.py').write_text('VALUE = 42\n')
    mgr = pluginlib.PluginImporter([str(tmp_path)], 'rmake_testplugins')
    mgr.install()
    try:
        import importlib
        mod = importlib.import_module('rmake_testplugins.hello')
        assert mod.VALUE == 42
        assert mod.pluginMgr is mgr
    finally:
        mgr.uninstall()
        for name in [n for n in sys.modules if n.startswith('rmake_testplugins')]:
            del sys.modules[name]


def test_http_xmlrpc_roundtrip():
    """A real HTTP request through the authenticated server and the proxy."""
    import threading
    from rmake.lib import rpclib

    class Handler(rpclib.AuthenticatedXMLRPCRequestHandler):
        pass

    server = rpclib.AuthenticatedXMLRPCServer(('127.0.0.1', 0), Handler,
            logRequests=0)
    server.setAuthMethod(rpclib.HttpAuth)

    def echo(auth, responseHandler, params):
        responseHandler.sendResponse((True, [auth.getUser(), params[0]]))
    server.register_function(echo, 'echo')

    t = threading.Thread(target=server.handle_request)
    t.start()
    try:
        proxy = rpcproxy.GenericServerProxy('http://user:pass@127.0.0.1:%d/'
                % server.getPort())
        result = proxy.echo('hello')
    finally:
        t.join(5)
        server.server_close()
    assert list(result) == [True, ['user', 'hello']]


def test_http_xmlrpc_bytes_and_str_fields_unchanged():
    """A bytes field and a str field cross a real HTTP XML-RPC call intact.

    rMake's wire convention: bytes travel as XML-RPC base64 and the parsers
    run with use_builtin_types=False, so they arrive as xmlrpc.client.Binary
    (callers read .data); str travels as text and arrives as str.
    """
    import threading
    from rmake.lib import rpclib

    class Handler(rpclib.AuthenticatedXMLRPCRequestHandler):
        pass

    server = rpclib.AuthenticatedXMLRPCServer(('127.0.0.1', 0), Handler,
            logRequests=0)
    server.setAuthMethod(rpclib.HttpAuth)
    seen = []

    def echo(auth, responseHandler, params):
        seen.append(params)
        responseHandler.sendResponse((True, [params[0], params[1]]))
    server.register_function(echo, 'echo')

    t = threading.Thread(target=server.handle_request)
    t.start()
    try:
        proxy = rpcproxy.GenericServerProxy('http://user:pass@127.0.0.1:%d/'
                % server.getPort())
        result = proxy.echo(b'\x00\xff', 'Zo\xeb')
    finally:
        t.join(5)
        server.server_close()

    sentBytes, sentStr = seen[0][0], seen[0][1]
    assert isinstance(sentBytes, xmlrpc.client.Binary)
    assert sentBytes.data == b'\x00\xff'
    assert type(sentStr) is str and sentStr == 'Zo\xeb'

    ok, (gotBytes, gotStr) = result
    assert ok is True
    assert isinstance(gotBytes, xmlrpc.client.Binary)
    assert gotBytes.data == b'\x00\xff'
    assert type(gotStr) is str and gotStr == 'Zo\xeb'
