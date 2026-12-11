# NEXORA ÔÇö Phase 1.7 Security Remediation Implementation Plan

Project: `C:\Users\Ahamed Haneef\Desktop\IT-Project--main\IT-Project--main`

Plan date: 2026-12-10
Plan type: design and implementation planning only
Approval status: **NOT APPROVED ÔÇö NO REMEDIATION IMPLEMENTED**

## Status vocabulary

- **VERIFIED** ÔÇö directly established from current source or file-system evidence.
- **PARTIALLY VERIFIED** ÔÇö a code path or historical test exists, but runtime/coverage evidence is incomplete.
- **UNVERIFIED** ÔÇö evidence is not available under the approved scope.
- **PROPOSED** ÔÇö a future design or change; it is not implemented or approved.

## 1. Executive summary

Nexora has existing security-related mechanisms for Bluey per-run authentication, tool confirmations, event-rule approvals, mission blocking, secret detection/redaction and emergency stop. The current Electron boundary is permissive: `electron/main.js` sets `nodeIntegration: true` and `contextIsolation: false`, no preload bridge exists, and `src/App.jsx` accesses `window.require('electron').ipcRenderer` directly. The backend has no verified general user/session authentication for all HTTP and Socket.IO operations. Approval requests use in-memory UUIDs, but expiry, session binding, replay protection and argument binding are not verified. Email credentials have a password-handling path, but protected Windows storage is not verified.

This plan preserves the existing React/Vite visual design and existing backend contracts wherever possible. The first implementation stages establish a rollback point and compatibility shims, then harden the Electron boundary, backend sessions, approval tickets, automation persistence and credential storage. Each stage is isolated, test-driven and reversible. No database migration, credential rotation, Git operation or source change is authorized by this plan.

## 2. Confirmed current security baseline

| Baseline item | Status | Current evidence |
|---|---|---|
| Authoritative folder is accessible | VERIFIED | Exact Desktop project folder exists and was audited. |
| Folder is a Git checkout | VERIFIED | No `.git` directory; branch/index/history unavailable. |
| Electron `nodeIntegration` | VERIFIED | `electron/main.js:24` sets `true`. |
| Electron `contextIsolation` | VERIFIED | `electron/main.js:25` sets `false`. |
| Electron preload bridge | VERIFIED | `electron/` contains only `main.js`; no preload exists. |
| Renderer IPC access | VERIFIED | `src/App.jsx:24-28` uses `window.require('electron').ipcRenderer`. |
| Bluey authentication | VERIFIED | Per-run `APA_BLUEY_TOKEN` and `X-Bluey-Token` check in `backend/server.py:161-165, 360-365`. |
| General FastAPI authentication | PARTIALLY VERIFIED | `/bluey/ask` is protected; general route authentication is not established. |
| Socket.IO authentication | PARTIALLY VERIFIED | CORS allowlist exists; complete session/event authorization is not established. |
| Approval mechanism | PARTIALLY VERIFIED | Pending confirmation UUIDs, UI confirmation and tool-runner blocking exist. |
| Approval ticket guarantees | UNVERIFIED | Expiry, replay, session and exact-argument binding were not found/verified. |
| Mission/EventEngine safety | PARTIALLY VERIFIED | Approval gates and blocking paths exist; current runtime evidence is absent. |
| Credential protection | PARTIALLY VERIFIED | Password is masked/omitted from public settings, but durable protected storage is not verified. |
| Secret redaction | PARTIALLY VERIFIED | `backend/security.py` contains redaction/audit helpers; all logging paths are not proven safe. |
| SQLite databases | VERIFIED | No `.db`, `.sqlite` or `.sqlite3` files exist in this exact folder. |
| Verified backup | VERIFIED | No verified backup exists; none was created. |

The old hardcoded Python path reported in older research documents is not present in the current `electron/main.js:80-98`; that historical claim is stale for this source baseline. Legacy launcher paths remain a separate compatibility issue and are outside the first security change unless explicitly approved.

