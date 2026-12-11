# NEXORA Database Backup Manifest Proposal

**Status:** PROPOSED ÔÇö planning only; no backup operation has been performed.  
**Approved destination:** `C:\Users\Ahamed Haneef\Documents\NEXORA_SECURE_BACKUPS`  
**Authorization state:** Destination approved; backup execution, restore, integrity query, migration, and database modification are **NOT AUTHORIZED** in this stage.

## 1. Source manifest

The following files were observed in the authoritative project during the Phase 1.8.1 read-only assessment. Hashing reads bytes only and does not open SQLite.

| Source file | Size | Last modified | SHA-256 |
|---|---:|---|---|
| `C:\Users\Ahamed Haneef\Desktop\IT-Project--main\IT-Project--main\backend\nexora_knowledge.db` | 20,480 bytes | 2026-12-10 22:38:12.4454471 +05:30 | `DEDF8D51CD8D700EEA637FAB99380834B10B175946E5372BC0D5DFDB87A8C0F3` |
| `C:\Users\Ahamed Haneef\Desktop\IT-Project--main\IT-Project--main\backend\nexora_memory.db` | 12,288 bytes | 2026-12-10 22:38:10.7278233 +05:30 | `11E8F5DE57C32717B39B333FE2F08E51B14061D33B9410CC29BF4878D77EE600` |

No other `.db`, `.sqlite`, or `.sqlite3` files, and no matching WAL/SHM/journal sidecars, were found during that assessment. This must be rechecked immediately before an authorized backup.

## 2. Proposed destination layout

Use a timestamped subdirectory under the approved destination, for example:

`C:\Users\Ahamed Haneef\Documents\NEXORA_SECURE_BACKUPS\NEXORA_DB_BACKUP_<timestamp>\`

Proposed contents:

- `backend\nexora_knowledge.db`
- `backend\nexora_memory.db`
- Any sidecar files present in the same consistent snapshot, retaining exact names and relative paths.
- `BACKUP_MANIFEST.txt` containing paths, sizes, timestamps, hashes, method, operator, and verification result ÔÇö no records.

The destination must not be web-served, source-controlled, shared publicly, or included in a frontend/build artifact.

## 3. Pre-backup safety gate

Before execution, the owner/operator must:

1. Confirm separate explicit backup authorization.
2. Stop NEXORA, Electron, backend, workers, schedulers, and any other process that can write these files.
3. Confirm no writer remains and record the check without opening database contents.
4. Re-scan for all database files and sidecars.
5. Record fresh source metadata and hashes.
6. Confirm the destination has sufficient space and correct access control.
7. Ensure no backup directory with the same timestamp is being reused.

## 4. Sidecar-handling procedure

**PROPOSED:** If a database has active `-wal`, `-shm`, or rollback-journal files, do not copy only the main `.db` file. Use an owner-approved SQLite-consistent backup method while all writers are stopped, or preserve the complete snapshot file set exactly as produced by that method. Never mix sidecars from different timestamps.

If no sidecars are present at the stopped-process re-scan, record their absence in the manifest. Sidecar absence is not a database-integrity assertion.

## 5. Access controls

**PROPOSED:**

- Restrict the destination and timestamped backup directory to the project ownerÔÇÖs Windows account and approved administrators only.
- Disable inherited broad sharing if the ownerÔÇÖs Windows policy permits.
- Do not grant access to browser/web-server accounts, unrelated local users, or source-control tooling.
- Keep the manifest free of records and secrets.
- Record who performed the backup and who verified it.

Exact ACL changes are not proposed for execution until the owner approves the destinationÔÇÖs Windows access policy.

## 6. Verification plan

After an authorized backup:

1. Record backup file sizes and SHA-256 hashes.
2. Compare hashes with source files when the method is intended to be byte-identical.
3. If a consistent-backup method changes the byte representation, record the method and use the owner-approved copy-only verification method instead of assuming hash equality.
4. Confirm both expected database paths and all captured sidecars exist in the destination.
5. Confirm original source filesÔÇÖ metadata and hashes did not change during the operation.
6. Store the final manifest outside the database files and do not include record samples.

## 7. Disposable restore plan

**PROPOSED and not authorized yet:** restore only into a new disposable workspace outside the production project and outside the approved backup rootÔÇÖs source files. Never restore over the originals during the first test. Use only an approved read-only integrity/recovery check on the copy; do not expose rows. Record result, hashes, tool version, and error class. Production restoration requires a separate approval and a current-state recovery point.

## 8. Explicitly not performed

- No destination directory was created.
- No database was copied, opened, queried, validated, restored, migrated, renamed, deleted, or modified.
- No ACL was changed.
- No backup claim is made.
