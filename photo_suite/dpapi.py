"""Cifratura legata all'utente Windows (DPAPI): il valore si legge solo da questo account."""
import base64
import ctypes
import sys
from ctypes import wintypes

AVAILABLE = sys.platform == "win32"
NO_UI = 0x1  # CRYPTPROTECT_UI_FORBIDDEN


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def _call(function_name, data):
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    function = getattr(crypt32, function_name)
    function.argtypes = [ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                         ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
    function.restype = wintypes.BOOL
    source = ctypes.create_string_buffer(data, len(data))
    blob_in, blob_out = _Blob(len(data), ctypes.addressof(source)), _Blob()
    if not function(ctypes.byref(blob_in), None, None, None, None, NO_UI, ctypes.byref(blob_out)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(blob_out.data, blob_out.size)
    finally:
        kernel32.LocalFree(blob_out.data)


def protect(text):
    return base64.b64encode(_call("CryptProtectData", text.encode("utf-8"))).decode("ascii")


def unprotect(token):
    return _call("CryptUnprotectData", base64.b64decode(token, validate=True)).decode("utf-8")
