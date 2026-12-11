# NEXORA Phase 1.9.1 ÔÇö Action Authorization Implementation Plan

**Date:** 2026-12-11 (Asia/Colombo)  
**Status:** PROPOSED implementation plan; production action changes begin only after this plan is recorded.  
**Database boundary:** No production database operation is included or authorized.

## 1. Current baseline

- Transport session authentication is runtime-verified in a disposable Electron/backend copy.
- `ApprovalTicketManager` provides session/request/action/argument binding, expiry, single-use consumption, cancellation semantics, and duplicate-active-request rejection.
- The existing renderer has `ConfirmCard` and an approval queue; its visual design will remain unchanged.
- Current sensitive Socket.IO handlers are mostly only session-gated. A valid session does not yet prove owner intent for email, settings, mission, event, destructive data, diagnostics, evaluation, or computer-control actions.

## 2. Target architecture

### Central action policy

Add one policy module with explicit classes:

- `AUTHENTICATED_READ`
- `AUTHENTICATED_OPERATION`
- `OWNER_ONLY`
- `CONFIRMATION_REQUIRED`

Every sensitive handler must resolve to a known policy entry. Unknown sensitive actions fail closed.

### Central action gate

Add one in-memory `ActionAuthorizationGate` that:

1. Normalizes the exact action arguments.
2. Creates a session/action/argument-bound approval ticket.
3. Emits a safe preview to the existing renderer confirmation queue.
4. Defers all side effects until approval.
5. Consumes approval, denial, cancellation, expiry, and replay exactly once.
6. Dispatches only the stored action and stored arguments after successful validation.
7. Invalidates all pending tickets on backend restart because the gate is process-local.

The renderer will use the existing `ConfirmCard`; only a small event-shape branch is needed to distinguish generic action approvals from ADA tool confirmations.

### Safe previews

Previews will include action names and non-secret metadata only. They will not include passwords, tokens, email bodies, attachments, private file contents, or arbitrary provider responses.

## 3. Action migration order

### Stage 1 ÔÇö low-risk destructive/action gates

- `new_email`
- `update_settings`
- `delete_memory`
- `delete_document`
- `delete_kg_entity`
- `computer_resume`

### Stage 2 ÔÇö Mission Control and Event Engine

- `create_mission`
- `execute_mission`
- `cancel_mission`
- `pause_mission`
- `resume_mission`
- `add_event_rule`
- `approve_event_rule`
- `revoke_event_rule`
- `remove_event_rule`
- `toggle_event_rule`
- `fire_event_rule`

### Stage 3 ÔÇö additional privileged operations

- `add_kg_entity`
- `run_evaluation`
- `run_diagnostics`
- other computer-control operations discovered during migration.

Authenticated reads remain session-gated but are not silently upgraded to public operations.

## 4. Compatibility strategy

- Keep all existing event names and UI layout.
- Keep the existing `ConfirmCard` visual styling and Approve/Deny interaction.
- Do not send real email, perform destructive computer control, or mutate production data in tests.
- Existing ADA confirmation tickets remain supported separately from generic action tickets.
- No database schema or database path changes are required.

## 5. Test plan

For every migrated action, use a synthetic/no-op executor or monkeypatched side effect and assert:

- missing ticket does not execute;
- valid approval executes exactly once;
- denial and cancellation do not execute;
- expiry, replay, action mismatch, argument mismatch, cross-session use, and invalid session do not execute;
- duplicate active requests are rejected or safely coalesced;
- restart invalidates outstanding tickets;
- reconnect requires a fresh session/ticket;
- the preview contains no secret or private content.

Runtime verification will use a disposable Electron profile and isolated backend copy. Production database files and credentials remain excluded.

## 6. Rollback plan

- Revert only the newly added gate/policy modules and the explicitly migrated handlers/UI branches using an approved source snapshot or reverse patch.
- Preserve the current preload/session transport changes.
- Do not restore over databases, settings, or credentials.
- If any migration causes a regression, disable the affected action class in the policy and fail closed while preserving read-only/session functionality.

## 7. Acceptance criteria

Phase 1.9.1 can be recommended only when:

1. Every matrix-listed sensitive action has an explicit policy entry.
2. No sensitive action executes without the required policy/ticket.
3. Actual Electron confirmation UI and backend transport tests pass for approve, deny, cancel, expiry, replay, mismatch, cross-session, restart, and bypass attempts.
4. Synthetic settings tests prove no password enters JSON, logs, HTTP responses, or Socket.IO events.
5. Logging audit findings are resolved or explicitly documented.
6. Production databases and real credentials remain untouched.
