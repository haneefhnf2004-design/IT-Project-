"""Minimal Windows Credential Manager adapter.

This module intentionally has no migration or fallback-to-plaintext behavior.
Callers must explicitly choose when to write, read, or delete a credential.
Tests should use synthetic disposable values only.
"""
from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes


class SecretStoreError(RuntimeError):
    pass


if sys.platform == "win32":
    CRED_TYPE_GENERIC = 1
    CRED_PERSIST_LOCAL_MACHINE = 2
    ERROR_NOT_FOUND = 1168

    class CREDENTIAL(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
            ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p), ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]


class WindowsCredentialStore:
    def __init__(self, namespace: str = "Nexora"):
        if sys.platform != "win32":
            raise SecretStoreError("Windows Credential Manager is available only on Windows")
        self.namespace = namespace
        self._api = ctypes.windll.advapi32
        self._kernel = ctypes.windll.kernel32

    def _target(self, name: str) -> str:
        if not isinstance(name, str) or not name or len(name) > 128 or any(c in name for c in "\\\x00"):
            raise ValueError("invalid credential name")
        return f"{self.namespace}/{name}"

    def write(self, name: str, value: str) -> None:
        if not isinstance(value, str) or not value:
            raise ValueError("credential value must be a non-empty string")
        target = self._target(name)
        blob = value.encode("utf-16-le")
        blob_buf = (ctypes.c_byte * len(blob)).from_buffer_copy(blob)
        cred = CREDENTIAL()
        cred.Type = CRED_TYPE_GENERIC
        cred.TargetName = target
        cred.CredentialBlobSize = len(blob)
        cred.CredentialBlob = ctypes.cast(blob_buf, ctypes.POINTER(ctypes.c_byte))
        cred.Persist = CRED_PERSIST_LOCAL_MACHINE
        if not self._api.CredWriteW(ctypes.byref(cred), 0):
            raise ctypes.WinError()

    def read(self, name: str) -> str | None:
        target = self._target(name)
        ptr = ctypes.POINTER(CREDENTIAL)()
        if not self._api.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(ptr)):
            err = ctypes.GetLastError()
            if err == ERROR_NOT_FOUND:
                return None
            raise ctypes.WinError(err)
        try:
            cred = ptr.contents
            raw = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
            return raw.decode("utf-16-le")
        finally:
            self._api.CredFree(ptr)

    def delete(self, name: str) -> bool:
        target = self._target(name)
        if self._api.CredDeleteW(target, CRED_TYPE_GENERIC, 0):
            return True
        err = ctypes.GetLastError()
        if err == ERROR_NOT_FOUND:
            return False
        raise ctypes.WinError(err)
