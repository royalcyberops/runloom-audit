# Validation record

Local release candidate, Linux x86-64, Python 3.12.14, Node 24.22.3, system Chromium. All browser fixtures were isolated. No public services were started.

| Check | Observed result |
|---|---|
| Python | 20 pytest cases passed. One Starlette test-client httpx deprecation warning. |
| Frontend | TypeScript and Vite build passed. Two Vitest cases passed. Main JS bundle exceeds Vite's 500 kB warning threshold. |
| Installation | Built a wheel, installed into a fresh venv and ran init, doctor, scan, monitor, sessions and report across test environments. |
| Recording | Real Python parent/child, loopback TCP peer, edits, creation, deletion and explicit external directory observed. Test verified Git-style hunk coordinates. |
| Agent | Local Codex CLI 0.172.0-alpha.2 version command returned 0. No authenticated agent task. Claude and Gemini tested only by executable-name mapping. |
| Browser | Playwright saw a real .env event while the child was still running, then inspected a synthetic credential indicator, navigated replay and downloaded JSON. No horizontal body overflow at 360, 390, 768, 1024 and 1440 px. Visually reviewed desktop and phone captures. |
| Storage | SQLite integrity check passed. Tested restart and retention, a missing executable and invalid policy. No power-loss or sustained load testing. |
| Security | Checked unauthorized HTTP and WebSocket requests, foreign origin/host, SQL parameter handling, HTML escaping and static path isolation. A known canary stayed out of database files and all three exports. Benign git status and ordinary source edits were negative fixtures. No statistical accuracy claims. |
| Dependencies | npm audit and pip-audit against the resolved runtime packages returned no known advisories during testing. This is a point-in-time result. |
| Container | Built Linux image offline with downloaded wheels, ran doctor and a monitored Python command without networking. |
| Platforms | [Hosted CI](https://github.com/royalcyberops/runloom-audit/actions/runs/49483627819) passed on Windows, macOS and Ubuntu for v0.1.0. Browser CI runs on Linux only. Manual Windows and macOS testing remains open. |

## Resource smoke test

Run `python tests/measure.py` with the installed command on PATH and port 18646 free. A 100-file fixture with a sleeping Python child and a separate idle dashboard were measured one at a time. After one second of warm-up, psutil sampled recorder RSS every 100 ms for four seconds and calculated process CPU across that interval.

| Process | Highest sampled RSS | CPU |
|---|---:|---:|
| Monitor | 29.9 MiB | 0.5% |
| Dashboard API without browser clients | 43.2 MiB | 0.5% |

One Linux run. Excludes the child, browser, startup and final scan. These numbers cannot predict performance on a Windows laptop or busy monorepo. Repeat on target hardware and benchmark high file churn before general release.

The [overview](overview.png), [replay](replay.png) and [animation](replay.gif) were captured from the running production frontend using the labelled demo. They contain synthetic activity.
