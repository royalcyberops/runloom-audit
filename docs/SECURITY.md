# Threat model and local assessment

## Trust boundary

Use only on authorized workspaces. Runloom is a review aid. It cannot contain a hostile executable or protect data from another process running as you. Use OS isolation for untrusted code. Trust the installed recorder, interpreter, PATH, selected executable, browser, home directory, Git binary and policy. Do not run elevated. Do not put writable project directories on PATH. The agent inherits normal environment and terminal access.

| Threat | Control exercised or reviewed | Residual risk |
|---|---|---|
| Untrusted browser site | Loopback IPv4, host allowlist, no CORS grant, random bearer token, WebSocket origin and subprotocol check | Same-user processes, extensions and terminal logs can expose the URL. Restart to rotate. |
| Malicious filename | React text rendering, escaped HTML, indented Markdown, no raw file-serving API | Paths and IPs may identify projects or people. Review exports. |
| SQL or path manipulation | Bound parameters, explicit report formats, static asset root, no remote filesystem arguments | Store and configuration must remain private. |
| Credential disclosure | Command allowlist for displayed arguments, minimized filenames, pattern redaction before persistence and repeated on report evidence | Unknown formats and secrets embedded in names can escape filtering. No redaction guarantee. |
| Untrusted execution | Explicit local argv, no shell, Windows batch refusal, Git over opaque lines with external drivers disabled | Users can intentionally launch dangerous programs. PATH must be trusted. |
| Symlink or filesystem races | Snapshot skips symlinks and reparse points, skips nonregular files and limits reads | Concurrent replacement between check and open, hard links and watcher behavior remain risks. Avoid hostile workspaces. |
| Resource exhaustion | Bounded handoff queue, snapshot limits, capped UI window | Watchdog's internal queues, full exports, session count and database growth can still exhaust resources. |

## Data handling

The scanner processes file bytes and process arguments transiently in local memory for matching. No prompt collection, keylogging, environment dumping, content archive, packet capture or telemetry. No agent credentials are required by the recorder. Git may temporarily write salted Python line identifiers to private disk. No content lines are exported. Paths and executable names are cleaned and shortened. Raw terminal output remains in the user's terminal. Policies must contain patterns only, never secret values. The authenticated UI displays policy patterns.

Protect ~/.runloom or RUNLOOM_HOME with per-user permissions and device encryption. SQLite and reports have no application-level encryption or tamper protection. CLI retention deletes expired closed sessions logically on store open. WAL, backups and exported reports may persist. Interrupted open sessions can remain indefinitely. With all recorders stopped, archive or remove the state directory yourself if needed. Never share the private dashboard URL. No remote binding or public tunnelling is supported.

## Coverage limits

- File reads are not audited. A sensitive path in argv is an indicator. A credential match on a changed file can predate the edit.
- Snapshot coverage is limited to 20,000 ordinary files of at most 2 MiB per pass. The scanner excludes .venv, node_modules, Python caches and most Git internals. Large, unreadable and over-limit entries may make a change look like an addition or deletion. Check Gap rows. Exclusions and all races cannot be counted.
- Line detail requires two nonempty text samples under 32 KiB and 1,000 newline characters, subject to a shared approximate 250,000-line budget. Ranges are truncated. No patch or rollback is available.
- Directory renames and rapid create/delete cycles may be incomplete. External watch roots have live events only. File activity may belong to an editor or another process.
- Sampling misses short-lived children, in-process tools, shell builtins, detached work, restricted sockets and remote execution. Peer metadata cannot prove direction or data transfer. No permissions enforcement, prompt-injection detection or intent classification.
- The newest 2,000 events define dashboard totals. Reports cover stored events. “Open” means no recorded end. A killed wrapper can leave stale sessions. No forensic completeness guarantee.

The checks in [validation](VALIDATION.md) are scoped regression tests and a source review. An independent audit, adversarial filesystem testing and platform-specific ACL review remain outstanding.
