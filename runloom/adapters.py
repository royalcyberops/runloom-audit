import os
import shutil
import subprocess
from pathlib import Path

agents = {"codex": "Codex", "claude": "Claude Code", "gemini": "Gemini CLI"}


def adapter(exe):
    return agents.get(Path(exe).stem.lower(), "Terminal")


def resolve(args):
    exe = shutil.which(args[0])
    if not exe:
        raise ValueError("Executable unavailable on PATH")
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        raise ValueError(
            "Use a native executable or node.exe with the trusted CLI JS entry point. Batch files require a shell."
        )
    return [str(Path(exe).absolute()), *args[1:]]


def launch(args):
    return subprocess.Popen(args, shell=False)