## 3. Prioritized security issues

### P0-1 ÔÇö Electron renderer privilege boundary

- Status: **VERIFIED** current insecure configuration; **PROPOSED** remediation.
- Risk: Renderer compromise can expose Node/Electron capabilities because Node integration is enabled and context isolation is disabled.
- Affected features: Minimize/maximize/show/close window controls, Electron startup, renderer boot, browser-vs-Electron fallback behavior.

### P0-2 ÔÇö Backend and Socket.IO identity boundary

- Status: **PARTIALLY VERIFIED** current Bluey-only token plus CORS; **PROPOSED** complete session model.
- Risk: Sensitive events may rely on localhost trust or UI state instead of server-side identity and authorization.
- Affected features: settings, email, documents, missions, event rules, memory/knowledge, diagnostics, computer controls and shutdown.

### P0-3 ÔÇö Approval ticket integrity

- Status: **PARTIALLY VERIFIED** confirmation flow; **UNVERIFIED** strong ticket properties; **PROPOSED** hardened ticket design.
- Risk: Replay, expiry bypass, wrong-session resolution or modified arguments could authorize an unintended side effect.
- Affected features: voice tools, computer actions, email actions, mission/event execution.

### P0-4 ÔÇö Restart-safe Mission Control/EventEngine state

- Status: **PARTIALLY VERIFIED** current approval gates; **PROPOSED** fail-closed restart handling.
- Risk: An approved/queued action could execute after restart without fresh authorization or with uncertain state.
- Affected features: scheduled rules, mission resume, worker restart, cancellation and recovery.

### P0-5 ÔÇö Credential protection

- Status: **PARTIALLY VERIFIED** password path and UI masking; **UNVERIFIED** protected storage; **PROPOSED** Windows protected-store adapter.
- Risk: Email/provider secrets could enter settings, logs, process state or exports.
- Affected features: email inbox/compose, Gemini/OmniRoute/Vertex configuration, Google Sheets integration.

### P1-1 ÔÇö Logging and data protection

- Status: **PARTIALLY VERIFIED** redaction helpers; **PROPOSED** complete structured logging policy.
- Risk: Secrets, email content, prompts, memory or telemetry may appear in diagnostic logs.
- Affected features: diagnostics, audit log, proactive log, error reporting and evaluation.

## 4. Proposed architecture and design

### 4.1 P0 Electron preload bridge

Status: **PROPOSED**

Create a minimal `electron/preload.js` with `contextBridge` APIs rather than exposing `ipcRenderer` directly. The first bridge should expose only:

- `windowControls.minimize()`
- `windowControls.maximize()`
- `windowControls.show()`
- `windowControls.close()`

Implementation design:

1. Set `nodeIntegration: false` and `contextIsolation: true`.
2. Add `preload: path.join(__dirname, 'preload.js')`.
3. Keep the renderer UI and button labels unchanged; replace only the internal IPC call sites in `src/App.jsx`.
4. Keep `src/App.legacy.jsx` unchanged initially; decide separately whether it remains a non-entry reference.
5. Validate that the sender is the expected main window before acting.
6. Use fixed channel names and zero arbitrary channel forwarding.
7. Validate arguments as empty/known values; window controls should accept no user-controlled payload.
8. Preserve `setWindowOpenHandler` behavior and explicitly review navigation policy.
9. Decide whether `sandbox: true` is compatible with the existing renderer/dependencies; enable only after packaged smoke tests.

Likely files:

- `electron/main.js`
- New `electron/preload.js`
- `src/App.jsx`
- Possibly `src/App.legacy.jsx` only if it remains an active build path.
- `package.json` only if packaging/configuration requires it; no dependency change is assumed.

### 4.2 P0 backend authentication/session model

Status: **PROPOSED**

Use a local-first per-run session established by the Electron main process and consumed by both HTTP and Socket.IO. Do not place provider keys or email passwords in the renderer.

