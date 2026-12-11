"""Run EXP-02 configurations sequentially with resource and retry safeguards."""

import ctypes
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .default_models import CONFIGURATIONS, MODEL_DIR, RESULT_DIR, baseline_reference, read_json, write_json
from .train_baseline import load_development


class _ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("page_faults", ctypes.c_ulong),
                ("peak_working_set", ctypes.c_size_t), ("working_set", ctypes.c_size_t),
                ("peak_paged_pool", ctypes.c_size_t), ("paged_pool", ctypes.c_size_t),
                ("peak_nonpaged_pool", ctypes.c_size_t), ("nonpaged_pool", ctypes.c_size_t),
                ("pagefile", ctypes.c_size_t), ("peak_pagefile", ctypes.c_size_t)]


def peak_rss(pid):
    if os.name != "nt":
        info = Path(f"/proc/{pid}/status").read_text()
        return int(next(line.split()[1] for line in info.splitlines() if line.startswith("VmHWM:"))) * 1024
    api = ctypes.windll.kernel32
    open_process = api.OpenProcess
    open_process.argtypes = (ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong)
    open_process.restype = ctypes.c_void_p
    handle = open_process(0x0410, False, pid)
    if not handle:
        raise ProcessLookupError(f"Unable to monitor worker process {pid}")
    counters = _ProcessMemoryCounters()
    counters.size = ctypes.sizeof(counters)
    try:
        get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = (ctypes.c_void_p, ctypes.POINTER(_ProcessMemoryCounters), ctypes.c_ulong)
        if not get_memory(handle, ctypes.byref(counters), counters.size):
            raise ProcessLookupError(f"Unable to read memory for worker process {pid}")
        return counters.peak_working_set
    finally:
        api.CloseHandle(ctypes.c_void_p(handle))


def _run(root, model_id, limits, cache, *, output_root=None):
    threads = str(limits["worker_threads_max"])
    pid_path = Path(cache) / f"{model_id}.pid"
    env = dict(os.environ, MPLCONFIGDIR=cache, OMP_NUM_THREADS=threads, OPENBLAS_NUM_THREADS=threads,
               MKL_NUM_THREADS=threads, NUMEXPR_NUM_THREADS=threads, OLIST_EXP02_WORKER_PID_FILE=str(pid_path))
    command = [sys.executable, "-B", "-X", "utf8", "-m", "src.training.default_models", model_id]
    if output_root is not None:
        command += ["--artifact-root", str(output_root)]
    started = time.perf_counter()
    peak, failure = 0, ""
    child_pid = None
    with tempfile.TemporaryFile() as output:
        with subprocess.Popen(command, cwd=root, env=env, stdout=output, stderr=subprocess.STDOUT) as worker:
            try:
                while worker.poll() is None:
                    if child_pid is None and pid_path.is_file():
                        value = pid_path.read_text(encoding="ascii")
                        if value.endswith("\n"):
                            child_pid = int(value)
                    if child_pid is not None:
                        try:
                            peak = max(peak, peak_rss(child_pid))
                        except (FileNotFoundError, ProcessLookupError, StopIteration):
                            # The Python process can exit just before the venv launcher returns.
                            pass
                    if time.perf_counter() - started > limits["trial_timeout_seconds"]:
                        failure = "Worker exceeded wall-clock limit"
                    if peak > limits["ram_limit_gib"] * 1024**3:
                        failure = "Worker exceeded peak working-set limit"
                    if failure:
                        break
                    time.sleep(.2)
            finally:
                if worker.poll() is None:
                    if child_pid is not None and child_pid != worker.pid:
                        try:
                            os.kill(child_pid, signal.SIGTERM)
                        except ProcessLookupError:
                            pass
                    worker.kill()
                worker.wait()
        output.seek(0)
        message = output.read().decode("utf-8", errors="replace").strip()
    if worker.returncode == 0 and not peak:
        failure = "No working-set sample from the Python worker"
    ok = (worker.returncode == 0 and not failure
          and ((output_root or root) / MODEL_DIR / model_id / "manifest.json").is_file())
    return {"model_id": model_id, "status": "SUCCESS" if ok else "FAILED",
            "elapsed_worker_seconds": time.perf_counter() - started, "peak_rss_bytes": peak,
            "rss_scope": "python_worker_process",
            "error": failure or ("" if ok else f"Worker exit status {worker.returncode}"), "output": message}


def main():
    root = Path(__file__).resolve().parents[2]
    config = read_json(root / "configs/experimental_protocol.json")
    _, identity = load_development(root)
    baseline_reference(root, identity)
    models = root / MODEL_DIR
    records = root / RESULT_DIR / "training_runs"
    models.mkdir(parents=True, exist_ok=True)
    records.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="olist-exp02-mpl-") as cache:
        for model_id in CONFIGURATIONS:
            status = records / f"{model_id}.json"
            if status.exists() or (models / model_id).exists():
                print(f"{model_id}: existing attempt preserved", flush=True)
                continue
            print(f"{model_id}: start sequential fit", flush=True)
            with status.open("x", encoding="utf-8") as handle:
                handle.write('{"status":"STARTED"}\n')
            result = _run(root, model_id, config["tuning"], cache)
            write_json(status, result)
            print(result["output"] or result["error"], flush=True)
    if any(read_json(records / f"{key}.json")["status"] != "SUCCESS" for key in CONFIGURATIONS):
        raise SystemExit("EXP-02 has failed or incomplete attempts; inspect training_runs")


if __name__ == "__main__":
    main()
