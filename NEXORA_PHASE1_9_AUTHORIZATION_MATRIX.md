# NEXORA Phase 1.9 ÔÇö Authorization Matrix

**Date:** 2026-12-11 (Asia/Colombo)  
**Evidence:** `backend/server.py` source review plus disposable Electron/backend transport probe.  
**Important:** A valid local session is verified at the transport boundary. Action-specific authorization and confirmation coverage are classified separately and were not all exercised at runtime.

## Authorization classes

- **PUBLIC HEALTH:** deliberately unauthenticated readiness/status only.
- **AUTHENTICATED READ:** requires a valid per-launch session; no external side effect intended.
- **AUTHENTICATED OPERATION:** requires a valid session and payload validation; action-specific policy still applies.
- **CONFIRMATION REQUIRED:** requires a valid session plus a bound, expiring, single-use approval ticket.
- **OWNER-ONLY:** authenticated local session plus explicit owner/action policy; current single-user transport does not by itself prove owner intent.

## HTTP routes

| Route | Classification | Current evidence | Status |
|---|---|---|---|
| `GET /status` | PUBLIC HEALTH | Electron health gate uses it; no secret/data response. | VERIFIED runtime |
| `POST /bluey/ask` | AUTHENTICATED OPERATION | Requires per-run `x-bluey-token`; not the general session header. | PARTIALLY VERIFIED |
| `GET /proactive/stats` | AUTHENTICATED READ | Requires `X-Nexora-Session`; disposable probe returned 401 without it and 200 with it. | VERIFIED runtime |

## Socket.IO connection boundary

| Operation | Classification | Current evidence | Status |
|---|---|---|---|
| `connect` | AUTHENTICATED | Handshake token is checked and bound to `sid`; valid renderer accepted and invalid probe rejected. | VERIFIED runtime |
| `disconnect` | SESSION CLEANUP | Removes the `sid` binding. | VERIFIED source; runtime cleanup NOT TESTED |
| Any unclassified event | FAIL CLOSED transport | Central server hook rejects missing/expired/invalid `sid` and malformed/oversized payloads. | VERIFIED primitive/runtime boundary |

## Socket.IO event matrix

| Event(s) | Classification | Current policy / remaining gap |
|---|---|---|
| `start_audio`, `stop_audio`, `set_wake_word`, `toggle_mute`, `pause_audio`, `resume_audio` | AUTHENTICATED OPERATION | Session-gated centrally; device/payload policy needs event-specific tests. |
| `user_input`, `send_message` | AUTHENTICATED OPERATION | Session-gated; user content is summarized in logs. |
| `resolve_confirmation` | CONFIRMATION REQUIRED | Ticket binds `sid`, request ID, action, exact args, expiry and one-time use; actual UI flow NOT TESTED. |
| `fetch_today_emails`, `summon_demo` | AUTHENTICATED READ / OPERATION | Email data access is session-gated; confirmation and data-minimization runtime tests remain. |
| `new_email` | CONFIRMATION REQUIRED / OWNER-ONLY | Sends external email; current handler is session-gated but action-specific ticket enforcement is not proven. Must fail closed until explicit confirmation policy is integrated. |
| `emergency_stop` | OWNER-ONLY SAFETY CONTROL | Session-gated; intended as a kill switch. Runtime actuator test not performed. |
| `computer_resume` | OWNER-ONLY | Session-gated; explicit owner-action policy remains to be tested. |
| `bluey` | AUTHENTICATED OPERATION | Changes desktop buddy/settings; session-gated. |
| `update_settings` | OWNER-ONLY | Session-gated; plaintext credential migration is intentionally not implemented. |
| `get_settings` | AUTHENTICATED READ | Response uses public settings masking; runtime response regression passed only for proactive stats, not this event. |
| `focus_start`, `focus_control`, `focus_dev_mode`, `focus_test_nudge` | AUTHENTICATED OPERATION | Session-gated; focus-specific policy and payload tests remain. |
| `focus_history` | AUTHENTICATED READ | Session-gated. |
| `get_memories`, `get_knowledge_graph`, `search_kg`, `kg_relations`, `kg_path` | AUTHENTICATED READ | Session-gated; data exposure and response-size tests remain. |
| `delete_memory`, `delete_document`, `delete_kg_entity` | OWNER-ONLY | Session-gated but action-specific owner confirmation is not yet enforced at every handler. |
| `upload_document`, `upload_dataset` | AUTHENTICATED OPERATION | Session-gated and payload-size limited; content/type/quotas require event-specific tests. |
| `list_documents`, `list_datasets` | AUTHENTICATED READ | Session-gated. |
| `submit_feedback` | AUTHENTICATED OPERATION | Session-gated; content redaction and size tests remain. |
| `get_feedback_stats` | AUTHENTICATED READ | Session-gated. |
| `create_mission` | OWNER-ONLY | Session-gated; mission creation policy and approval semantics require explicit tests. |
| `execute_mission`, `cancel_mission`, `pause_mission`, `resume_mission` | OWNER-ONLY / CONFIRMATION REQUIRED | Session-gated; restart/replay and action authorization remain unverified. |
| `get_missions`, `get_mission` | AUTHENTICATED READ | Session-gated. |
| `add_event_rule` | OWNER-ONLY / CONFIRMATION REQUIRED | EventEngine approval flag exists; session/action/argument binding is not fully enforced. |
| `approve_event_rule`, `revoke_event_rule`, `remove_event_rule`, `toggle_event_rule`, `fire_event_rule` | OWNER-ONLY / CONFIRMATION REQUIRED | Session-gated; ticket and restart-safe authorization remain incomplete. |
| `dry_run_event_rule`, `list_event_rules` | AUTHENTICATED READ / SIMULATION | Session-gated; dry-run must remain side-effect free. |
| `add_kg_entity` | OWNER-ONLY | Session-gated; action-specific policy remains. |
| `simulate`, `get_recommendations` | AUTHENTICATED READ / SIMULATION | Session-gated; no side-effect proof at runtime. |
| `run_evaluation` | OWNER-ONLY OPERATION | Session-gated; evaluation data/path safety remains to be tested. |
| `get_eval_results`, `get_app_context`, `get_perf_history` | AUTHENTICATED READ | Session-gated; response data classification remains. |
| `run_diagnostics` | OWNER-ONLY OPERATION | Session-gated; diagnostics may inspect local system state. |
| `weather_city`, `weather_demo`, `control_demo`, `summon_demo` | AUTHENTICATED OPERATION | Session-gated; external network/demo side effects require event-specific policy. |

## Fail-closed assessment

**VERIFIED at transport boundary:** unauthenticated and invalid Socket.IO handshakes are rejected; invalid/expired session IDs and malformed/oversized event payloads are rejected by the central hook.

**PARTIALLY VERIFIED for action policy:** the matrix identifies sensitive operations, but several handlers currently rely on ÔÇ£authenticated local sessionÔÇØ without a separate owner-only or confirmation gate. In particular, `new_email`, mission execution, event-rule mutation, destructive memory/document/knowledge-graph operations, settings updates, and computer-control resume need action-specific enforcement before Phase 1.9 acceptance.

## Required follow-up tests

1. Runtime test every OWNER-ONLY and CONFIRMATION REQUIRED event with synthetic/no-op handlers.
2. Verify cross-session, expired-session, malformed-payload and replay behavior per event class.
3. Verify no external email, computer-control, database mutation, or destructive action occurs during security tests.
4. Add action-specific guards for any event that cannot prove owner intent from the current session alone.