Proposed flow:

1. Backend creates a cryptographically random per-run session secret before accepting sensitive operations.
2. Electron obtains the session through a tightly scoped local bootstrap channel; the renderer receives only a short-lived session handle if required.
3. Socket.IO `connect` validates the session handshake and stores a server-side session record.
4. HTTP sensitive routes require the same session validation; `/status` remains minimal and may be intentionally unauthenticated.
5. Every sensitive event maps to an authorization class: read-only, user-confirmed, owner-only or disabled.
6. Validate origin and session, then validate payload schema, then authorize, then execute.
7. Fail closed on missing/invalid/expired session; never infer authorization from a frontend disabled state.
8. Keep BlueyÔÇÖs per-run token as a separate service-to-backend credential or consolidate only after compatibility tests.

Likely files:

- `backend/server.py`
- New small backend auth/session module, proposed name `backend/session_auth.py`
- `backend/bluey_buddy.py`
- `src/App.jsx` only for session bootstrap/connection plumbing, not visual changes.
- Test modules under `tests/`.

Sensitive HTTP/event groups to classify:

- HTTP: `/bluey/ask` (service-authenticated), `/status` and `/proactive/stats` (minimal health/read policy).
- Socket.IO: `update_settings`, email fetch/send, `resolve_confirmation`, `start_audio`/`stop_audio`, `upload_document`/delete, memory/knowledge mutations, mission create/execute/pause/resume/cancel, event-rule approve/fire/toggle/remove, computer control, shutdown and evaluation/data upload.
- Read-only events may still require a valid session to prevent cross-client data access.

### 4.3 P0 approval tickets

Status: **PROPOSED**

Define a server-side `ApprovalTicket` containing:

- Random ticket ID and nonce.
- Session ID and client/user binding.
- Action/tool name.
- Canonical normalized arguments hash.
- Issued time, expiry time and one-time consumed state.
- Optional risk class and UI display summary.

Required behavior:

1. Generate tickets only on the server after policy evaluation.
2. Send the UI a redacted display summary plus ticket ID; never send secrets.
3. Resolve only if session, ticket ID, action and argument hash match.
4. Atomically consume before executing a side effect; if execution fails, the ticket remains consumed.
5. Reject expired, already consumed, wrong-session, wrong-action or modified-argument requests.
6. Clean up abandoned tickets with bounded lifetime.
7. Do not allow an AI-generated plan, voice tool or event rule to approve its own ticket.

Compatibility strategy: preserve the existing `tool_confirmation_request` and `resolve_confirmation` event names initially, while adding server-side ticket fields and validation behind the existing UI flow.

Likely files:

- `backend/ada.py`
- `backend/server.py`
- `backend/security.py`
- `backend/tool_runner.py`
- `backend/mission_control.py`
- `backend/event_engine.py`
- `src/App.jsx` only to carry/display non-secret ticket metadata.

### 4.4 P0 Mission Control and EventEngine

Status: **PROPOSED**

Use explicit states such as `draft`, `awaiting_approval`, `approved`, `running`, `completed`, `failed`, `cancelled`, `blocked` and `needs_reapproval`.

Rules:

- Any sensitive action not provably approved after restart becomes `needs_reapproval`.
- Approval is bound to the exact step/action/arguments and cannot be inherited by changed steps.
- EventEngine `run_tool` and `run_mission` remain blocked by default until a fresh valid approval exists.
- A dry run never consumes a ticket and never performs an external side effect.
- Mission checkpoints record authorization state separately from execution state.
- Cancellation and emergency stop prevent new actuator steps and mark uncertain in-flight steps for manual review.

Likely files:

- `backend/mission_control.py`
- `backend/event_engine.py`
- `backend/digital_twin.py`
- `backend/tool_runner.py`
- `backend/security.py`
- Existing test modules plus a new isolated authorization/automation test module.

No production database schema change is planned until actual database files exist, a backup is verified and the owner approves a migration.

