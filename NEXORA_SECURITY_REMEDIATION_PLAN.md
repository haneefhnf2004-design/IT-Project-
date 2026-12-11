# NEXORA ÔÇö Security Remediation Plan

Project: `C:\Users\Ahamed Haneef\Desktop\IT-Project--main\IT-Project--main`

Plan type: proposed remediation only
Date: 2026-12-10
Approval status: **NOT APPROVED**

## Governance and boundaries

This is a proposal. No item in this plan is technically implemented or project-owner approved merely because it appears here. The research PI decision in `research/FINAL_DECISION_MEMO.md` is not software-security approval. `research/ADA_V2_APPROVAL_STATUS.md` says lecturer approval is pending; whether lecturer/PI approval is required for each software security change is an owner clarification item, not an assumption.

No credential rotation, Git-history rewrite, database migration, source change, dependency change, Windows security change or external account operation is authorized by this document.

## Stage A ÔÇö Credential Containment

### A1 ÔÇö Secret-safe exposure assessment

- Priority: P0
- Risk addressed: Historical Git exposure and unknown credential validity.
- Proposed change: In an owner-approved isolated clone, scan history for secret patterns and report only redacted secret classes/locations. Do not inspect or print values in the working checkout.
- Responsible role: Project owner approves; security reviewer performs; developer records evidence.
- Dependencies: Verified backup, isolated clone, owner approval, remote-repository coordination.
- Acceptance criteria: Redacted findings list, affected credential classes identified, no secret values in output, current checkout unchanged.
- Test procedure: Re-run scan on the isolated clone and verify redaction.
- Rollback/recovery: Delete the isolated clone after evidence retention is approved; preserve the original checkout.
- Required approval: Project owner and any repository owner/maintainer.

### A2 ÔÇö Credential revocation/rotation

- Priority: P0
- Risk addressed: Potentially exposed email, AI, OAuth or gateway credentials.
- Proposed change: Owner-controlled revocation/rotation through provider consoles; update local configuration only through an approved secure process.
- Responsible role: Project owner performs provider operations; developer assists with non-secret configuration.
- Dependencies: A1 exposure assessment and provider inventory.
- Acceptance criteria: Old credentials revoked/expired, new credentials tested without appearing in logs or frontend responses.
- Test procedure: Synthetic/configuration checks and provider health checks that report status only.
- Rollback/recovery: Provider-specific recovery procedure controlled by owner; never restore an exposed secret.
- Required approval: Explicit owner approval for each provider/account.

### A3 ÔÇö Protected email credential storage

- Priority: P0
- Risk addressed: Plaintext password in settings/configuration or process output.
- Proposed change: Store email secret in Windows Credential Manager or another owner-approved protected store; keep only a reference/availability flag in settings.
- Responsible role: Developer implements; project owner supplies/controls credentials; tester verifies redaction.
- Dependencies: A1/A2, Windows test profile, backup of non-secret settings.
- Acceptance criteria: Password is absent from frontend payloads, settings files, logs, crash output and audit records; email flow works with a test account.
- Test procedure: Synthetic credential redaction tests and isolated email integration test.
- Rollback/recovery: Revert code/configuration in a separate branch or restore non-secret settings; do not restore plaintext secrets.
- Required approval: Project owner; security owner if applicable.

### A4 ÔÇö Configuration and log redaction

- Priority: P1
- Risk addressed: Provider credentials or personal data appearing in logs/audits.
- Proposed change: Centralize secret access and redaction; define log retention and protected permissions.
- Responsible role: Developer; tester validates.
- Dependencies: A2/A3 and a synthetic-secret test corpus.
- Acceptance criteria: Synthetic secrets never appear in logs, audit JSONL, Socket.IO responses or frontend state.
- Test procedure: Exercise every logging/error path with synthetic values and scan outputs.
- Rollback/recovery: Disable new logging sink and restore prior redaction behavior while retaining safe evidence.
- Required approval: Project owner for retention/storage policy.

## Stage B ÔÇö Git History Protection

### B1 ÔÇö Isolated history-cleanup procedure

