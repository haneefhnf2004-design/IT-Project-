"""Local-first per-launch session authentication for NEXORA.

The Electron main process creates the high-entropy token and passes it to the
backend only through the child-process environment. The backend stores only a
SHA-256 digest, never the bearer token itself. Socket sessions are bound to the
authenticated connection id and expire together with the process session.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import threading
import time
from typing import Optional


DEFAULT_SESSION_TTL_SECONDS = 8 * 60 * 60
MIN_TOKEN_BYTES = 32


class SessionManager:
    def __init__(self, ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS, clock=time.time):
        self._ttl = max(60, int(ttl_seconds))
        self._clock = clock
        self._lock = threading.RLock()
        self._digest: Optional[bytes] = None
        self._expires_at = 0.0
        self._socket_sessions: dict[str, float] = {}

    @staticmethod
    def _digest_token(token: str) -> bytes:
        return hashlib.sha256(token.encode("utf-8")).digest()

    def configure(self, token: Optional[str], now: Optional[float] = None) -> bool:
        if not isinstance(token, str) or len(token.encode("utf-8")) < MIN_TOKEN_BYTES:
            with self._lock:
                self._digest = None
                self._expires_at = 0.0
                self._socket_sessions.clear()
            return False
        with self._lock:
            self._digest = self._digest_token(token)
            self._expires_at = (self._clock() if now is None else now) + self._ttl
            self._socket_sessions.clear()
        return True

    def validate_token(self, token: Optional[str], now: Optional[float] = None) -> bool:
        if not isinstance(token, str):
            return False
        current = self._clock() if now is None else now
        with self._lock:
            if self._digest is None or current >= self._expires_at:
                return False
            return hmac.compare_digest(self._digest, self._digest_token(token))

    def register_socket(self, sid: str, token: Optional[str], now: Optional[float] = None) -> bool:
        current = self._clock() if now is None else now
        if not self.validate_token(token, current):
            return False
        with self._lock:
            self._socket_sessions[sid] = current
        return True

    def validate_socket(self, sid: str, now: Optional[float] = None) -> bool:
        current = self._clock() if now is None else now
        with self._lock:
            if sid not in self._socket_sessions:
                return False
            if self._digest is None or current >= self._expires_at:
                self._socket_sessions.pop(sid, None)
                return False
            return True

    def unregister_socket(self, sid: str) -> None:
        with self._lock:
            self._socket_sessions.pop(sid, None)

    def invalidate(self) -> None:
        with self._lock:
            self._digest = None
            self._expires_at = 0.0
            self._socket_sessions.clear()

    @property
    def expires_at(self) -> float:
        with self._lock:
            return self._expires_at


def create_session_token() -> str:
    """Create a token suitable for a single local app launch."""
    return secrets.token_urlsafe(MIN_TOKEN_BYTES)
