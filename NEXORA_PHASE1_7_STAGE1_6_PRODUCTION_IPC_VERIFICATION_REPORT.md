# NEXORA Phase 1.7 Stage 1.6 ÔÇö Production-Compatible IPC Verification Report

Date: 2026-12-10  
Authoritative project: `C:\Users\Ahamed Haneef\Desktop\IT-Project--main\IT-Project--main`  
Temporary test copy: `C:\Users\Ahamed Haneef\Documents\ChatGPT\New project\NEXORA_STAGE1_6_PRODUCTION_COPY`

## Final recommendation

**Stage 1 acceptance: PARTIALLY VERIFIED ÔÇö do not fully accept.**

A temporary copy containing the production `electron/main.js`, `electron/preload.js`, built frontend, and package metadata was launched outside the authoritative project. The actual copied production IPC handler executed. Main-frame and unexpected-window behavior were tested with native `BrowserWindow` state evidence.

The production preload was not available in the child frame (`bridge-missing`), so no child-frame IPC request could be generated without modifying production configuration or source. That production-runtime case remains untested.

No production source, backup archive, database, credential, dependency, package manifest, Git history, or Windows setting was modified.

## 1. Exact test method

1. Read the required Stage 1 through Stage 1.5 reports.
2. Read `electron/main.js` and `electron/preload.js` from the authoritative project without editing them.
3. Created a separate temporary copy containing only production Electron files, built `dist`, and copied package metadata.
4. Did not copy the production backend directory or either SQLite database.
5. Added only temporary test files outside production: a wrapper entry, child-frame page, forged preload, forged page, and probe script.
6. Reused the existing Electron executable; no dependency installation or upgrade occurred.
7. Started the copied app with an isolated profile and a local health stub on `127.0.0.1:8000`.
8. Used localhost DevTools and Node inspector connections to evaluate the copied production renderer and copied production main process.
9. Stopped the temporary app and health processes after the test.

## 2. Production files inspected

Read-only inspection confirmed that production `electron/main.js` validates `event.sender`, validates `event.senderFrame` against the main frame when present, rejects non-zero arguments, and registers four fixed window channels. Production `electron/preload.js` uses `contextBridge` and exposes only `window.nexora.windowControls.minimize`, `maximize`, `show`, and `close`.

## 3. Whether the actual production handler executed

**Status: VERIFIED for the temporary production copy; NOT the authoritative checkout runtime.**

The copied app loaded the unchanged production `electron/main.js`. The probe recorded `productionHandlerExecuted: true` and `productionSourceCopiedReadOnly: true`. This is not a claim that the authoritative production folder was launched or modified.

## 4. Structured runtime evidence

The production-copy probe exited with code `0` and returned these key results:

```json
{
  "renderer": {"nexora":["windowControls"],"controls":["minimize","maximize","show","close"],"requireType":"undefined","processType":"undefined"},
  "validMainRequest": true,
  "childFrameTitle": "bridge-missing",
  "childFrameNativeAfter": {"minimized":false,"maximized":false,"visible":true,"focused":true},
  "unexpectedWindowForge": {"before":{"minimized":false,"maximized":false,"visible":true,"focused":true},"after":{"minimized":false,"maximized":false,"visible":true,"focused":true}},
  "finalState": {"minimized":false,"maximized":false,"visible":true,"focused":true},
  "productionHandlerExecuted": true,
  "productionSourceCopiedReadOnly": true
}
```

## 5. Test results

### Main-frame IPC request

**Status: VERIFIED**

The actual copied production preload was evaluated in the copied production main frame. `window.nexora.windowControls.show()` was available and invoked. The request followed the valid main-frame path; `validMainRequest` was `true` and the native window remained visible and focused.

### Child-frame IPC request

**Status: NOT TESTED ÔÇö production bridge unavailable in child frame**

The controlled child frame reported `childFrameTitle: "bridge-missing"`. The production preload did not expose `window.nexora.windowControls` in that child frame, so the child frame could not generate an IPC request. No source or configuration change was made to force it to do so.

This confirms that the child-frame request path was not reachable through the current production bridge in this test configuration. It does not replace a runtime rejection test for an event that reaches the handler with a non-main `senderFrame`.

### Unexpected BrowserWindow sender

**Status: VERIFIED**

A separate hidden BrowserWindow in the temporary copy used a test-only preload to send the actual production channel names `window-minimize` and `window-maximize`. The copied production handler received the requests. The native state comparison was identical before and after: `minimized=false`, `maximized=false`, `visible=true`, `focused=true`; `stateUnchanged=true`.

### Invalid IPC arguments

**Status: PARTIALLY VERIFIED**

The forged window sent non-empty arguments with the actual production channel names and native state remained unchanged. Because the sender was also unauthorized, this cannot isolate the argument-count guard from the sender guard. The production source check for `args.length !== 0` remains verified read-only; a trusted-main-frame invalid-argument runtime path is not exposed by the production preload.

### Four exposed APIs and renderer isolation

**Status: VERIFIED**

The actual copied production renderer exposed exactly `minimize`, `maximize`, `show`, and `close` under `window.nexora.windowControls`. `require` and `process` were `undefined`.

## 6. Isolation and preservation evidence

| Check | Status | Evidence |
|---|---|---|
| Authoritative project preserved | VERIFIED | No production files were edited. |
| Production databases copied | VERIFIED false | Neither SQLite file was included in the temporary copy. |
| Production databases opened | VERIFIED false | No database API or file-content read was performed. |
| Production package manifest changed | VERIFIED false | Only a temporary-copy wrapper changed the copied package entry. |
| Production backup modified | VERIFIED false | Original archive was not changed. |
| Production app launched | VERIFIED false | Only the temporary copy was launched. |
| Temporary test processes cleaned up | VERIFIED | Test app and health-stub processes were stopped after probing. |

The copied app logged `Frontend loaded successfully!`. Its backend health was supplied by the local test stub; no production backend workflow was used. A copied-app attempt to start the configured Python backend logged a missing-interpreter message, which is a temporary-copy limitation and not a production source change.

## 7. SQLite preservation confirmation

No SQLite operation was performed. The known files remain outside the temporary copy:

| Relative path | Size | Last modified |
|---|---:|---|
| `backend\\nexora_knowledge.db` | 20,480 bytes | 2026-12-10 22:38:12.4454471 +05:30 |
| `backend\\nexora_memory.db` | 12,288 bytes | 2026-12-10 22:38:10.7278233 +05:30 |

Their contents, schema, integrity, and data classification remain unverified.

## 8. Limitations and remaining risks

- The authoritative production checkout itself was not launched in this stage; an unchanged temporary copy of its Electron boundary was used.
- The child frame could not access the production bridge, so a production handler event with an unexpected `senderFrame` was not generated.
- Trusted-main-frame invalid-argument behavior could not be isolated through the production preload.
- Visual design comparison remains untested because no trustworthy equivalent baseline screenshots exist.
- The two SQLite files may contain user or production data and were intentionally not opened.
- Backend authentication and Stage 2 work remain out of scope.

## 9. Final Stage 1 acceptance recommendation

**PARTIALLY VERIFIED ÔÇö do not fully accept Stage 1.**

The actual copied production handler has now been exercised for valid main-frame and unexpected-window requests with native-state evidence. The remaining child-frame and trusted-invalid-argument runtime cases are blocked by the production bridge design and the no-source-change restriction. No production remediation or Backend Authentication Stage 2 work was started.
