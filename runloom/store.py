import json
import os
import sqlite3
import time
import uuid
from pathlib import Path

from .policy import analyze, clean, levels


def home():
    root = Path(os.getenv("RUNLOOM_HOME", Path.home() / ".runloom")).resolve()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    return root


class Store:
    def __init__(self, p):
        self.p = p
        self.db = sqlite3.connect(home() / "events.db", timeout=10)
        self.db.executescript("""pragma journal_mode=WAL;
  pragma foreign_keys=ON;
  create table if not exists sessions(id text primary key,agent text,start real,end real,exit integer);
  create table if not exists events(n integer primary key,sid text references sessions(id) on delete cascade,data text);
  create index if not exists by_session on events(sid,n);""")
        with self.db:
            self.db.execute(
                "delete from sessions where end < ?",
                (time.time() - 86400 * p.retention_days,),
            )

    def start(self, agent, when=None):
        self.id = uuid.uuid4().hex[:12]
        with self.db:
            self.db.execute(
                "insert into sessions values(?,?,?,null,null)",
                (self.id, agent, when or time.time()),
            )
        self.add("Started", agent, "Wrapper", when=when)

    def add(
        self,
        kind,
        value,
        source,
        pid=None,
        parent=None,
        display=None,
        credential=False,
        mode=False,
        when=None,
        detail="",
    ):
        alerts = analyze(self.p, kind, value, credential, mode)
        risk = max(["Informational"] + [a["risk"] for a in alerts], key=levels.index)
        data = {
            "kind": kind,
            "value": clean(display if display is not None else value),
            "source": source,
            "pid": pid,
            "parent": parent,
            "time": when or time.time(),
            "detail": clean(detail),
            "risk": risk,
            "alerts": alerts,
            "warn": levels.index(risk) >= levels.index(self.p.threshold),
        }
        with self.db:
            self.db.execute(
                "insert into events(sid,data) values(?,?)", (self.id, json.dumps(data))
            )

    def end(self, code, when=None):
        self.add("Ended", f"Exit {code}", "Wrapper", when=when)
        with self.db:
            self.db.execute(
                "update sessions set end=?,exit=? where id=?",
                (when or time.time(), code, self.id),
            )

    def sessions(self):
        return [
            {"id": i, "agent": a, "start": s, "end": e, "exit": c}
            for i, a, s, e, c in self.db.execute(
                "select * from sessions order by start desc"
            )
        ]

    def read(self, sid, limit=-1):
        return [
            dict(n=n, **json.loads(d))
            for n, d in self.db.execute(
                "select n,data from events where sid=? order by n desc limit ?",
                (sid, limit),
            )
        ][::-1]
