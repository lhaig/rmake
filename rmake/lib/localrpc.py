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


# XML-RPC transport over unix domain sockets

import os
import http.client
import xmlrpc.client
import socket
import http.server
import socketserver
import xmlrpc.server
import urllib.request, urllib.parse, urllib.error
import sys
from rmake.lib import xmlrpc_null


BUFSIZE = 1024 * 2

# client implementation
class UnixDomainHTTPConnection(http.client.HTTPConnection):
    def _get_hostport(self, path, port):
        # the "host" is a path to the unix domain socket
        self.path = path

        # Dummies for http code (used in request headers)
        return 'localhost.localdomain', 80

    def connect(self):
        try:
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            if self.debuglevel > 0:
                print("connect: %s" % self.path)
            self.sock.connect(self.path)
        except socket.error as msg:
            if self.debuglevel > 0:
                print('connect fail:', self.path)
            if self.sock:
                self.sock.close()
            raise

class UnixDomainTransport(xmlrpc.client.Transport):
    def make_connection(self, path):
        return UnixDomainHTTPConnection(path)

class ShimTransport(xmlrpc.client.Transport):
    """
    Transport that simply unfreezes the data and passes it to the
    shimmed object.
    """
    def request(self, host, handler, request_body, verbose=0):
        params, method = xmlrpc_null.loads(request_body)
        host._dispatch(method, (None, self, params))
        return (self._response,)

    def forkResponseFn(self, _forkFn, fn, *args, **kw):
        self._response = fn(*args, **kw)

    def callResponseFn(self, fn, *args, **kw):
        self._response = fn(*args, **kw)

    def sendResponse(self, response):
        self._response = response


class ServerProxy(xmlrpc.client.ServerProxy):
    def __init__(self, uri, transport=None, encoding=None, verbose=0,
                 allow_none=0):
        if isinstance(uri, str):
            type, url = urllib.parse.splittype(uri)
            # if we're using a protocol that xmlrpclib.ServerProxy supports,
            # simply fall back to it.
            if type in ('http', 'https'):
                xmlrpc.client.ServerProxy.__init__(self, uri, transport, encoding,
                                               verbose, allow_none)
                return
            if type != 'unix':
                raise IOError('unsupported XML-RPC protocol')

            if transport is None:
                transport = UnixDomainTransport()
            # __host is the path to the unix domain socket
            # we were passed in unix:///var/lib/rmake/socket,
            # switch to /var/lib/rmake/socket.  This will make
            # the parts foo:bar@/var/lib/rmake
            self.__host = url[2:]
        elif isinstance(uri, tuple):
            self.__host, transport = uri
        elif transport is None:
            transport = ShimTransport()
            # __host is the server object
            self.__host = uri

        self.__handler = ''
        self.__transport = transport
        self.__encoding = encoding or "utf-8"
        self.__verbose = verbose
        self.__allow_none = allow_none

# server implementation

class UnixDomainHTTPRequestHandler(http.server.BaseHTTPRequestHandler):
    # SimpleXMLRPCRequestHandler turns TCP_NODELAY on for every connection;
    # an AF_UNIX socket refuses it with EOPNOTSUPP.
    disable_nagle_algorithm = False

    def address_string(self):
        return self.client_address

    def log_request(self, *args, **kw):
        if self.server.logRequests:
            http.server.BaseHTTPRequestHandler.log_request(self, *args, **kw)

class UnixDomainXMLRPCRequestHandler(UnixDomainHTTPRequestHandler,
                                 xmlrpc.server.SimpleXMLRPCRequestHandler):
    pass

class UnixDomainXMLRPCServer(xmlrpc.server.SimpleXMLRPCDispatcher,
                             socketserver.UnixStreamServer):
    def __init__(self, path,
                 requestHandler=UnixDomainXMLRPCRequestHandler,
                 logRequests=1):
        self.logRequests = logRequests
        if sys.version[0:3] == '2.4':
            xmlrpc.server.SimpleXMLRPCDispatcher.__init__(self)
        else:
            xmlrpc.server.SimpleXMLRPCDispatcher.__init__(self, False,
                                                               None)
        umask = os.umask(0)
        socketserver.UnixStreamServer.__init__(self, path, requestHandler)
        os.umask(umask)

    #def server_bind(self):
    #    SocketServer.UnixStreamServer.server_bind(self)
    #    os.chmod(self.server_address, 0777)
