#!/usr/bin/env python3
"""Message bus tap for the end-to-end test (driver.sh, hosted mode).

    bustap.py HOST PORT OUTFILE READYFILE

Connects to the rMake message bus as an ordinary session and subscribes to
the command channel, which carries every build command the dispatcher hands
to a node.  The bus does not authenticate sessions, so any local process can
do this (the security finding of task 6.7).  Each message is written to
OUTFILE as its headers and its raw payload, exactly as it crossed the wire,
so the driver can scan it for the repository password.  OUTFILE is created
0600.  READYFILE is created once the subscription has been sent.
"""
import os
import sys
import time

from rmake.messagebus import busclient


def main(host, port, outPath, readyPath):
    out = os.fdopen(os.open(outPath, os.O_WRONLY | os.O_CREAT | os.O_APPEND,
                            0o600), 'ab')
    bus = busclient.MessageBusClient(host, int(port), None,
            sessionClass='TAP', subscriptions=['/command'],
            connectionTimeout=60, name='bustap')
    bus.connect()
    ready = False
    while True:
        bus.poll(timeout=0.2, maxIterations=1)
        if not ready and bus.getSessionId():
            # the subscription went out with the connection request
            time.sleep(0.5)
            open(readyPath, 'w').close()
            ready = True
        for m in bus.popMessages():
            headers, stream, size = m.freeze()
            stream.seek(0)
            out.write(repr(headers).encode() + b'\n' + stream.read(size) + b'\n')
            out.flush()


if __name__ == '__main__':
    main(*sys.argv[1:5])