### 4.5 P0 credential protection

Status: **PROPOSED**; current storage risk is **PARTIALLY VERIFIED**.

Design an adapter boundary, for example `backend/secret_store.py`, with operations:

- `get_secret(name)`
- `set_secret(name, value)`
- `delete_secret(name)`
- `has_secret(name)`

Windows implementation should use an owner-approved protected mechanism such as Windows Credential Manager. The application settings should store only non-secret metadata (`password_saved`, account label, server names). Provider keys and email passwords must never be returned to React, serialized into settings exports or printed.

Compatibility strategy:

- Preserve the existing Settings UI shape and ÔÇ£saved/leave blankÔÇØ behavior.
- Replace only backend persistence and retrieval behind the existing settings events.
- Provide an explicit migration path only after owner approval; do not silently copy a password.
- Keep environment-variable support for development where policy allows, but never echo values.

Likely files:

- `backend/server.py`
- `backend/email_agent.py`
- `backend/ada.py`
- `backend/sheets_logger.py`
- New `backend/secret_store.py`
- `src/components/SettingsWindow.jsx` only if a non-secret status/clear control is needed.

### 4.6 P1 logging and data protection

Status: **PROPOSED**; current redaction code is **PARTIALLY VERIFIED**.

Design:

- Route operational events through structured logging with severity/component/event IDs.
- Apply `security.redact` before every log, audit, telemetry and Socket.IO error payload.
- Never log raw email bodies, passwords, tokens, API keys, authorization ticket arguments or full memory contents.
- Define local log retention, file permissions and deletion/rotation policy with owner approval.
- Keep telemetry opt-in and minimize fields.
- Add a synthetic secret corpus test across every logger.

Likely files:

- `backend/security.py`
- `backend/server.py`
- `backend/ada.py`
- `backend/telemetry.py`
- `backend/proactive.py`
- `backend/sheets_logger.py`
- `backend/diagnostics.py`

## 5. Existing features that could be affected

| Feature | Potential effect | Compatibility control |
|---|---|---|
| Frameless Electron window buttons | Direct `ipcRenderer` calls will stop working after Node integration is disabled | Keep same events through preload API and test all four controls. |
| Browser development mode | `window.require` is unavailable outside Electron | Preserve existing try/catch fallback and make the bridge optional in browser mode. |
| Socket.IO connection | Session handshake may change connect timing | Keep existing event names and add explicit connection error states. |
| Voice confirmations | Ticket fields and session checks may alter approval timing | Preserve confirmation UI; fail closed with a clear non-secret error. |
| Email settings | Password no longer persisted in ordinary settings | Preserve saved/blank UI semantics and expose only boolean saved status. |
| Missions/events | Restart may require reapproval instead of resuming automatically | Prefer safety; show `needs_reapproval` in existing mission/event UI. |
| Bluey | Existing per-run token must remain compatible with session model | Test Bluey independently before changing its token flow. |
| Memory/RAG/knowledge graph | No visual redesign; backend session/data access may become stricter | Use isolated test data and retain existing event names. |
| Computer controls | More actions may require confirmation or valid session | Preserve emergency stop; add denial states rather than silently executing. |
| External integrations | Credential store and auth changes may affect availability | Keep integrations optional and report configuration status without values. |

## 6. Backward-compatibility considerations

- Preserve the current React component tree, CSS, layout, colors, animations and navigation.
- Preserve existing Socket.IO event names and payloads where safe; add fields rather than renaming events in the first migration.
- Preserve the Electron window-control UX through a compatibility preload API.
- Keep development/browser mode functional without privileged APIs.
- Keep BlueyÔÇÖs per-run token until a tested replacement is approved.
- Do not migrate or rewrite databases in the first security implementation slice.
- Treat existing pending confirmations as invalid after a backend restart.
- Keep cloud/provider integrations optional and local-first.
- Avoid dependency changes unless an approved design proves a required capability is unavailable in the current stack.