- Priority: P0
- Risk addressed: Historical secrets remaining in repository history.
- Proposed change: Prepare a procedure using an isolated clone, verified backup, secret replacement and force-push coordination. Do not rewrite the current checkout.
- Responsible role: Project owner/repository maintainer approves and coordinates; security reviewer verifies.
- Dependencies: A1/A2, verified backup, confirmed repository ownership and collaborator list.
- Acceptance criteria: Dry-run procedure reviewed; remote impact, collaborator recovery and rollback plan documented.
- Test procedure: Run the cleanup tool only in a disposable clone and verify history scan results.
- Rollback/recovery: Restore remote from an approved backup if the owner authorizes that recovery; never use `git reset --hard` on the current checkout.
- Required approval: Explicit repository owner approval and coordinated collaborator notice.

### B2 ÔÇö Clean baseline decision

- Priority: P1
- Risk addressed: Unclear authoritative checkout and absent Git metadata.
- Proposed change: Owner decides whether the Desktop folder should remain standalone or be connected to the supplied GitHub repository.
- Responsible role: Project owner.
- Dependencies: B1 and verified backup.
- Acceptance criteria: Authoritative path, remote, branch and baseline are documented.
- Test procedure: Read-only status/log verification after owner-approved setup.
- Rollback/recovery: Remove only newly added metadata/remote configuration with owner approval; no destructive cleanup.
- Required approval: Project owner.

## Stage C ÔÇö Authorization Hardening

### C1 ÔÇö Server-side event authorization matrix

- Priority: P0
- Risk addressed: Sensitive Socket.IO events callable by an unauthorized connected client.
- Proposed change: Define per-event authentication, authorization, validation and side-effect classification on the backend; do not rely on disabled UI controls.
- Responsible role: Developer; security reviewer approves design; tester validates.
- Dependencies: Owner decision on local session model and C2 ticket format.
- Acceptance criteria: Every sensitive event rejects missing/invalid session and malformed arguments; read-only health endpoints remain intentionally limited.
- Test procedure: Negative and positive tests for every event group.
- Rollback/recovery: Feature-flag or revert the isolated code change while preserving the previous frontend contract.
- Required approval: Project owner/security owner.

### C2 ÔÇö Expiring, single-use, argument-bound approval tickets

- Priority: P0
- Risk addressed: Approval replay, expiry bypass, wrong-action approval or modified arguments.
- Proposed change: Bind ticket to session, action, normalized arguments, nonce and expiry; consume atomically once; fail closed.
- Responsible role: Developer; tester/security reviewer.
- Dependencies: C1 and isolated test database/storage.
- Acceptance criteria: Denied, expired, replayed, wrong-session and modified-argument requests cause zero external side effects.
- Test procedure: Dedicated authorization matrix with fake side-effect tools and counters.
- Rollback/recovery: Revoke outstanding tickets and disable sensitive actions if uncertainty occurs.
- Required approval: Project owner before any sensitive-action code change.

### C3 ÔÇö Mission Control and EventEngine safety

- Priority: P0
- Risk addressed: Automation executing unapproved tools or recovering incorrectly after restart.
- Proposed change: Keep approval-required actions blocked by default; persist state atomically; validate tool/arguments at execution time; fail closed on uncertain state.
- Responsible role: Developer; tester.
- Dependencies: C1/C2 and D1 isolated database procedure.
- Acceptance criteria: Only approved, valid, unexpired actions execute; dependents are contained after failure; restart/cancel behavior is safe.
- Test procedure: Isolated tests for blocked/approved/expired/replayed rules, restart, cancel, dry-run and failure containment.
- Rollback/recovery: Stop automation worker and resume only from a verified checkpoint.
- Required approval: Project owner.

## Stage D ÔÇö Database and Data Protection

### D1 ÔÇö Backup/restore verification

- Priority: P0
- Risk addressed: Data loss during runtime changes or future migrations.
- Proposed change: Inventory actual SQLite paths, create timestamped verified backups, run integrity checks and restore into a separate temporary directory.
- Responsible role: Project owner approves destination; developer/tester performs verification.
- Dependencies: Confirmed authoritative workspace and existing database discovery.
- Acceptance criteria: Every existing database has a hash, readable backup and successful isolated restore; no production file changed.
- Test procedure: Read-only SQLite integrity check and isolated restore test without exposing rows.
- Rollback/recovery: Restore only to a separate location first; production restoration requires explicit owner approval.
- Required approval: Project owner.

### D2 ÔÇö Data minimization and access boundaries

- Priority: P1
- Risk addressed: Sensitive memories, email data or telemetry exposed to unintended components.
- Proposed change: Document data classes, retention, access paths and redaction rules; keep local-first defaults.
- Responsible role: Project owner defines policy; developer implements; tester verifies.
- Dependencies: D1 and A4.
- Acceptance criteria: No sensitive record is returned to frontend/logs without an intentional, authorized path.
- Test procedure: Synthetic-data access tests and response/log scans.
- Rollback/recovery: Disable optional telemetry/integration paths without deleting user data.
- Required approval: Project owner; lecturer/PI only if required by the research data policy.

