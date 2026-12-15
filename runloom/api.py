import asyncio
import html
import json
import secrets
import time
from pathlib import Path

import psutil
from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.websockets import WebSocketDisconnect

from .policy import clean, levels
from .store import Store


def report(session, events, fmt):
    events = [
        {**e, "value": clean(e["value"]), "detail": clean(e["detail"])} for e in events
    ]
    if fmt == "json":
        return json.dumps({"session": session, "events": events}, indent=2)
    lines = [
        f"Runloom Audit • {session['agent']} / {session['id']}",
        f"Start {session['start']} UTC epoch | Exit {session['exit']} | {len(events)} events | {sum(len(e['alerts']) for e in events)} findings",
        "Watcher activity is unattributed. Findings are indicators only. Snapshot rows show net changes.",
        "",
    ]
    for e in events:
        lines.append(
            f"{e['time']:.3f} [{e['risk']}] {e['source']} / {e['kind']} {e['value']} {e['detail']} PID {e['pid'] or '-'}"
        )
        for a in e["alerts"]:
            lines.extend(["  " + a[k] for k in ("title", "why", "fix", "limit")])
    body = "\n".join(lines)
    if fmt == "html":
        return (
            '<!doctype html><meta charset=utf-8><title>Runloom Audit</title><pre style="white-space:pre-wrap">'
            + html.escape(body)
            + "</pre>"
        )
    return "# Runloom Audit\n\n" + "\n".join(
        "    " + line for line in body.splitlines()
    )


def app_for(p, key, port):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
    origin = f"http://127.0.0.1:{port}"
    process = psutil.Process()
    sampled = [time.monotonic(), 0.0]
    process.cpu_percent()

    def cpu():
        if time.monotonic() - sampled[0] >= 1:
            sampled[:] = [time.monotonic(), process.cpu_percent()]
        return sampled[1]

    def auth(request: Request):
        if request.headers.get(
            "origin", origin
        ) != origin or not secrets.compare_digest(
            request.headers.get("authorization", "").encode(),
            ("Bearer " + key).encode(),
        ):
            raise HTTPException(403)

    @app.middleware("http")
    async def secure(request, call_next):
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:"
                + str(port)
                + "; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
            }
        )
        return response

    @app.get("/api/data", dependencies=[Depends(auth)])
    def data(sid: str = ""):
        s = Store(p)
        try:
            sessions = s.sessions()
            rows = s.read(sid or (sessions[0]["id"] if sessions else ""), 2001)
            return {
                "sessions": sessions,
                "events": rows[-2000:],
                "truncated": len(rows) > 2000,
                "policy": p.model_dump(),
                "levels": levels,
                "memory": round(process.memory_info().rss / 1048576, 1),
                "cpu": cpu(),
            }
        finally:
            s.db.close()

    @app.get("/api/report/{sid}/{fmt}", dependencies=[Depends(auth)])
    def download(sid: str, fmt: str):
        s = Store(p)
        try:
            match = next((x for x in s.sessions() if x["id"] == sid), None)
            if not match or fmt not in ("json", "md", "html"):
                raise HTTPException(404)
            return Response(
                report(match, s.read(sid), fmt),
                media_type="application/octet-stream",
                headers={
                    "Content-Disposition": f'attachment; filename="runloom-{sid}.{fmt}"'
                },
            )
        finally:
            s.db.close()

    @app.websocket("/live")
    async def live(ws: WebSocket):
        if (
            ws.headers.get("origin") != origin
            or "runloom." + key not in ws.scope["subprotocols"]
        ):
            await ws.close()
            return
        await ws.accept(subprotocol="runloom." + key)
        s = Store(p)
        try:
            last = None
            while True:
                version = s.db.execute("pragma data_version").fetchone()
                if last != version:
                    await ws.send_text("refresh")
                    last = version
                try:
                    await asyncio.wait_for(ws.receive_text(), timeout=0.7)
                except TimeoutError:
                    pass
        except WebSocketDisconnect:
            return
        finally:
            s.db.close()

    app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
    return app
