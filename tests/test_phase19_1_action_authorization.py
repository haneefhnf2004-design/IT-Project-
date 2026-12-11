import pytest

from backend.action_authorization import (
    ActionAuthorizationGate,
    CONFIRMATION_REQUIRED,
    OWNER_ONLY,
)
from backend.approval_tickets import ApprovalTicketManager


def make_gate(clock):
    return ActionAuthorizationGate(ApprovalTicketManager(ttl_seconds=10, clock=clock))


def test_sensitive_action_requires_ticket_and_exact_approval_once():
    gate = make_gate(lambda: 100.0)
    args = {"to": "safe@example.test", "subject": "Synthetic", "body": "synthetic secret"}
    request = gate.request("sid-a", "new_email", args)
    assert request["kind"] == "action"
    assert request["action"] == "new_email"
    assert request["args"]["body"] == "[redacted]"
    result = gate.resolve("sid-a", request["id"], "new_email", request["approval_ticket"], True)
    assert result["status"] == "approved"
    gate.authorize_once("sid-a", result["action"], result["arguments"])
    assert gate.consume_authorization("sid-a", "new_email", args)
    assert not gate.consume_authorization("sid-a", "new_email", args)


def test_deny_cancel_expiry_replay_cross_session_and_argument_mismatch_fail_closed():
    now = [100.0]
    gate = make_gate(lambda: now[0])
    args = {"id": "synthetic-1"}

    denied = gate.request("sid-a", "delete_memory", args)
    assert gate.resolve("sid-a", denied["id"], "delete_memory", denied["approval_ticket"], False)["status"] == "denied"
    assert gate.resolve("sid-a", denied["id"], "delete_memory", denied["approval_ticket"], True)["status"] == "rejected"

    expired = gate.request("sid-a", "delete_memory", args)
    now[0] = 110.0
    assert gate.resolve("sid-a", expired["id"], "delete_memory", expired["approval_ticket"], True)["status"] == "rejected"

    mismatch = gate.request("sid-a", "delete_memory", args)
    assert gate.resolve("sid-b", mismatch["id"], "delete_memory", mismatch["approval_ticket"], True)["status"] == "rejected"


def test_unknown_actions_fail_closed_and_restart_invalidates_pending_tickets():
    gate = make_gate(lambda: 100.0)
    assert gate.policy("unknown_sensitive_action") == OWNER_ONLY
    pending = gate.request("sid-a", "unknown_sensitive_action", {"x": 1})
    assert gate.pending_count() == 1
    gate.invalidate()
    assert gate.pending_count() == 0
    assert gate.resolve("sid-a", pending["id"], "unknown_sensitive_action", pending["approval_ticket"], True)["status"] == "rejected"


def test_disconnect_invalidates_only_that_session():
    gate = make_gate(lambda: 100.0)
    first = gate.request("sid-a", "delete_document", {"filename": "safe.txt"})
    second = gate.request("sid-b", "delete_document", {"filename": "safe.txt"})
    gate.invalidate_session("sid-a")
    assert gate.resolve("sid-a", first["id"], "delete_document", first["approval_ticket"], True)["status"] == "rejected"
    assert gate.resolve("sid-b", second["id"], "delete_document", second["approval_ticket"], False)["status"] == "denied"


def test_authenticated_operation_policy_does_not_create_confirmation():
    gate = make_gate(lambda: 100.0)
    assert gate.policy("emergency_stop") != CONFIRMATION_REQUIRED
    assert gate.policy("new_email") == CONFIRMATION_REQUIRED
