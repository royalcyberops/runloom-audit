# From launch to replay

```mermaid
flowchart LR
 CLI --> Adapter --> Child
 Child -->|process tree| Psutil
 Workspace --> Watchdog
 Workspace --> Snapshots
 Psutil --> Normalize
 Watchdog --> Normalize
 Snapshots --> Normalize
 YAML --> Rules
 Normalize --> Rules --> Minimize --> SQLite
 SQLite --> FastAPI -->|REST and WebSocket| React
 SQLite --> Reports
```

The caller explicitly starts recording. The wrapper takes a SHA-256 baseline, starts Watchdog, launches the requested executable with inherited terminal I/O and polls the root and descendants roughly every 200 ms. Process identity uses psutil process objects. Remote endpoints are deduplicated per process. Changes are queued and identical event type/path pairs coalesce during each drain. SQLite event numbers give ingestion order. Wall times describe recording time, which can lag OS activity. Closing the root ends observation even if descendants survive.

The second snapshot compares hashes and mode bits. Small text files also get zero-context hunk coordinates. Git diff --no-index runs in a private temporary directory over opaque per-process line identifiers for up to 30 eligible edits. It receives no original lines. SequenceMatcher supplies a fallback. The result describes session changes independently of existing uncommitted edits. No checkout scripts or Git hooks are required.

Events include a source, type, time, minimized evidence, optional PID and parent, findings and maximum severity. A Watcher or Snapshot row is an observed path event with unknown actor. Process and Socket rows are samples. Alerts are inferences. A package-manager invocation cannot establish which versions were ultimately installed. Repeated watcher and snapshot observations may flag the same underlying change.

The UI requests the latest 2,000 rows for the selected session, listens for SQLite data-version changes over WebSocket and refreshes periodically. Reports read the full session. SQLite WAL supports concurrent readers and writers. Each event is committed separately. The dashboard has no execution endpoints.

## Extension points

- Add executable stems in adapters.py and test platform-specific resolution. Preserve argv boundaries.
- Add rule metadata and predicates in policy.py. Test a positive and a near miss. Never send raw arguments into a display field.
- Add collectors through Store.add with explicit source labels. Keep event metadata compatible with web/src/model.ts and add an end-to-end fixture.
