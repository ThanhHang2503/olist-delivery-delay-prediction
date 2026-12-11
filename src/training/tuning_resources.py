"""Monitor the actual Python subprocess and its descendants during a tuning job."""

import ctypes
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from .run_default_models import peak_rss
from .tuning_plan import atomic_json


class _ProcessEntry(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("usage", ctypes.c_ulong), ("pid", ctypes.c_ulong),
                ("heap", ctypes.c_size_t), ("module", ctypes.c_ulong), ("threads", ctypes.c_ulong),
                ("parent", ctypes.c_ulong), ("priority", ctypes.c_long), ("flags", ctypes.c_ulong),
                ("name", ctypes.c_wchar * 260)]


def _parents():
    if os.name != "nt":
        parents = {}
        for path in Path("/proc").glob("[0-9]*/stat"):
            try:
                parents[int(path.parent.name)] = int(path.read_text().rsplit(")", 1)[1].split()[1])
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
        return parents
    api = ctypes.windll.kernel32
    snapshot = api.CreateToolhelp32Snapshot
    snapshot.argtypes = (ctypes.c_ulong, ctypes.c_ulong)
    snapshot.restype = ctypes.c_void_p
    handle = snapshot(2, 0)
    if handle == ctypes.c_void_p(-1).value:
        raise OSError("Cannot enumerate worker process tree")
    parents = {}
    try:
        item = _ProcessEntry()
        item.size = ctypes.sizeof(item)
        first, next_entry = api.Process32FirstW, api.Process32NextW
        first.argtypes = next_entry.argtypes = (ctypes.c_void_p, ctypes.POINTER(_ProcessEntry))
        present = first(handle, ctypes.byref(item))
        while present:
            parents[item.pid] = item.parent
            present = next_entry(handle, ctypes.byref(item))
    finally:
        api.CloseHandle(ctypes.c_void_p(handle))
    return parents


def process_tree(pid, parents):
    tree = {pid}
    while True:
        children = tree | {p for p, parent in parents.items() if parent in tree}
        if children == tree:
            return tree
        tree = children


def limit_status(elapsed, peak, limits):
    if peak > limits["ram_limit_gib"] * 1024**3:
        return "FAILED", "RAM_LIMIT"
    if elapsed >= limits["trial_timeout_seconds"]:
        return "TIMEOUT", "WALL_CLOCK_LIMIT"
    return None, None


def supervise(root, module, args, attempt, limits):
    """The worker publishes its PID and waits for monitoring before starting."""
    env = dict(os.environ, OLIST_TASK09_ATTEMPT=str(attempt), MPLCONFIGDIR=str(attempt.parents[2] / "mpl"))
    cap = str(limits["worker_threads_max"])
    env.update({name: cap for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                      "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS")})
    pid_file, start_file = attempt / "worker.json", attempt / "go.json"
    observed, children = {}, set()
    pid = None
    status, reason = None, None
    began = time.perf_counter()
    peak = 0
    with (attempt / "worker.log").open("wb") as log:
        child = subprocess.Popen([sys.executable, "-B", "-X", "utf8", "-m", module, *map(str, args)],
                                 cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            while child.poll() is None:
                if pid_file.exists() and pid is None:
                    import json
                    pid = json.loads(pid_file.read_bytes())["python_pid"]
                parents = _parents()
                if pid is not None and pid in process_tree(child.pid, parents):
                    current = process_tree(pid, parents)
                    children.update(current - {pid})
                    for p in current:
                        try:
                            observed[p] = max(observed.get(p, 0), peak_rss(p))
                        except (FileNotFoundError, ProcessLookupError, StopIteration):
                            continue
                    if observed.get(pid) and not start_file.exists():
                        atomic_json(start_file, {"approved_to_run": True, "owner_pid": os.getpid()})
                    peak = max(peak, sum(observed.get(p, 0) for p in current))
                status, reason = limit_status(time.perf_counter() - began, peak, limits)
                if status:
                    break
                time.sleep(.18)
        finally:
            if child.poll() is None:
                for p in sorted(process_tree(child.pid, _parents()) - {child.pid}, reverse=True):
                    try:
                        os.kill(p, signal.SIGTERM)
                    except (ProcessLookupError, PermissionError):
                        pass
                child.kill()
            child.wait()
    if status is None:
        status = "COMPLETED" if child.returncode == 0 and peak > 0 else "FAILED"
        reason = None if status == "COMPLETED" else f"WORKER_EXIT_{child.returncode}"
    return {"status": status, "error": reason, "peak_rss_bytes": peak, "descendant_count": len(children),
            "worker_seconds": time.perf_counter() - began}


def worker_handshake():
    attempt = Path(os.environ["OLIST_TASK09_ATTEMPT"])
    atomic_json(attempt / "worker.json", {"python_pid": os.getpid(), "parent_pid": os.getppid()})
    start = attempt / "go.json"
    deadline = time.monotonic() + 15
    while not start.exists():
        if time.monotonic() > deadline:
            raise TimeoutError("The tuning resource supervisor did not acknowledge the worker")
        time.sleep(.03)
    return attempt