## Stage E ÔÇö Electron and Windows Security

### E1 ÔÇö Electron boundary review

- Priority: P0
- Risk addressed: Renderer compromise through `nodeIntegration: true` and `contextIsolation: false`.
- Proposed change: Design a minimal preload IPC bridge, isolate the renderer, validate IPC arguments and restrict navigation.
- Responsible role: Developer; security reviewer/tester.
- Dependencies: Backup, packaged-app test environment and approval to change Electron security configuration.
- Acceptance criteria: Renderer has no direct privileged Node access; only allowlisted IPC calls work; external navigation is constrained.
- Test procedure: Packaged Windows smoke tests and malicious-argument IPC tests.
- Rollback/recovery: Keep a versioned build and revert only the approved Electron boundary change if startup regresses.
- Required approval: Project owner.

### E2 ÔÇö Windows 11 runtime acceptance

- Priority: P0
- Risk addressed: Unsafe file, process, input, clipboard, power or settings operations.
- Proposed change: Test in a non-production Windows profile/VM with explicit allowlists, emergency stop and confirmation flows.
- Responsible role: Tester runs; developer fixes; project owner approves test scope.
- Dependencies: C1/C2, E1 and safe test fixtures.
- Acceptance criteria: Read-only actions work; denied/cancelled/expired actions produce no side effect; emergency stop blocks actuators; recovery is documented.
- Test procedure: Safe matrix; no shutdown, data deletion, credential entry or public communication.
- Rollback/recovery: Reset the disposable test profile/VM; never restore destructive actions to production by default.
- Required approval: Project owner before any desktop-control test.

## Stage F ÔÇö Security Acceptance

### F1 ÔÇö Current security regression suite

- Priority: P0
- Risk addressed: Historical tests being treated as current security proof.
- Proposed change: Add/run a dedicated suite for redaction, authentication, authorization tickets, event authorization, database backup/restore and Electron/Windows boundaries.
- Responsible role: Developer and tester; security reviewer signs evidence.
- Dependencies: AÔÇôE approvals and isolated fixtures.
- Acceptance criteria: Test results include environment, source baseline, pass/fail details and known limitations; no production database or credential used.
- Test procedure: Run offline/isolated tests first, then owner-approved integration tests.
- Rollback/recovery: Preserve test artifacts separately; disable only the failing optional integration.
- Required approval: Project owner for acceptance; lecturer/PI only where research/participant data is involved.

### F2 ÔÇö Security sign-off decision

- Priority: P0
- Risk addressed: Security claims being treated as approved without accountable review.
- Proposed change: Owner reviews evidence and explicitly marks each remediation as proposed, technically verified or approved.
- Responsible role: Project owner/security reviewer.
- Dependencies: F1 and all required evidence.
- Acceptance criteria: Signed/recorded decision with remaining risks and expiry/review date.
- Test procedure: Evidence completeness checklist.
- Rollback/recovery: Reopen any item if evidence expires or behavior changes.
- Required approval: Explicit project-owner approval; no approval is implied by this plan.

## Approval classification

- **Proposed remediation:** Everything in this document is currently proposed.
- **Technically verified remediation:** None established by this document; future evidence must be attached to the relevant item.
- **Project-owner approved remediation:** None recorded.
- **Lecturer/PI approval:** Research documents state lecturer approval is pending. Whether lecturer/PI approval is required for individual software-security fixes requires owner clarification; it must not be assumed either way.

## Immediate owner decisions required

1. Confirm the authoritative local checkout and whether it should be connected to the GitHub repository.
2. Approve or reject an isolated, secret-safe Git history assessment.
3. Approve a backup destination and database backup/restore verification procedure if databases appear later.
4. Approve the target secure credential-storage mechanism.
5. Approve the authorization-ticket and Socket.IO security design.
6. Approve the scope and environment for Windows/Electron security testing.
7. Clarify whether lecturer/PI approval is required for software hardening, separate from research approval.

## Plan conclusion

Nexora has documented security controls and historical engineering evidence, but remediation is not complete, verified or approved. This plan is an ordered proposal only. Implementation must wait for explicit project-owner approval of the relevant stage and operation.
