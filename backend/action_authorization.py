"""Central action-level authorization for authenticated local sessions.

The gate deliberately keeps the exact action arguments server-side.  The
renderer receives only a safe preview and an opaque, single-use ticket.
"""
from __future__ import annotations

import hashlib
import threading
import uuid
from typing import Any, Callable

try:
    from .approval_tickets import ApprovalTicketManager
except ImportError:  # server.py is also launched directly from backend/
    from approval_tickets import ApprovalTicketManager


AUTHENTICATED_READ = "AUTHENTICATED_READ"
AUTHENTICATED_OPERATION = "AUTHENTICATED_OPERATION"
OWNER_ONLY = "OWNER_ONLY"
CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"


# Mutating or potentially consequential operations fail closed until the
# authenticated local owner confirms them in the existing confirmation UI.
ACTION_POLICIES = {
    "new_email": CONFIRMATION_REQUIRED,
    "update_settings": CONFIRMATION_REQUIRED,
    "delete_memory": CONFIRMATION_REQUIRED,
    "delete_document": CONFIRMATION_REQUIRED,
    "add_kg_entity": CONFIRMATION_REQUIRED,
    "delete_kg_entity": CONFIRMATION_REQUIRED,
    "computer_resume": CONFIRMATION_REQUIRED,
    "create_mission": CONFIRMATION_REQUIRED,
    "execute_mission": CONFIRMATION_REQUIRED,
    "cancel_mission": CONFIRMATION_REQUIRED,
    "pause_mission": CONFIRMATION_REQUIRED,
    "resume_mission": CONFIRMATION_REQUIRED,
    "add_event_rule": CONFIRMATION_REQUIRED,
    "approve_event_rule": CONFIRMATION_REQUIRED,
    "revoke_event_rule": CONFIRMATION_REQUIRED,
    "remove_event_rule": CONFIRMATION_REQUIRED,
    "toggle_event_rule": CONFIRMATION_REQUIRED,
    "fire_event_rule": CONFIRMATION_REQUIRED,
    "run_evaluation": CONFIRMATION_REQUIRED,
    "run_diagnostics": CONFIRMATION_REQUIRED,
    "emergency_stop": AUTHENTICATED_OPERATION,
}


def _safe_preview(value: Any, depth: int = 0) -> Any:
    """Return bounded, non-secret preview data for the confirmation card."""
    if depth > 2:
        return "[truncated]"
    if isinstance(value, dict):
        result = {}
        for key, item in list(value.items())[:20]:
            key_text = str(key)
            if any(word in key_text.lower() for word in ("password", "token", "secret", "credential", "body", "content")):
                result[key_text] = "[redacted]"
            else:
                result[key_text] = _safe_preview(item, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [_safe_preview(item, depth + 1) for item in list(value)[:20]]
    if isinstance(value, (str, int, float, bool)) or value is None:
        text = value if not isinstance(value, str) else value[:200]
        return text
    return str(value)[:200]


class ActionAuthorizationGate:
    """Issue and consume exact, session-bound action authorization tickets."""

    def __init__(self, tickets: ApprovalTicketManager | None = None):
        self.tickets = tickets or ApprovalTicketManager()
        self._pending: dict[bytes, dict[str, Any]] = {}
        self._dispatchable: set[tuple[str, str, str]] = set()
        self._lock = threading.RLock()

    @staticmethod
    def _key(token: str) -> bytes:
        return hashlib.sha256(token.encode("utf-8")).digest()

    @staticmethod
    def _args_key(arguments: Any) -> str:
        return ApprovalTicketManager._normalize(arguments)

    def policy(self, action: str) -> str:
        return ACTION_POLICIES.get(action, OWNER_ONLY if action else OWNER_ONLY)

    def request(self, session_id: str, action: str, arguments: Any, preview: Any = None) -> dict[str, Any]:
        request_id = uuid.uuid4().hex
        token = self.tickets.issue(session_id, request_id, action, arguments)
        record = {
            "session_id": str(session_id),
            "request_id": request_id,
            "action": action,
            "arguments": arguments,
        }
        with self._lock:
            self._pending[self._key(token)] = record
        return {
            "kind": "action",
            "id": request_id,
            "action": action,
            "tool": action,
            "args": _safe_preview(arguments if preview is None else preview),
            "approval_ticket": token,
        }

    def resolve(self, session_id: str, request_id: str, action: str, token: str, approved: bool) -> dict[str, Any]:
        if not isinstance(token, str):
            return {"status": "rejected", "reason": "invalid_ticket"}
        key = self._key(token)
        with self._lock:
            record = self._pending.get(key)
        if not record:
            return {"status": "rejected", "reason": "unknown_ticket"}
        exact_args = record["arguments"]
        if not self.tickets.consume(token, session_id, request_id, action, exact_args):
            with self._lock:
                self._pending.pop(key, None)
            return {"status": "rejected", "reason": "ticket_binding_failed"}
        with self._lock:
            self._pending.pop(key, None)
        if not approved:
            return {"status": "denied", "action": record["action"], "arguments": exact_args}
        return {"status": "approved", "action": record["action"], "arguments": exact_args,
                "session_id": record["session_id"], "request_id": record["request_id"]}

    def authorize_once(self, session_id: str, action: str, arguments: Any) -> None:
        with self._lock:
            self._dispatchable.add((str(session_id), action, self._args_key(arguments)))

    def consume_authorization(self, session_id: str, action: str, arguments: Any) -> bool:
        key = (str(session_id), action, self._args_key(arguments))
        with self._lock:
            if key not in self._dispatchable:
                return False
            self._dispatchable.remove(key)
            return True

    def invalidate(self) -> None:
        """Invalidate pending authorizations on process/session restart."""
        with self._lock:
            self._pending.clear()
            self._dispatchable.clear()
        self.tickets.purge_expired()

    def invalidate_session(self, session_id: str) -> None:
        """Drop pending/dispatchable authorizations for a disconnected sid."""
        sid = str(session_id)
        with self._lock:
            for key, record in list(self._pending.items()):
                if record["session_id"] == sid:
                    self._pending.pop(key, None)
            self._dispatchable = {item for item in self._dispatchable if item[0] != sid}

    def pending_count(self) -> int:
        with self._lock:
            return len(self._pending)
