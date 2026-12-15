import queue
import time
from pathlib import Path

import psutil
from watchdog.observers import Observer

from .adapters import adapter, launch, resolve
from .files import Changes, compare, snapshot
from .store import home


def command(s, args, pid):
    name = Path(args[0]).name
    words = {
        "install",
        "i",
        "ci",
        "add",
        "reset",
        "--hard",
        "-rf",
        "-r",
        "-m",
        "pip",
        "run",
        "test",
        "status",
        "diff",
        "build",
    }
    s.add(
        "Command",
        " ".join([name, *args[1:]]),
        "Process",
        pid,
        display=" ".join([name, *[a if a in words else "•" for a in args[1:12]]]),
    )


def sample(s, root, seen, connections):
    try:
        processes = [root, *root.children(recursive=True)]
    except psutil.Error:
        return
    for proc in processes:
        try:
            if proc not in seen:
                seen.add(proc)
                s.add("Process", proc.name(), "Process", proc.pid, proc.ppid())
                args = proc.cmdline()
                if args:
                    command(s, args, proc.pid)
            for c in proc.net_connections("inet"):
                if c.raddr and (proc, c.raddr) not in connections:
                    connections.add((proc, c.raddr))
                    s.add(
                        "Connection", f"{c.raddr.ip}:{c.raddr.port}", "Socket", proc.pid
                    )
        except psutil.AccessDenied:
            if "denied" not in seen:
                s.add("Gap", "Process or socket permission denied", "Collector")
                seen.add("denied")
        except (psutil.Error, OSError):
            continue


def monitor(s, args, root, extra):
    args = resolve(args)
    if root.is_relative_to(home()):
        raise ValueError("Choose a workspace outside the recorder state directory")
    before, lost = snapshot(root)
    q = queue.Queue(4096)
    observer = Observer()
    handlers = []
    for folder, prefix in [
        (root, ""),
        *[(d, f"@external/{i}/") for i, d in enumerate(extra)],
    ]:
        h = Changes(folder, q, prefix)
        handlers.append(h)
        observer.schedule(h, str(folder), recursive=True)

    def drain():
        batch = {}
        for _ in range(4096):
            try:
                batch[q.get_nowait()] = True
            except queue.Empty:
                break
        for kind, name in batch:
            s.add(kind, name, "Watcher")

    s.start(adapter(args[0]))
    code = 1
    try:
        observer.start()
        child = launch(args)
        code = 130
        seen = set()
        s.add("Process", Path(args[0]).name, "Wrapper", child.pid)
        command(s, args, child.pid)
        try:
            proc = psutil.Process(child.pid)
            seen.add(proc)
            peers = set()
            while child.poll() is None:
                sample(s, proc, seen, peers)
                drain()
                time.sleep(0.2)
        except psutil.NoSuchProcess:
            pass
        code = child.wait()
    finally:
        observer.stop()
        if observer.is_alive():
            observer.join()
        drain()
        after, miss = snapshot(root)
        compare(s, before, after)
        if lost + miss or any(getattr(h, "overflow", False) for h in handlers):
            s.add(
                "Gap",
                f"{lost + miss} skipped snapshot entries or watcher overflow",
                "Collector",
            )
        s.end(code)
    return code
