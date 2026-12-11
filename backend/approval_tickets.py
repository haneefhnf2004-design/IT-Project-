"""In-memory, single-use approval tickets for one NEXORA process session."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
import time
from typing import Any


class ApprovalTicketManager:
    def __init__(self, ttl_seconds: int = 120, clock=time.time):
        self._ttl = max(1, int(ttl_seconds))
        self._clock = clock
        self._lock = threading.RLock()
        self._tickets: dict[bytes, dict[str, Any]] = {}

    @staticmethod
    def _normalize(value: Any) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)

    @staticmethod
    def _digest(token: str) -> bytes:
        return hashlib.sha256(token.encode("utf-8")).digest()

    def issue(self, session_id: str, request_id: str, action: str, arguments: Any, now=None) -> str:
        if not session_id or not request_id or not action:
            raise ValueError("ticket binding fields are required")
        current = self._clock() if now is None else now
        token = secrets.token_urlsafe(32)
        with self._lock:
            for existing in self._tickets.values():
                if (not existing["used"] and current < existing["expires_at"] and
                        existing["session_id"] == session_id and existing["request_id"] == request_id):
                    raise ValueError("duplicate active approval request")
            self._tickets[self._digest(token)] = {
                "session_id": session_id,
                "request_id": request_id,
                "action": action,
                "arguments": self._normalize(arguments),
                "expires_at": current + self._ttl,
                "used": False,
            }
        return token

    def consume(self, token: str, session_id: str, request_id: str, action: str,
                arguments: Any, now=None) -> bool:
        if not isinstance(token, str):
            return False
        current = self._clock() if now is None else now
        digest = self._digest(token)
        with self._lock:
            record = self._tickets.get(digest)
            if not record or record["used"] or current >= record["expires_at"]:
                return False
            if not hmac.compare_digest(record["session_id"], str(session_id)):
                return False
            if not hmac.compare_digest(record["request_id"], str(request_id)):
                return False
            if not hmac.compare_digest(record["action"], str(action)):
                return False
            if not hmac.compare_digest(record["arguments"], self._normalize(arguments)):
                return False
            record["used"] = True
            return True

    def cancel(self, token: str, session_id: str, request_id: str, action: str,
               arguments: Any, now=None) -> bool:
        """Cancellation consumes the same exact authorization ticket once."""
        return self.consume(token, session_id, request_id, action, arguments, now)

    def purge_expired(self, now=None) -> None:
        current = self._clock() if now is None else now
        with self._lock:
            for token, record in list(self._tickets.items()):
                if record["used"] or current >= record["expires_at"]:
                    self._tickets.pop(token, None)