## 7. Step-by-step implementation sequence

### Gate 0 ÔÇö Owner approval and preservation

Status: **PROPOSED**

1. Confirm the authoritative folder and whether a Git baseline will remain standalone.
2. Obtain approval for an external backup/archive and verify it before source changes.
3. Decide the allowed Windows test profile/VM and credential-store policy.
4. Record the current source manifest and report hashes.

Exit criteria: verified rollback artifact, written scope approvals, no secrets exposed.

### Slice 1 ÔÇö Electron bridge in an isolated build

1. Add preload bridge with four allowlisted window APIs.
2. Enable context isolation and disable Node integration.
3. Remove renderer `window.require` usage from the active entry path.
4. Add sender/channel/argument validation in main process.
5. Build and run renderer/browser fallback checks.

Exit criteria: window controls work through preload; renderer cannot access `require`/`ipcRenderer`; visual design is unchanged.

### Slice 2 ÔÇö Session/auth contract

1. Define session bootstrap and lifetime.
2. Add Socket.IO connect validation and server-side session registry.
3. Add HTTP dependency for sensitive routes.
4. Classify every event and validate payload schemas.
5. Keep health endpoints minimal and unauthenticated only if explicitly approved.

Exit criteria: unauthorized clients cannot read or mutate sensitive state; authorized UI remains connected.

### Slice 3 ÔÇö Approval ticket hardening

1. Introduce canonical argument normalization and hashing.
2. Issue server-side expiring tickets.
3. Bind tickets to session/action/arguments and consume atomically.
4. Preserve current confirmation UI/event names.
5. Add safe failure and timeout cleanup.

Exit criteria: denial, expiry, replay, wrong-session and modified-argument cases produce zero side effects.

### Slice 4 ÔÇö Mission/EventEngine restart safety

1. Separate approval state from execution state.
2. Mark uncertain sensitive work `needs_reapproval` after restart.
3. Require fresh tickets for event rules and mission steps.
4. Verify cancellation/emergency-stop containment.

Exit criteria: restart cannot automatically execute an uncertain sensitive action.

### Slice 5 ÔÇö Credential store adapter

1. Implement the approved protected-store adapter.
2. Keep secrets out of settings responses and logs.
3. Preserve Settings UI behavior with non-secret status.
4. Migrate only with explicit owner approval and a test account.

Exit criteria: synthetic credentials never appear in settings, frontend, logs, audit records or errors; email works with protected retrieval.

### Slice 6 ÔÇö Logging/data protection and security acceptance

1. Route sensitive logging through redaction.
2. Add retention and access policy.
3. Run isolated regression/security tests.
4. Run approved packaged Electron and Windows tests.
5. Record remaining risks and obtain explicit sign-off.

Exit criteria: evidence package includes environment, source baseline, test results, known limitations and approval status.

## 8. Tests required for each stage

### Electron

- Preload API allowlist tests.
- Renderer cannot access `require`, `process`, `ipcRenderer` or arbitrary IPC channels.
- Sender validation rejects non-main-window senders.
- Invalid channel/argument tests.
- Minimize/maximize/show/close smoke tests.
- Browser development fallback test.
- Packaged Windows smoke test.

### Authentication

- Missing, invalid, expired and wrong-session HTTP requests.
- Socket.IO handshake with missing/invalid/expired session.
- Per-event read/mutate authorization matrix.
- Malformed payload and oversized payload tests.
- Origin/CORS tests that do not substitute for session validation.

### Approval tickets

- Denied request has no side effect.
- Expired ticket has no side effect.
- Replayed ticket has no side effect.
- Modified-argument ticket is rejected.
- Wrong-session ticket is rejected.
- Duplicate resolution is safe.
- Ticket is consumed atomically before side effect execution.
- AI/voice/event code cannot approve its own ticket.

### Mission/EventEngine

