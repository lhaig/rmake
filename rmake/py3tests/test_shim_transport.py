"""ShimTransport reports success like the real response handlers do."""
import xmlrpc.client

from rmake.lib import rpcproxy


class _Server(object):
    def __init__(self, response):
        self.response = response

    def _dispatch(self, method, args):
        auth, handler, params = args
        handler.callResponseFn(lambda: self.response)


def _call(response):
    transport = rpcproxy.ShimTransport()
    body = xmlrpc.client.dumps((1,), 'method').encode('utf-8')
    address = rpcproxy.ShimAddress(_Server(response))
    result = transport.request(address, body)
    return transport, result


def test_ok_after_success():
    transport, result = _call((True, 'fine'))
    assert transport.ok is True
    assert result == (True, 'fine')


def test_not_ok_after_error_reply():
    transport, result = _call((False, ('RmakeError', 'bad')))
    assert transport.ok is False


def test_not_ok_after_fault():
    transport, result = _call(xmlrpc.client.Fault(1, 'bad'))
    assert transport.ok is False
