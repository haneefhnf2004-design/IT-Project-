"""Fail-closed validation for inbound local Socket.IO event payloads."""
import json

MAX_EVENT_PAYLOAD_BYTES = 64 * 1024


def valid_event_payload(data) -> bool:
    if data is None:
        return True
    if not isinstance(data, dict):
        return False
    try:
        encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
    except (TypeError, ValueError, UnicodeError):
        return False
    return len(encoded) <= MAX_EVENT_PAYLOAD_BYTES
