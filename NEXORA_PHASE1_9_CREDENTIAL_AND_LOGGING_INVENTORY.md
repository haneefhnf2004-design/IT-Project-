# NEXORA Phase 1.9 ÔÇö Credential and Logging Inventory

**Assessment date:** 2026-12-10 (Asia/Colombo)  
**Scope:** Read-only source and file-metadata inspection. Secret values were not read, displayed, copied, or executed. No production source, database, dependency, credential, or Git state was modified.

## Executive result

**VERIFIED source finding:** the current backend supports plaintext email-password persistence in `SETTINGS` and `backend/settings.json` when email settings are saved. The UI response masks the password, but that does not protect the at-rest value.

**VERIFIED source finding:** many debug/error prints include user-controlled or operational data. The existing redaction helper is not visibly applied to all such prints.

## Credential storage findings

### `backend/server.py`

- `SETTINGS_FILE` is `backend/settings.json` (**VERIFIED source path**).
- The default settings structure includes an email `password` field (**VERIFIED**).
- `load_settings()` loads the settings JSON into in-memory `SETTINGS` (**VERIFIED**).
- `save_settings()` serializes the complete `SETTINGS` object to JSON (**VERIFIED**).
- `update_settings()` accepts an email password and merges it into `SETTINGS` before saving (**VERIFIED**).
- `email_credentials()` reads the password from settings first and environment fallback second (**VERIFIED**).
- `public_settings()` blanks the password in the response and exposes only a boolean `password_saved` indicator (**VERIFIED mitigation**).

**Assessment:** plaintext at-rest storage remains **VERIFIED** at source level. No password value was read. Whether `backend/settings.json` currently exists was not established by the metadata-only scan; its contents were not inspected.

### Historical sensitive file

`_creds.py` exists at the project root by filename metadata. It was not opened or executed, in accordance with the project restrictions. Its contents and risk remain **NOT TESTED** in this inventory.

## Logging findings

**PARTIALLY VERIFIED ÔÇö central redaction helper.** `backend/security.py` defines `redact()`, secret-pattern matching, and an audit helper. The helper is useful but pattern coverage and call-site coverage are not runtime-tested.

**VERIFIED ÔÇö unredacted debug/error paths exist in source.** Examples include:

- `backend/ada.py` prints tool arguments and user-facing query details in debug messages.
- `backend/server.py` prints text/message prefixes, device names, exception strings, and operational errors.
- `backend/server.py` prints an email-password length, not the password itself; this still reveals credential-related metadata.
- Several exception handlers forward `str(e)` to logs or client events. The sensitivity of provider/library exception text is not established.

**NOT TESTED:** actual runtime log contents, whether a particular exception contains a secret, log access controls, retention, rotation, and whether audit files are exposed through any endpoint.

## Risk classification

| Risk | Status | Reason |
|---|---|---|
| Plaintext email credential at rest | VERIFIED / HIGH | Settings persistence serializes the password field to JSON. |
| Historical credential file exposure | PARTIALLY VERIFIED / HIGH | `_creds.py` exists; contents were intentionally not inspected. |
| Sensitive data in debug logs | VERIFIED / MEDIUM-HIGH | Multiple source prints include arguments, text, or exception details without a visible universal redaction boundary. |
| UI password disclosure | PARTIALLY VERIFIED / MEDIUM | `public_settings()` masks the response, but the full server-side settings object remains plaintext in memory/storage. |
| Secret leakage through errors | NOT TESTED / MEDIUM | Exception and provider responses may contain sensitive details; no runtime test was performed. |

## Proposed remediation

**PROPOSED ÔÇö protected credential storage:** migrate email credentials to Windows Credential Manager or another owner-approved OS-protected secret store. Keep only non-secret configuration in `settings.json`. Support a one-time migration path that does not log or echo the old value, then require explicit owner approval before removing the old plaintext field.

**PROPOSED ÔÇö compatibility:** preserve `public_settings()` response shape (`password_saved` boolean and blank password field) so the frontend design and settings UI remain unchanged.

**PROPOSED ÔÇö logging boundary:** route operational diagnostics through a redacting logger; prohibit raw tool arguments, email bodies, credentials, tokens, file contents, and provider exception payloads from logs. Add tests for redaction and log retention.

**PROPOSED ÔÇö historical file handling:** do not execute `_creds.py`. Review its status only through an approved security process; any credential rotation or deletion requires a separate owner-approved recovery/rotation plan.

## Required tests before accepting remediation

- Secret-store write/read/delete tests using a disposable test credential only.
- Settings serialization test proving no password value is written to JSON or exported settings.
- UI regression test proving settings display and `password_saved` behavior remain unchanged.
- Logging tests with representative secret patterns and provider error text.
- Audit-log access and retention tests.
- Negative tests proving secrets are absent from HTTP responses, Socket.IO events, diagnostics, and exception messages.

## Owner decisions required

1. Approve Windows Credential Manager versus another protected local store.
2. Approve handling of any existing plaintext credential in `settings.json`, if present, including migration and rotation timing.
3. Approve the scope of log retention and whether existing logs may be archived or purged.
4. Approve a disposable test credential and isolated test profile for verification.

## Current conclusion

**PARTIALLY VERIFIED.** Source-level credential and logging risks are documented without accessing secret values. Remediation is not implemented. The next safe implementation slice is a test-first secret-store adapter and redaction test suite, followed by a guarded settings migration after owner decisions.
