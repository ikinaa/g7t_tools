"""Protection of stored secrets (e.g. database passwords).

On Windows, passwords are encrypted with DPAPI (CryptProtectData), through
ctypes - no extra dependency. Only the same Windows user on the same computer
can decrypt them, so the configuration file is useless if copied elsewhere.

On other platforms DPAPI does not exist; passwords are then stored as plain
text and `is_protection_available()` returns False so the UI can say so.

Stored format (a string in the JSON file):
    "dpapi:<base64>"  encrypted with DPAPI
    "plain:<text>"    not encrypted
    ""                no password
"""

import base64
import sys

DPAPI_PREFIX = "dpapi:"
PLAIN_PREFIX = "plain:"


class SecretError(Exception):
    """Raised when a secret cannot be encrypted or decrypted."""


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _DataBlob(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]

    _crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    _CryptProtectData = _crypt32.CryptProtectData
    _CryptProtectData.argtypes = [
        ctypes.POINTER(_DataBlob),  # pDataIn
        wintypes.LPCWSTR,           # szDataDescr
        ctypes.POINTER(_DataBlob),  # pOptionalEntropy
        ctypes.c_void_p,            # pvReserved
        ctypes.c_void_p,            # pPromptStruct
        wintypes.DWORD,             # dwFlags
        ctypes.POINTER(_DataBlob),  # pDataOut
    ]
    _CryptProtectData.restype = wintypes.BOOL

    _CryptUnprotectData = _crypt32.CryptUnprotectData
    _CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DataBlob),   # pDataIn
        ctypes.c_void_p,             # ppszDataDescr
        ctypes.POINTER(_DataBlob),   # pOptionalEntropy
        ctypes.c_void_p,             # pvReserved
        ctypes.c_void_p,             # pPromptStruct
        wintypes.DWORD,              # dwFlags
        ctypes.POINTER(_DataBlob),   # pDataOut
    ]
    _CryptUnprotectData.restype = wintypes.BOOL

    _LocalFree = _kernel32.LocalFree
    _LocalFree.argtypes = [ctypes.c_void_p]
    _LocalFree.restype = ctypes.c_void_p

    _CRYPTPROTECT_UI_FORBIDDEN = 0x01

    def _to_blob(data):
        buffer = ctypes.create_string_buffer(data, len(data))
        blob = _DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
        return blob, buffer  # keep buffer referenced while blob is in use

    def _from_blob(blob):
        try:
            return ctypes.string_at(blob.pbData, blob.cbData)
        finally:
            _LocalFree(ctypes.cast(blob.pbData, ctypes.c_void_p))

    def _dpapi_encrypt(data):
        blob_in, _buf = _to_blob(data)
        blob_out = _DataBlob()
        ok = _CryptProtectData(
            ctypes.byref(blob_in), "g7t Tools", None, None, None,
            _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(blob_out),
        )
        if not ok:
            raise SecretError(f"CryptProtectData failed (error {ctypes.get_last_error()})")
        return _from_blob(blob_out)

    def _dpapi_decrypt(data):
        blob_in, _buf = _to_blob(data)
        blob_out = _DataBlob()
        ok = _CryptUnprotectData(
            ctypes.byref(blob_in), None, None, None, None,
            _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(blob_out),
        )
        if not ok:
            raise SecretError(
                f"CryptUnprotectData failed (error {ctypes.get_last_error()}). "
                "The password was probably saved by another Windows user or on another computer."
            )
        return _from_blob(blob_out)


def is_protection_available():
    """True if passwords are stored encrypted on this platform."""
    return sys.platform == "win32"


def protect(secret):
    """Turn a plain-text secret into its stored form."""
    if not secret:
        return ""
    if is_protection_available():
        encrypted = _dpapi_encrypt(secret.encode("utf-8"))
        return DPAPI_PREFIX + base64.b64encode(encrypted).decode("ascii")
    return PLAIN_PREFIX + secret


def unprotect(stored):
    """Turn a stored secret back into plain text."""
    if not stored:
        return ""
    if stored.startswith(DPAPI_PREFIX):
        if not is_protection_available():
            raise SecretError("This password was encrypted on Windows and cannot be read here.")
        try:
            encrypted = base64.b64decode(stored[len(DPAPI_PREFIX):])
        except ValueError as exc:
            raise SecretError(f"Stored password is damaged: {exc}") from exc
        return _dpapi_decrypt(encrypted).decode("utf-8")
    if stored.startswith(PLAIN_PREFIX):
        return stored[len(PLAIN_PREFIX):]
    raise SecretError("Stored password has an unknown format.")
