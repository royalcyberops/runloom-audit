import argparse
import secrets
import shutil
import sqlite3
import sys
import time
from pathlib import Path

import yaml

from .files import compare, snapshot
from .monitor import monitor
from .policy import Policy, policy
from .store import Store, home


def demo(s):
    t = time.time() - 482
    s.start("Codex · Synthetic", t)
    rows = [
        ("Process", "codex", "Wrapper", 4120, None),
        ("Command", "codex", "Process", 4120, None),
        ("Process", "node", "Process", 4182, 4120),
        ("Command", "npm install", "Process", 4182, None),
        ("Modified", "package-lock.json", "Watcher", None, None),
        ("Created", "src/auth/provider.ts", "Watcher", None, None),
        ("Process", "git", "Process", 4301, 4120),
        ("Command", "git status", "Process", 4301, None),
        ("Modified", ".github/workflows/test.yml", "Watcher", None, None),
        ("Modified", "src/auth/session.ts", "Watcher", None, None),
        ("Command", "chmod", "Process", 4120, None),
        ("Connection", "192.0.2.10:443", "Socket", 4182, None),
        ("Created", "tests/session.test.ts", "Watcher", None, None),
        ("Modified", ".env.local", "Watcher", None, None),
        ("Command", "npm test", "Process", 4182, None),
        ("Modified", "package-lock.json", "Snapshot", None, None),
        ("Created", "src/auth/provider.ts", "Snapshot", None, None),
        ("Created", "tests/session.test.ts", "Snapshot", None, None),
        ("Modified", "src/auth/session.ts", "Snapshot", None, None),
        ("Modified", ".github/workflows/test.yml", "Snapshot", None, None),
        ("Modified", ".env.local", "Snapshot", None, None),
    ]
    for i, row in enumerate(rows):
        s.add(
            *row,
            when=t + 12 + i * 22,
            detail="@@ -12,3 +12,8 @@"
            if row[0] == "Modified" and row[2] == "Snapshot"
            else "",
            credential=i == 20,
        )
    s.end(0, t + 479)


def run():
    parser = argparse.ArgumentParser(prog="runloom")
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ["demo", "init", "sessions", "doctor"]:
        sub.add_parser(name)
    m = sub.add_parser("monitor")
    m.add_argument("--watch", action="append", type=Path, default=[])
    m.add_argument("args", nargs=argparse.REMAINDER)
    sub.add_parser("scan").add_argument(
        "root", nargs="?", type=Path, default=Path.cwd()
    )
    d = sub.add_parser("dashboard")
    d.add_argument("--port", type=int, default=8765, choices=None)
    r = sub.add_parser("report")
    r.add_argument("id", nargs="?")
    r.add_argument("--format", choices=["json", "html", "md"], default="md")
    a = parser.parse_args()
    path = home() / "policy.yaml"
    if a.action == "init":
        if not path.exists():
            with path.open("x", encoding="utf8") as f:
                yaml.safe_dump(Policy().model_dump(), f, sort_keys=False)
        print(path)
        return
    p = policy(path)
    if a.action == "dashboard":
        import uvicorn

        from .api import app_for

        if not 1024 <= a.port <= 65535:
            raise ValueError("Invalid port")
        key = secrets.token_hex(32)
        print(f"Private dashboard  http://127.0.0.1:{a.port}/#{key}", flush=True)
        uvicorn.run(
            app_for(p, key, a.port),
            host="127.0.0.1",
            port=a.port,
            access_log=False,
            proxy_headers=False,
        )
        return
    s = Store(p)
    if a.action == "doctor":
        print(
            "SQLite",
            sqlite3.sqlite_version,
            s.db.execute("pragma quick_check").fetchone()[0],
            path,
        )
        for name in ["codex", "claude", "gemini", "git"]:
            print(name, shutil.which(name) or "unavailable")
        return
    if a.action == "monitor":
        args = a.args[1:] if a.args[:1] == ["--"] else a.args
        if not args:
            parser.error("Provide -- executable [args]")
        if any(not x.is_dir() for x in a.watch):
            parser.error("Watch directory missing")
        print(
            "Recording workspace changes and launched process metadata locally. Arguments minimized.",
            flush=True,
        )
        code = monitor(s, args, Path.cwd(), [x.resolve() for x in a.watch])
    elif a.action == "demo":
        demo(s)
        code = 0
    elif a.action == "scan":
        if not a.root.is_dir():
            parser.error("Workspace missing")
        if a.root.resolve().is_relative_to(home()):
            parser.error("Choose a workspace outside the state directory")
        result, lost = snapshot(a.root.resolve())
        s.start("Inventory")
        compare(s, {}, result, True)
        if lost:
            s.add("Gap", str(lost) + " skipped", "Collector")
        s.end(0)
        code = 0
    elif a.action == "sessions":
        for x in s.sessions():
            print(x["id"], x["agent"], time.ctime(x["start"]), x["exit"])
        return
    else:
        from .api import report

        session = next((x for x in s.sessions() if not a.id or x["id"] == a.id), None)
        if not session:
            parser.error("No matching session")
        print(report(session, s.read(session["id"]), a.format))
        return
    events = s.read(s.id)
    print(s.id, len(events), "events")
    for e in events:
        if e["warn"] and e["alerts"]:
            print(e["risk"], e["value"], ", ".join(x["title"] for x in e["alerts"]))
    return code


def main():
    try:
        return run()
    except (OSError, sqlite3.Error, ValueError, yaml.YAMLError) as e:
        print(
            "Runloom error:",
            type(e).__name__,
            "Check policy, permissions and executable with runloom doctor.",
            file=sys.stderr,
        )
        return 2
    except KeyboardInterrupt:
        return 130
