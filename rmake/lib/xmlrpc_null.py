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


"""
XML-RPC helpers shared by the rMake transports.

Requests and responses are bytes on the wire: dumps() returns bytes and the
parsers accept bytes. XML 1.0 cannot carry NUL or most other control
characters, and the stock parser (expat) rejects them. Python 2 rMake patched
the parser to tolerate them; here dumps() instead replaces them in every
string with U+FFFD, so what it emits always parses. Data that must survive
unchanged (frozen failures, for example) has to be encoded by its owner into
printable text first, or sent as xmlrpc.client.Binary.
"""

import logging
import re
import xmlrpc.client

log = logging.getLogger(__name__)

_INVALID_XML = re.compile(
        '[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


def sanitize(text):
    """Replace characters XML 1.0 cannot represent with U+FFFD."""
    clean = _INVALID_XML.sub('\ufffd', text)
    if clean != text:
        # never log the value itself: it may be a credential
        log.debug('XML-RPC string contained XML-invalid characters; '
                  'replaced with U+FFFD (length %d)', len(text))
    return clean


def _escape(text):
    # XML parsers normalise a literal CR to LF; keep it as a reference
    return xmlrpc.client.escape(text).replace('\r', '&#13;')


class _Dispatch(dict):
    """Type table that follows the base Marshaller's at call time.

    Other modules register types on xmlrpc.client.Marshaller.dispatch (for
    example conary's ProtectedString), possibly after this module is
    imported, so a copy taken at import time would miss them. str subclasses
    are always marshalled as strings, and so are sanitized.
    """

    def __missing__(self, key):
        # Marshaller also looks up the string key '_arbitrary_instance'.
        if isinstance(key, type) and issubclass(key, str):
            return _Marshaller.dump_unicode
        return xmlrpc.client.Marshaller.dispatch[key]


class _Marshaller(xmlrpc.client.Marshaller):
    dispatch = _Dispatch()

    def dump_unicode(self, value, write, escape=_escape):
        xmlrpc.client.Marshaller.dump_unicode(
                self, sanitize(str(value)), write, escape)
    dispatch[str] = dump_unicode

    def dump_struct(self, value, write, escape=_escape):
        xmlrpc.client.Marshaller.dump_struct(
                self, {(sanitize(k) if isinstance(k, str) else k): v
                       for k, v in value.items()}, write, escape)
    dispatch[dict] = dump_struct


def dumps(params, methodname=None, methodresponse=None, encoding=None,
        allow_none=False):
    """Marshal params to XML-RPC and return it as bytes."""
    assert isinstance(params, (tuple, xmlrpc.client.Fault))
    if isinstance(params, xmlrpc.client.Fault):
        methodresponse = 1
    encoding = encoding or 'utf-8'
    data = _Marshaller(encoding, allow_none).dumps(params)
    if encoding != 'utf-8':
        xmlheader = "<?xml version='1.0' encoding='%s'?>\n" % (encoding,)
    else:
        xmlheader = "<?xml version='1.0'?>\n"
    if methodname:
        data = (xmlheader + "<methodCall>\n<methodName>"
                + xmlrpc.client.escape(methodname) + "</methodName>\n"
                + data + "</methodCall>\n")
    elif methodresponse:
        data = (xmlheader + "<methodResponse>\n" + data
                + "</methodResponse>\n")
    return data.encode(encoding)


def getparser():
    return xmlrpc.client.getparser()


def loads(data):
    p, u = getparser()
    p.feed(data)
    p.close()
    return u.close(), u.getmethodname()
