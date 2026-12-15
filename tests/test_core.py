import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from runloom.adapters import adapter
from runloom.api import app_for, report
from runloom.monitor import monitor
from runloom.policy import Policy, analyze, policy
from runloom.store import Store, home


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("RUNLOOM_HOME", str(tmp_path / "state"))
    root = tmp_path / "repo"
    root.mkdir()
    monkeypatch.chdir(root)
    s = Store(Policy())
    yield s
    s.db.close()


@pytest.mark.parametrize(
    "exe,label",
    [
        ("codex.exe", "Codex"),
        ("claude", "Claude Code"),
        ("gemini", "Gemini CLI"),
        ("python", "Terminal"),
    ],
)
def test_adapter(exe, label):
    assert adapter(exe) == label


@pytest.mark.parametrize(
    "kind,text,title",
    [
        ("Command", "npm install", "Dependency install"),
        ("Command", "rm -rf example", "Destructive command"),
        ("Command", "cat .env", "Sensitive path"),
        ("Modified", "authorized_keys", "Authentication change"),
        ("Created", ".bashrc", "Startup change"),
        ("Connection", "192.0.2.4:443", "Destination match"),
        ("Modified", "@external/0/test", "Outside policy"),
        ("Command", "git status", None),
        ("Modified", "src/app.ts", None),
    ],
)
def test_rules(kind, text, title):
    a = analyze(Policy(destinations=["192.0.2.*"]), kind, text)
    assert (a[0]["title"] if a else None) == title


def test_real(store):
    Path("old").touch()
    Path("sample.toml").write_text("a=1\n")
    marker = "sk-" + "a" * 28
    script = """import sys,subprocess,pathlib,time
p=pathlib.Path
p('old').unlink()
p('sample.toml').write_text('a=2\\n')
p('.env').write_text('TOKEN='+sys.argv[1])
subprocess.run([sys.executable,'-c','import time;time.sleep(1)'])
"""
    assert monitor(store, [sys.executable, "-c", script, marker], Path.cwd(), []) == 0
    rows = store.read(store.id)
    assert any(x["parent"] for x in rows)
    assert any(x["source"] == "Watcher" for x in rows)
    assert any("@@" in x["detail"] for x in rows)
    assert {x["kind"] for x in rows if x["source"] == "Snapshot"} == {
        "Created",
        "Deleted",
        "Modified",
    }
    assert any(x["risk"] == "Critical" for x in rows)
    for f in ["json", "md", "html"]:
        assert marker not in report(store.sessions()[0], rows, f)
    for path in home().glob("events.db*"):
        assert marker.encode() not in path.read_bytes()
    assert store.db.execute("pragma integrity_check").fetchone()[0] == "ok"


def test_api(store):
    store.start("Terminal")
    store.add("Created", "<script>alert(1)</script>", "Watcher")
    store.end(0)
    c = TestClient(app_for(store.p, "abc", 8765), base_url="http://127.0.0.1:8765")
    assert c.get("/api/data").status_code == 403
    c.headers["Authorization"] = "Bearer abc"
    assert (
        c.get("/api/data", headers={"Origin": "https://example.org"}).status_code == 403
    )
    assert c.get("/api/data", headers={"Host": "evil.example"}).status_code == 400
    assert c.get("/api/data", params={"sid": "' OR 1=1"}).json()["events"] == []
    assert c.get("/api/data").json()["events"][1]["kind"] == "Created"
    assert "<script>" not in c.get("/api/report/" + store.id + "/html").text
    assert c.get("/../policy.yaml").status_code == 404


def test_retention(store):
    store.start("Terminal", 1)
    store.end(0, 2)
    reopened = Store(store.p)
    assert not reopened.sessions() and not reopened.read(store.id)
    reopened.db.close()


def test_bad_policy(store):
    path = home() / "policy.yaml"
    path.write_text("threshold: unknown")
    with pytest.raises(ValueError):
        policy(path)
    with pytest.raises(ValueError):
        monitor(store, ["nonexistent-executable-31892"], Path.cwd(), [])
    assert not store.sessions()


def test_safe_scan(store):
    from runloom.files import snapshot

    Path("large").write_bytes(b"x" * (2**21 + 1))
    if os.name != "nt":
        Path("link").symlink_to(home() / "events.db")
    assert snapshot(Path.cwd()) == ({}, 1)


def test_external_and_peer(store, tmp_path):
    import socket

    external = tmp_path / "shared"
    external.mkdir()
    store.p.destinations = ["127.0.0.1:*"]
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        script = """import pathlib,socket,time,sys
s=socket.create_connection(('127.0.0.1',int(sys.argv[1])))
pathlib.Path('../shared/file').touch()
time.sleep(1)
"""
        assert (
            monitor(
                store,
                [sys.executable, "-c", script, str(server.getsockname()[1])],
                Path.cwd(),
                [external],
            )
            == 0
        )
    rows = store.read(store.id)
    titles = {a["title"] for e in rows for a in e["alerts"]}
    assert "Outside policy" in titles
    if sys.platform == "linux":
        assert "Destination match" in titles


def test_websocket_denied(store):
    from starlette.websockets import WebSocketDisconnect

    client = TestClient(app_for(store.p, "abc", 8765), base_url="http://127.0.0.1:8765")
    for origin, token in [
        ("https://example.org", "abc"),
        ("http://127.0.0.1:8765", "wrong"),
    ]:
        with (
            pytest.raises(WebSocketDisconnect),
            client.websocket_connect(
                "ws://127.0.0.1:8765/live",
                headers={"origin": origin},
                subprotocols=["runloom." + token],
            ),
        ):
            pytest.fail("Unauthorized connection")
