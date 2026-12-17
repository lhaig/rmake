"""A refused bus connection raises the socket error, not RuntimeError."""
import errno
import socket

import pytest

from rmake.messagebus import busclient


def _closed_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_connect_refused_raises_socket_error():
    client = busclient.MessageBusClient('127.0.0.1', _closed_port(), None,
                                        connectionTimeout=0)
    with pytest.raises(socket.error) as exc:
        client.connect()
    assert exc.value.errno == errno.ECONNREFUSED