- Unapproved rules remain blocked.
- Restart converts uncertain sensitive work to `needs_reapproval`.
- Dry run performs no side effect and does not consume approval.
- Cancellation and emergency stop block subsequent actuators.
- Checkpoint recovery does not skip approval.

### Credential/logging

- Synthetic password/API key/token corpus is redacted.
- Secrets never appear in frontend settings response or exports.
- Secrets never appear in logs, audit JSONL, telemetry or error details.
- Protected-store get/set/clear behavior works with a disposable test credential.
- Email integration uses protected retrieval without exposing the value.

### Data protection

- If databases exist later, hash and backup each without reading records.
- Restore to an isolated directory.
- Run SQLite integrity checks on copies only.
- Never use production files for migration or destructive tests.

## 9. Rollback and recovery strategy

- Do not begin implementation without an owner-approved, independently verified backup/archive.
- Implement each slice in a separately identifiable change set once Git/baseline policy is approved.
- Preserve the previous Electron build until the preload build passes packaged smoke tests.
- Use feature flags or compatibility adapters for auth/ticket transitions where possible.
- Revoke all outstanding approval tickets after backend restart, auth-key change or detected inconsistency.
- If a security change blocks startup, restore the previous build from the verified artifact; do not reset or clean the current folder.
- Never restore exposed credentials; provider recovery is owner-controlled.
- For database work, restore only into an isolated directory first. Production restoration requires explicit approval.
- For Windows tests, use a disposable profile/VM and recover by discarding that environment.

## 10. Acceptance criteria

Phase 1.7 remediation can be considered technically accepted only when all applicable criteria are evidenced:

1. Renderer has no direct privileged Node access.
2. Window controls work through an allowlisted preload bridge.
3. Sensitive HTTP routes and Socket.IO events require valid server-side session authorization.
4. Approval tickets are expiring, single-use, session-bound and argument-bound.
5. Denied, expired, replayed, modified and wrong-session approvals produce zero external side effects.
6. Missions/events fail closed after restart when approval cannot be proven.
7. Email/provider secrets are stored through an approved protected mechanism and never reach frontend state or logs.
8. Redaction tests cover logs, audit, telemetry, errors and responses.
9. Existing visual design and approved desktop interactions remain functionally intact.
10. Tests run in isolated environments with a recorded source baseline.
11. Packaged Electron and approved Windows tests pass.
12. Remaining risks are documented and explicitly accepted or scheduled.

Technical acceptance is not project-owner approval. Owner approval must be recorded separately.

## 11. Remaining risks and unresolved decisions

- The authoritative workspace has no Git metadata; owner must decide whether to keep it standalone or establish a controlled Git baseline.
- No SQLite files or verified backups exist in this exact folder; later runtime creation needs a preservation gate.
- The approved local authentication/session model is undecided.
- The approved Windows secret-storage mechanism is undecided.
- Whether `sandbox: true` is compatible with the existing Electron dependencies is unverified.
- Whether the UI should display `needs_reapproval` or a generic blocked status is a compatibility decision.
- Provider authentication and cloud privacy policy remain outside this plan until credentials/configuration are owner-approved.
- Windows 11 packaged-app and actuator behavior remain unverified.
- Lecturer/PI approval requirements for software hardening are not established; owner clarification is required and research approval must not be treated as security approval.

## 12. Explicit approvals required before implementation

1. Approval to create/verify a preservation backup.
2. Approval of the Electron preload/context-isolation architecture.
3. Approval of the local HTTP/Socket.IO session model.
4. Approval of the authorization-ticket format and fail-closed behavior.
5. Approval of Mission/EventEngine restart semantics.
6. Approval of the protected credential-storage mechanism.
7. Approval of the isolated Windows/Electron test environment.
8. Approval to begin implementation slice 1.

## Plan conclusion

This document is an implementation plan only. It does not claim that any security issue is fixed, does not approve remediation and does not authorize source changes. The existing NEXORA frontend design and working features must remain preserved throughout any future approved implementation.
