# NEXORA Phase 1.9 ÔÇö Logging Audit and Credential Migration Plan

**Date:** 2026-12-11 (Asia/Colombo)  
**Status:** Audit/planning; no real credential was read, migrated, rotated, deleted, or displayed.

## 1. Logging call-site audit

### Completed safe changes

- `backend/safe_logging.py` provides user-content length summaries, exception-type summaries, and known-secret redaction.
- `backend/server.py` no longer prints raw frontend text or raw chat messages in the changed paths.
- `backend/ada.py` no longer prints raw email search queries, generic tool argument dictionaries, or email recipient/subject values in the changed paths.
- `backend/security.py` continues to redact known credential/token patterns for audit records.

### Remaining source-level raw logging classes

**PARTIALLY VERIFIED ÔÇö not all are necessarily sensitive, but all need classification:**

1. Audio/device errors and microphone names in `backend/ada.py` and `backend/server.py`.
2. Provider/library exception strings in `ada.py`, `server.py`, `email_agent.py`, `sheets_logger.py`, `weather_service.py`, `place_info.py`, and related modules.
3. Mission titles/subtask errors and EventEngine rule names/status values.
4. File paths, URLs, app-context errors, and diagnostics results.
5. Database initialization/error strings.
6. OAuth/credential-file path messages in setup utilities.

The source scan found many `print(f"...{e}")` sites. They have not been runtime-proven to contain secrets, so they remain **NOT TESTED**, not automatically classified as leaks.

### Required logging policy

**PROPOSED:**

- Use `safe_logging.exception_summary()` for provider and filesystem exceptions.
- Use metadata-only summaries for user text, email content, tool arguments, tokens, and file contents.
- Never log credential values, API keys, session tokens, email bodies, attachments, or arbitrary provider error text.
- Add structured log levels and retention limits before enabling persistent diagnostic logs.
- Keep audit records redacted and restrict audit-log access to the local owner.

## 2. Plaintext credential migration plan

### Current state

**VERIFIED source risk:** `backend/server.py` can load and save an email password in `backend/settings.json`. `public_settings()` masks it in frontend responses, but this does not protect the at-rest value.

**NOT TESTED:** whether a real `backend/settings.json` currently exists or contains a credential. No such file was read.

### Target state

**PROPOSED:** Windows Credential Manager stores the email secret under a NEXORA namespace. `settings.json` retains only non-secret email configuration and a boolean saved-state indicator. The frontend response shape remains unchanged.

### Approved adapter

`backend/secret_store.py` implements the Windows Credential Manager adapter. Synthetic disposable write/read/delete testing passed.

### Migration sequence requiring separate approval

1. Create and verify a current source/database preservation point according to the owner-approved procedure.
2. Obtain explicit approval to inspect only the specific existing credential field needed for migration; do not display it.
3. Write the value to Credential Manager using the adapter and verify a synthetic/metadata-only success result.
4. Update in-memory settings to read the protected secret; do not include the value in API responses, logs, exports, or exceptions.
5. Write a sanitized settings file that contains no password value.
6. Verify the sanitized file by parsing only its keys/metadata, not displaying values.
7. Test email connection only if separately authorized; no external message should be sent.
8. Preserve rollback capability and keep the original state unchanged until the owner approves cleanup.
9. Delete/rotate the old plaintext secret only after a separate explicit authorization and a verified recovery path.

### Migration acceptance criteria

- No password value in `settings.json`, HTTP responses, Socket.IO events, logs, diagnostics, or settings exports.
- Credential Manager read/write/delete tests pass with synthetic values.
- Existing settings UI retains its current layout and `password_saved` behavior.
- Startup without a stored secret fails safely without printing values.
- Rollback does not overwrite production databases or delete the original credential without approval.

## 3. Current limitations

- Complete runtime log capture has not been performed.
- Existing plaintext credential state remains untouched.
- A full settings JSON no-secret test has not been run against production settings.
- Phase 1.9 cannot be accepted until action-specific authorization and runtime regression gaps are resolved.
