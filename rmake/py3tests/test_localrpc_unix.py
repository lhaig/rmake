"""XML-RPC over an AF_UNIX socket: no TCP_NODELAY (EOPNOTSUPP on Python 3)."""
import threading

from rmake.lib import localrpc


def test_unix_handlers_do_not_set_nodelay():
    assert localrpc.UnixDomainHTTPRequestHandler.disable_nagle_algorithm is False
    assert localrpc.UnixDomainXMLRPCRequestHandler.disable_nagle_algorithm is False


def test_round_trip_over_a_unix_socket(tmp_path):
    path = str(tmp_path / 'sock')
    server = localrpc.UnixDomainXMLRPCServer(path, logRequests=0)
    server.register_function(lambda: 'pong', 'ping')
    thread = threading.Thread(target=server.handle_request)
    thread.start()
    try:
        proxy = localrpc.ServerProxy('unix://' + path)
        assert proxy.ping() == 'pong'
    finally:
        thread.join(10)
        server.server_close()
