import hashlib
import sys
import uuid

import pytest

from backend.session_auth import MIN_TOKEN_BYTES, SessionManager, create_session_token
from backend.security import redact
from backend.secret_store import WindowsCredentialStore
from backend.approval_tickets import ApprovalTicketManager
from backend.payload_validation import MAX_EVENT_PAYLOAD_BYTES, valid_event_payload
from backend.safe_logging import exception_summary, user_input_summary


def test_session_token_is_high_entropy_and_session_bound():
    token = create_session_token()
    assert len(token.encode()) >= MIN_TOKEN_BYTES
    manager = SessionManager(ttl_seconds=60, clock=lambda: 100.0)
    assert manager.configure(token, now=100.0)
    assert manager.validate_token(token, now=100.0)
    assert manager.register_socket("sid-a", token, now=100.0)
    assert manager.validate_socket("sid-a", now=100.0)
    assert not manager.validate_socket("sid-b", now=100.0)


def test_session_expiry_and_invalidation_fail_closed():
    token = "x" * MIN_TOKEN_BYTES
    manager = SessionManager(ttl_seconds=60, clock=lambda: 100.0)
    manager.configure(token, now=100.0)
    assert manager.register_socket("sid", token, now=100.0)
    assert not manager.validate_token(token, now=160.0)
    assert not manager.validate_socket("sid", now=160.0)
    manager.configure(token, now=100.0)
    manager.invalidate()
    assert not manager.validate_token(token, now=100.0)


def test_redaction_covers_representative_secret_shapes():
    value = {"password": "synthetic-password", "token": "synthetic-token", "note": "safe"}
    redacted = redact(value)
    assert redacted["password"] == "[REDACTED]"
    assert redacted["token"] == "[REDACTED]"
    assert redacted["note"] == "safe"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows Credential Manager is Windows-only")
def test_windows_credential_manager_synthetic_round_trip():
    store = WindowsCredentialStore(namespace="Nexora-Test")
    name = "disposable-" + uuid.uuid4().hex
    value = "synthetic-only-credential"
    try:
        assert store.delete(name) is False
        store.write(name, value)
        assert store.read(name) == value
    finally:
        assert store.delete(name) is True
        assert store.read(name) is None


def test_approval_ticket_binds_session_action_arguments_and_is_single_use():
    manager = ApprovalTicketManager(ttl_seconds=30, clock=lambda: 100.0)
    token = manager.issue("sid-a", "request-1", "send_email", {"to": "safe@example.test"}, now=100.0)
    assert not manager.consume(token, "sid-b", "request-1", "send_email", {"to": "safe@example.test"}, now=100.0)
    assert not manager.consume(token, "sid-a", "request-1", "send_email", {"to": "other@example.test"}, now=100.0)
    assert manager.consume(token, "sid-a", "request-1", "send_email", {"to": "safe@example.test"}, now=100.0)
    assert not manager.consume(token, "sid-a", "request-1", "send_email", {"to": "safe@example.test"}, now=100.0)


def test_approval_ticket_expiry_fails_closed():
    manager = ApprovalTicketManager(ttl_seconds=10, clock=lambda: 100.0)
    token = manager.issue("sid", "request", "action", {}, now=100.0)
    assert not manager.consume(token, "sid", "request", "action", {}, now=110.0)


def test_approval_ticket_cancellation_consumes_once():
    manager = ApprovalTicketManager(ttl_seconds=30, clock=lambda: 100.0)
    token = manager.issue("sid", "cancel-1", "send_email", {"to": "safe@example.test"}, now=100.0)
    assert manager.cancel(token, "sid", "cancel-1", "send_email", {"to": "safe@example.test"}, now=100.0)
    assert not manager.consume(token, "sid", "cancel-1", "send_email", {"to": "safe@example.test"}, now=100.0)


def test_duplicate_active_approval_request_is_rejected():
    manager = ApprovalTicketManager(ttl_seconds=30, clock=lambda: 100.0)
    manager.issue("sid", "duplicate-1", "send_email", {}, now=100.0)
    with pytest.raises(ValueError):
        manager.issue("sid", "duplicate-1", "send_email", {}, now=100.0)


def test_event_payload_validation_rejects_malformed_and_oversized_data():
    assert valid_event_payload(None)
    assert valid_event_payload({"message": "safe"})
    assert not valid_event_payload(["unexpected", "shape"])
    assert not valid_event_payload({"body": "x" * (MAX_EVENT_PAYLOAD_BYTES + 1)})


def test_safe_logging_never_includes_user_text_or_exception_details():
    text = "synthetic password token and private email body"
    assert text not in user_input_summary("input", text)
    assert exception_summary("provider", RuntimeError(text)) == "provider failed (RuntimeError)"
