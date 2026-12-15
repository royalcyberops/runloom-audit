import difflib
import hashlib
import os
import queue
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

from watchdog.events import FileSystemEventHandler

from .policy import secret
from .store import home


def skip(path):
    return any(
        x in {".venv", "node_modules", "__pycache__", ".pytest_cache"}
        for x in path.parts
    ) or (
        ".git" in path.parts
        and path.parts[path.parts.index(".git") + 1 :][:1] != ("hooks",)
        and path.name != ".git"
    )


def link(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)


def snapshot(root):
    result = {}
    missed = []

    def error(e):
        missed.append("unreadable")

    budget = 250000
    for base, dirs, names in os.walk(root, onerror=error):
        folder = Path(base)
        for name in dirs.copy():
            path = folder / name
            try:
                if skip(path.relative_to(root)) or path == home() or link(path):
                    dirs.remove(name)
            except OSError:
                dirs.remove(name)
                error(None)
        for name in names:
            path = folder / name
            rel = path.relative_to(root)
            try:
                if skip(rel) or link(path):
                    continue
                st = path.stat()
                if not stat.S_ISREG(st.st_mode):
                    continue
                if st.st_size > 2**21 or len(result) >= 20000:
                    error(None)
                    continue
                with path.open("rb") as f:
                    b = f.read(2**21 + 1)
                lines = (
                    tuple(hash(x) for x in b.splitlines(True))
                    if budget > 0
                    and len(b) < 32768
                    and b"\0" not in b
                    and b.count(b"\n") < 1000
                    else ()
                )
                budget -= len(lines)
                result[rel.as_posix()] = (
                    hashlib.sha256(b).digest(),
                    stat.S_IMODE(st.st_mode),
                    bool(secret.search(b.decode(errors="replace"))),
                    lines,
                )
            except OSError:
                error(None)
    return result, len(missed)


def compare(store, before, after, inventory=False):
    remaining = 30
    for name in sorted(before.keys() | after.keys()):
        a, b = before.get(name), after.get(name)
        if a and b and a[:2] == b[:2]:
            continue
        kind = (
            "Inventory"
            if inventory
            else "Created"
            if not a
            else "Deleted"
            if not b
            else "Modified"
        )
        detail = ""
        if a and b:
            if a[3] and b[3]:
                detail = " ".join(
                    f"@@ -{i + 1},{j - i} +{k + 1},{l - k} @@"
                    for tag, i, j, k, l in difflib.SequenceMatcher(
                        None, a[3], b[3]
                    ).get_opcodes()
                    if tag != "equal"
                )[:140]
            if a[3] and b[3] and remaining and a[3] != b[3]:
                remaining -= 1
                detail = git_ranges(a[3], b[3]) or detail
            if a[1] != b[1]:
                detail += f" mode {a[1]:o} → {b[1]:o}"
        if name.endswith(
            (
                "lock",
                "lock.json",
                "requirements.txt",
                "package.json",
                "pyproject.toml",
                "lock.yaml",
            )
        ):
            detail = "Dependency manifest " + detail
        elif name.endswith((".yaml", ".yml", ".toml", ".ini", ".json", ".cfg")):
            detail = "Configuration " + detail
        store.add(
            kind,
            name,
            "Snapshot",
            credential=bool(b and b[2]),
            mode=bool(a and b and a[1] != b[1]),
            detail=detail,
        )


class Changes(FileSystemEventHandler):
    def __init__(self, root, q, prefix=""):
        self.root, self.q, self.prefix = root, q, prefix

    def on_any_event(self, event):
        if event.is_directory or event.event_type not in (
            "modified",
            "created",
            "deleted",
            "moved",
        ):
            return
        for path, kind in (
            [(event.src_path, "Deleted"), (event.dest_path, "Created")]
            if event.event_type == "moved"
            else [(event.src_path, event.event_type.title())]
        ):
            if not path:
                continue
            p = Path(path)
            if (
                p.is_relative_to(self.root)
                and not p.is_relative_to(home())
                and not skip(p.relative_to(self.root))
            ):
                try:
                    self.q.put_nowait(
                        (kind, self.prefix + p.relative_to(self.root).as_posix())
                    )
                except queue.Full:
                    self.overflow = True


def git_ranges(old, new):
    """Run Git on opaque line identifiers, outside the monitored checkout."""
    git = shutil.which("git")
    if (
        not git
        or Path(git).resolve().is_relative_to(Path.cwd())
        or (os.name == "nt" and not git.lower().endswith(".exe"))
    ):
        return ""
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"SYSTEMROOT", "TEMP", "TMP"}
    }
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    try:
        with tempfile.TemporaryDirectory(dir=home()) as tmp:
            env["GIT_CEILING_DIRECTORIES"] = str(home())
            for name, lines in [("before", old), ("after", new)]:
                (Path(tmp) / name).write_text(
                    "".join(f"{x}\n" for x in lines), encoding="ascii"
                )
            res = subprocess.run(
                [
                    git,
                    "--no-pager",
                    "diff",
                    "--no-index",
                    "--no-ext-diff",
                    "--no-textconv",
                    "-U0",
                    "before",
                    "after",
                ],
                check=False,
                env=env,
                cwd=tmp,
                capture_output=True,
                timeout=2,
            )
            if res.returncode == 1:
                hunks = [
                    line.split("@@")[1]
                    for line in res.stdout.decode("ascii").splitlines()
                    if line.startswith("@@ ")
                ]
                if hunks:
                    return "Git " + " ".join("@@" + x + "@@" for x in hunks)[:140]
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        pass
    return ""
