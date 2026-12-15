"""Small reproducible smoke measurement. Run with runloom on PATH."""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "repo"
    root.mkdir()
    for i in range(100):
        (root / f"{i}.txt").write_text("example\n" * 128)
    env = dict(os.environ, RUNLOOM_HOME=str(Path(tmp) / "state"))
    for args in [
        ["monitor", "--", sys.executable, "-c", "import time;time.sleep(6)"],
        ["dashboard", "--port", "18646"],
    ]:
        with subprocess.Popen(
            ["runloom", *args], env=env, cwd=root, stdout=subprocess.DEVNULL
        ) as child:
            proc = psutil.Process(child.pid)
            peak = 0
            time.sleep(1)
            proc.cpu_percent()
            for i in range(40):
                peak = max(peak, proc.memory_info().rss)
                time.sleep(0.1)
            print(args[0], round(peak / 1048576, 1), "MiB", proc.cpu_percent(), "% CPU")
            if args[0] == "dashboard":
                child.terminate()
            child.wait(timeout=8)
