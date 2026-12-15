"""Standalone end-to-end test. Run after installing the wheel."""

import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "repo"
    root.mkdir()
    env = dict(os.environ, RUNLOOM_HOME=str(Path(tmp) / "state"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(
        ["runloom", "dashboard", "--port", str(port)],
        env=env,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        url = server.stdout.readline().split()[-1]
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            page = b.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            expect(page.get_by_text("Connected", exact=True)).to_be_visible()
            expect(page.get_by_text("Record your first session")).to_be_visible()
            script = "from pathlib import Path;import time;Path('.env').write_text('TOKEN=example');time.sleep(3)"
            child = subprocess.Popen(
                ["runloom", "monitor", "--", sys.executable, "-c", script],
                cwd=root,
                env=env,
            )
            expect(page.get_by_text(".env", exact=True).first).to_be_visible(
                timeout=2700
            )
            assert child.poll() is None
            assert child.wait(timeout=10) == 0
            expect(page.get_by_text("Finished", exact=False)).to_be_visible()
            page.get_by_text("Security Findings", exact=True).first.click()
            expect(page.get_by_text("Critical · Credential indicator")).to_be_visible()
            page.get_by_text("Live Activity", exact=True).first.click()
            page.get_by_label("Next").click()
            page.get_by_placeholder("Search events").fill(".env")
            expect(page.locator(".row").first).to_contain_text(".env")
            page.get_by_text("Reports", exact=True).first.click()
            with page.expect_download() as download:
                page.get_by_text("JSON", exact=True).click()
            assert "TOKEN=example" not in download.value.path().read_text()
            for width in [360, 390, 768, 1024, 1440]:
                page.set_viewport_size({"width": width, "height": 840})
                page.reload()
                expect(
                    page.get_by_text("Session activity", exact=False)
                ).to_be_visible()
                page.wait_for_timeout(300)
                assert page.evaluate("document.body.scrollWidth") <= width, width
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
print("Browser checks passed")
