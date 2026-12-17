"""ChrootClient.checkSubscription: the chroot server closes the socket when
the build is done; recv() then returns b'' on Python 3."""
import socket

from rmake.worker.chroot import rootserver


def _client():
    return rootserver.ChrootClient.__new__(rootserver.ChrootClient)


def test_pending_then_done():
    client = _client()
    mine, theirs = socket.socketpair()
    client.resultsReadySocket = mine
    assert client.checkSubscription(timeout=0.01) is False
    theirs.close()
    assert client.checkSubscription(timeout=1) is True
    # the subscription is gone, a later check does not trip over it
    assert client.resultsReadySocket is None
    assert client.checkSubscription() is True


def test_no_subscription():
    client = _client()
    client.resultsReadySocket = None
    assert client.checkSubscription() is True
