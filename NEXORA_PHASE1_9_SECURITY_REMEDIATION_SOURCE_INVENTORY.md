# NEXORA Phase 1.9 ÔÇö Security Remediation Source Inventory

**Assessment date:** 2026-12-10 (Asia/Colombo)  
**Project:** `C:\Users\Ahamed Haneef\Desktop\IT-Project--main\IT-Project--main`  
**Scope:** Read-only source inspection to prepare the next security implementation slice. No source, database, dependency, credential, or Git state was modified.

## Executive result

**VERIFIED source finding:** NEXORA has one route-specific Bluey token check, but the main FastAPI and Socket.IO surfaces do not show a shared authentication/session gate in the inspected server source.

This is a source finding, not a runtime exploit test. No server was launched and no external request was sent.

## Inspected files

- `backend/server.py`
- `backend/security.py`
- `backend/bluey_buddy.py` (token-related references)
- `backend/mission_control.py`
- `backend/event_engine.py`
- `backend/computer_bridge.py`

## Authentication findings

| Surface | Finding | Status |
|---|---|---|
| `POST /bluey/ask` | Checks `x-bluey-token` against the per-run `APA_BLUEY_TOKEN` environment value before forwarding text. | VERIFIED |
| `GET /status` | Returns service status without a visible authentication dependency. | VERIFIED source evidence; security suitability NOT TESTED |
| `GET /proactive/stats` | Reads and returns proactive evidence data without a visible shared authentication dependency. | VERIFIED source evidence; security suitability NOT TESTED |
| Socket.IO `connect` | Adds any connecting client to `connected_clients`; no visible token/session validation appears in the handler. | VERIFIED source evidence; runtime behavior NOT TESTED |
| Socket.IO event handlers | The inspected handlers receive `sid` and data, but no consistent session/authorization guard is visible at the shared boundary. | VERIFIED source evidence; coverage of every handler NOT TESTED |
| CORS/origin list | Restricts configured origins to localhost Vite and packaged `file://`, but origin restriction is not authentication. | VERIFIED |

## Sensitive event inventory

The following handlers are security-sensitive and require an explicit authenticated session and action authorization in the proposed remediation:

- `start_audio`, `stop_audio`, `set_wake_word`, `toggle_mute`, `pause_audio`, `resume_audio`
- `user_input`, `send_message`, `resolve_confirmation`
- `fetch_today_emails`, `new_email`, `update_settings`, `get_settings`
- `emergency_stop`, `computer_resume`, `bluey`
- `focus_start`, `focus_control`, `focus_dev_mode`, `focus_test_nudge`
- `delete_memory`, `upload_document`, `delete_document`
- `create_mission`, `execute_mission`, `cancel_mission`, `pause_mission`, `resume_mission`
- `add_event_rule`, `approve_event_rule`, `revoke_event_rule`, `remove_event_rule`, `toggle_event_rule`, `fire_event_rule`
- `add_kg_entity`, `delete_kg_entity`, `run_evaluation`, `run_diagnostics`

Read/list operations also need an intentional classification; they should not be assumed public merely because they do not immediately perform an actuator action.

## Existing authorization-related controls

**PARTIALLY VERIFIED ÔÇö tool confirmation.** `backend/security.py` defines sensitive tool categories and `needs_confirmation()`. `server.py` emits confirmation requests and accepts `resolve_confirmation`, but the source inventory does not establish that the caller is bound to the session that received the confirmation or that the exact arguments are bound to a single-use authorization.

**PARTIALLY VERIFIED ÔÇö EventEngine approval.** `event_engine.py` stores an `approved` flag and blocks some action types until approval. The socket handlers expose approve/revoke/fire operations, but source evidence does not establish caller identity, session binding, expiry, replay prevention, or atomic single-use consumption.

**PARTIALLY VERIFIED ÔÇö Mission Control.** Mission execution and pause/resume operations are persisted and exposed through Socket.IO. Caller authorization, restart recovery policy, and approval binding are not established by this inventory.

**VERIFIED ÔÇö audit helper exists.** `backend/security.py` provides redaction patterns and an append-only JSONL audit helper. Redaction completeness, audit access authorization, retention, and all call-site coverage remain NOT TESTED.

## Proposed implementation boundary

**PROPOSED:** introduce a single backend session/authentication layer with:

1. A per-process session secret generated without exposing secret values in logs.
2. Explicit authenticated Socket.IO connection handshake validation.
3. Request/session context derived from the authenticated socket ID rather than client-supplied identity.
4. FastAPI dependency protection for all non-public routes.
5. A central event classification table: public/read-only, authenticated, confirmation-required, and owner-only.
6. Fail-closed behavior for missing/invalid sessions and malformed payloads.
7. A separate approval-ticket service that binds session, action, normalized arguments, expiry, and one-time consumption.

This design must preserve the existing frontend layout and interaction model; only transport/authentication plumbing should change.

## Required tests before acceptance

- Unauthenticated FastAPI request rejection for each protected route.
- Invalid/expired session rejection.
- Socket.IO handshake rejection without a valid session.
- Cross-session event rejection.
- Payload schema and size validation.
- Confirmation ticket expiry, replay, action mismatch, argument mismatch, and session mismatch tests.
- Authorization tests for email send, settings mutation, computer control, mission execution, memory/document deletion, and event-rule approval.
- Regression tests proving current UI actions still work through the authenticated transport.
- Redaction tests proving secrets do not enter logs or responses.

## Current blockers and owner decisions

- **PROPOSED / owner decision required:** choose the local-first session bootstrap mechanism for the Electron renderer and any Bluey integration.
- **PROPOSED / owner decision required:** define whether localhost-only access is sufficient or whether a user login/PIN is required.
- **PROPOSED / owner decision required:** approve the exact list of owner-only actions and confirmation-required actions.
- Database backup/restore remains a separate preservation gate for database-changing work; this source inventory did not touch databases.

## Next safe implementation slice

**PROPOSED:** implement and test the shared authentication primitives and non-destructive route/event guards in an isolated test environment first, then migrate sensitive handlers in small batches. Do not begin credential storage migration, database migration, or external-message behavior in this slice.
