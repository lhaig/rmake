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
Thin ctypes wrapper for the parts of libcap that rMake uses.

This replaces the former pycap C extension. libcap is loaded lazily so that
importing this module works on hosts without it; errors are raised as OSError
with errno set.
"""
import ctypes
import ctypes.util
import os

PR_SET_KEEPCAPS = 8

_libc = None
_libcap = None


def _get_libc():
    global _libc
    if _libc is None:
        _libc = ctypes.CDLL(None, use_errno=True)
        _libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                ctypes.c_ulong, ctypes.c_ulong]
        _libc.prctl.restype = ctypes.c_int
    return _libc


def _get_libcap():
    global _libcap
    if _libcap is None:
        name = ctypes.util.find_library('cap') or 'libcap.so.2'
        lib = ctypes.CDLL(name, use_errno=True)
        lib.cap_from_text.argtypes = [ctypes.c_char_p]
        lib.cap_from_text.restype = ctypes.c_void_p
        lib.cap_set_proc.argtypes = [ctypes.c_void_p]
        lib.cap_set_proc.restype = ctypes.c_int
        lib.cap_get_proc.argtypes = []
        lib.cap_get_proc.restype = ctypes.c_void_p
        lib.cap_to_text.argtypes = [ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_ssize_t)]
        lib.cap_to_text.restype = ctypes.c_void_p
        lib.cap_free.argtypes = [ctypes.c_void_p]
        lib.cap_free.restype = ctypes.c_int
        _libcap = lib
    return _libcap


def _raise():
    err = ctypes.get_errno()
    raise OSError(err, os.strerror(err))


def set_keepcaps(keep_caps):
    """Set the "keep capabilities" flag on the current process."""
    keep_caps = 1 if keep_caps else 0
    if _get_libc().prctl(PR_SET_KEEPCAPS, keep_caps, 0, 0, 0):
        _raise()


def cap_set_proc(cap_str):
    """Set the capability flags for the current process from text form."""
    lib = _get_libcap()
    if isinstance(cap_str, str):
        cap_str = cap_str.encode('utf-8')
    cap = lib.cap_from_text(cap_str)
    if not cap:
        _raise()
    try:
        if lib.cap_set_proc(cap):
            _raise()
    finally:
        lib.cap_free(cap)


def cap_get_proc():
    """Get the capability flags for the current process, in text form."""
    lib = _get_libcap()
    cap = lib.cap_get_proc()
    if not cap:
        _raise()
    try:
        length = ctypes.c_ssize_t()
        text = lib.cap_to_text(cap, ctypes.byref(length))
        if not text:
            _raise()
        try:
            return ctypes.string_at(text, length.value).decode('utf-8')
        finally:
            lib.cap_free(text)
    finally:
        lib.cap_free(cap)
