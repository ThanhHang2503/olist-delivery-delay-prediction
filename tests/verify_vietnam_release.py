"""Build a runtime-only copy and verify TASK 19.7 in an independent Python environment."""

import argparse
import ast
import csv
import ctypes
import hashlib
import importlib.metadata
import json
import shutil
import socket
import statistics
import struct
import subprocess
import sys
import time
from ctypes import wintypes
from importlib.util import resolve_name
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
REPORTS = Path("docs/task_reports/task_19")
STARTED = time.perf_counter()
sys.path.insert(0, str(ROOT))
HTTP = build_opener(ProxyHandler({}))
MODEL_REQUEST = {"purchase_hour": 10, "is_weekend_order": 1, "seller_customer_distance_km": 300,
                 "freight_value": 16.6, "item_count": 2, "order_weight_g": 750, "order_volume_cm3": 3200}


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runtime_python(root):
    discovered = set()

    def visit(path):
        if path in discovered or not (root / path).is_file():
            return
        discovered.add(path)
        package = ".".join(path.parent.parts)
        for node in ast.walk(ast.parse((root / path).read_bytes())):
            if isinstance(node, ast.ImportFrom):
                name = resolve_name("." * node.level + (node.module or ""), package) if node.level else node.module
                imports = [name]
            elif isinstance(node, ast.Import):
                imports = [item.name for item in node.names]
            else:
                continue
            for name in imports:
                if name and name.startswith("src."):
                    relative = Path(*name.split("."))
                    for directory in reversed(relative.parents):
                        visit(directory / "__init__.py")
                    visit(relative.with_suffix(".py"))

    visit(Path("streamlit_ui.py"))
    return discovered


def runtime_paths(root):
    from src.streamlit_core.ui_data import GROUPS, MANIFEST, POOL, TABLES
    from src.streamlit_core.vietnam_reference import ARTIFACTS, DATA

    selection = json.loads((root / "model_selection_manifest.json").read_bytes())
    model = selection["configurations"]["LR-B"]["artifacts"]
    data_local = {Path(r["file"]) for r in model.values() if r["visibility"] == "local"}
    data_local |= {POOL, *(DATA / name for name in ARTIFACTS)}
    files = runtime_python(root) | data_local | {
        Path("model_selection_manifest.json"), *(Path(r["file"]) for r in model.values()),
        MANIFEST, GROUPS, *(Path(p) for p in TABLES.values()),
        REPORTS / "data_sources_manifest.json", REPORTS / "routing_manifest.json",
        Path("assets/olist_dashboard.html"), Path("assets/olist_vietnam.html"), Path("assets/olist_favicon.svg"),
        Path(".streamlit/config.toml"), Path("examples/du_bao_mau_vi.csv"), Path("examples/prediction_sample_en.csv"),
        Path("requirements.txt"), Path("requirements-streamlit.txt"),
    }
    return files, data_local


def prepare(destination):
    runtime, local = runtime_paths(ROOT)
    destination.mkdir(parents=True, exist_ok=False)
    for path in sorted(runtime | {Path("tests/verify_vietnam_release.py")}):
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, target)
        require(sha(target) == sha(ROOT / path), f"Portable copy mismatch: {path}")
    return {"runtime_files": len(runtime), "runtime_local_files": len(local), "path": str(destination)}


def verify_environment(root):
    require(
        sys.version_info[:3] == (3, 12, 10) and struct.calcsize("P") == 8
        and sys.prefix != sys.base_prefix and sys.flags.isolated,
        "QA needs an isolated Python 3.12.10 x64 virtual environment",
    )
    config = (Path(sys.prefix) / "pyvenv.cfg").read_text(encoding="utf-8").lower()
    require("include-system-site-packages = false" in config, "System packages are visible in the QA venv")
    versions = {}
    for path in ("requirements.txt", "requirements-streamlit.txt"):
        for line in (root / path).read_text(encoding="utf-8").splitlines():
            if not line or line.startswith(("#", "-r")):
                continue
            package, expected = line.split("==")
            distribution = importlib.metadata.distribution(package)
            require(distribution.version == expected and Path(distribution.locate_file("")).resolve()
                    .is_relative_to(Path(sys.prefix).resolve()), f"{package} version or origin mismatch")
            versions[package] = expected
    subprocess.run([sys.executable, "-I", "-B", "-m", "pip", "check"], check=True)
    return versions


def _missing_fixtures(root):
    from streamlit.testing.v1 import AppTest
    from src.streamlit_core.vietnam_reference import _load

    def prediction():
        return AppTest.from_string(
            "from streamlit_ui import prediction\n"
            "from src.streamlit_core.model import ArtifactError\n"
            "import streamlit as st\n"
            "try:\n    prediction()\nexcept ArtifactError as exc:\n    st.error(str(exc))\n"
        ).run(timeout=25)

    for relative, label, vietnam in (
        ("models/before_tuning/LR-B/model.joblib", "model.joblib", False),
        ("results/streamlit_ui/data_manifest.json", "manifest dữ liệu giao diện", False),
        ("data/processed/vietnam/vietnam_route_matrix.csv", "vietnam_route_matrix.csv", True),
    ):
        target = root / relative
        renamed = target.with_suffix(target.suffix + ".qa-missing")
        require(not renamed.exists(), f"Unexpected file: {renamed}")
        target.rename(renamed)
        _load.cache_clear()
        try:
            app = prediction()
            if not vietnam and app.radio:
                app.radio(key="prediction_market").set_value("Brazil").run()
            require(len(app.error) == 1 and label in app.error[0].value and not app.exception,
                    f"Missing-artifact message was not actionable: {relative}")
        finally:
            renamed.rename(target)
            _load.cache_clear()


class _Memory(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("page_fault_count", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ("peak_ws", "working_set", "peak_paged_pool", "paged_pool",
                                            "peak_nonpaged_pool", "nonpaged_pool", "pagefile", "peak_pagefile")
    ]


def ram(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    psapi.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(_Memory), wintypes.DWORD)
    handle = kernel.OpenProcess(0x0410, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = _Memory()
        info.cb = ctypes.sizeof(info)
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(info), info.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return info.working_set / 2**20, info.peak_ws / 2**20
    finally:
        kernel.CloseHandle(handle)


def stop_native_child(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x00100001, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not kernel.TerminateProcess(handle, 0) or kernel.WaitForSingleObject(handle, 8000) != 0:
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel.CloseHandle(handle)


def _microbench(rows, name, mode, count, fn, *, records_per_call=1):
    values = []
    result = None
    for _ in range(count):
        start = time.perf_counter()
        result = fn()
        values.append((time.perf_counter() - start) * 1000)
    rows.append({"operation": name, "phase": mode, "unit": "ms", "samples": count,
                 "records_per_call": records_per_call, "median": statistics.median(values),
                 "p95": statistics.quantiles(values, n=20, method="inclusive")[18] if count > 1 else values[0],
                 "maximum": max(values)})
    return result


def _record_ram(rows, stage, pid):
    current, peak = ram(pid)
    for key, value in (("working_set", current), ("peak_working_set", peak)):
        rows.append({"operation": key, "phase": stage, "unit": "MiB", "samples": 1,
                     "records_per_call": "", "median": value, "p95": value, "maximum": value})


def _cold_application(root, rows):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}/_stcore/health"

    def ready():
        with HTTP.open(url, timeout=1) as response:
            return response.read()

    with TemporaryDirectory(prefix="startup-", dir=root) as folder:
        pidfile = Path(folder) / "pid"
        command = ("import os, pathlib, sys; pathlib.Path(sys.argv[1]).write_text(str(os.getpid()));"
                   "sys.argv=['streamlit','run','streamlit_ui.py','--server.address=127.0.0.1',"
                   f"'--server.port={port}','--server.headless=true','--server.fileWatcherType=none'];"
                   "from streamlit.web.cli import main;main()")
        with (Path(folder) / "log").open("w", encoding="utf-8") as log:
            start = time.perf_counter()
            process = subprocess.Popen([sys.executable, "-I", "-B", "-c", command, str(pidfile)],
                                       cwd=root, stdout=log, stderr=subprocess.STDOUT)
            try:
                while True:
                    require(process.poll() is None and time.perf_counter() - start < 30, "Cold launch failed")
                    try:
                        if ready() == b"ok":
                            break
                    except (URLError, OSError):
                        time.sleep(.025)
                elapsed = (time.perf_counter() - start) * 1000
                rows.append(dict(operation="streamlit_health", phase="cold_process", unit="ms", samples=1,
                                 records_per_call="", median=elapsed, p95=elapsed, maximum=elapsed))
                _microbench(rows, "streamlit_health", "server_already_running", 15, ready)
                _record_ram(rows, "streamlit_server_before_first_page", int(pidfile.read_text()))
            finally:
                if process.poll() is None:
                    native_pid = int(pidfile.read_text()) if pidfile.exists() else process.pid
                    if native_pid != process.pid:
                        stop_native_child(native_pid)
                    else:
                        process.terminate()
                    process.wait(timeout=12)


def measure(output):
    require((ROOT / "tests/verify_vietnam_release.py").is_file()
            and not (ROOT / "data/raw_data").exists() and not (ROOT / "results/final_test/predictions").exists(),
            "Use a runtime-only copy, with no order-level Test or raw data")
    versions = verify_environment(ROOT)
    rows = []
    _record_ram(rows, "before_application_import", ctypes.windll.kernel32.GetCurrentProcessId())
    start = time.perf_counter()
    from src.streamlit_core.model import load_predictor
    from src.streamlit_core.ui_data import GROUPS, POOL, TABLES, read_manifest, read_table
    from src.streamlit_core.ui_locale import normalize_csv, prediction_export
    from src.streamlit_core.vietnam_input import VietnamOrder, predict_vietnam_order, prepare_vietnam_order
    from src.streamlit_core.vietnam_reference import load_vietnam_references
    import streamlit_ui  # noqa: F401

    elapsed = (time.perf_counter() - start) * 1000
    rows.append(dict(operation="import_ui_and_inference", phase="cold_process", unit="ms", samples=1,
                     records_per_call="", median=elapsed, p95=elapsed, maximum=elapsed))
    predictor = _microbench(rows, "load_verified_model_and_preprocessing", "first_load", 1, lambda: load_predictor(ROOT))
    _microbench(rows, "load_verified_model_and_preprocessing", "repeat_no_app_cache", 20, lambda: load_predictor(ROOT))
    refs = _microbench(rows, "load_vietnam_references", "first_load", 1, lambda: load_vietnam_references(ROOT))
    _microbench(rows, "load_vietnam_references", "in_process_cache", 30, lambda: load_vietnam_references(ROOT))
    manifest = read_manifest(ROOT)
    _microbench(rows, "load_dashboard_aggregates", "first_load", 1,
                lambda: tuple(read_table(ROOT, manifest, f) for f in (GROUPS, *TABLES.values())))
    _microbench(rows, "load_random_development_pool", "first_load", 1, lambda: read_table(ROOT, manifest, POOL))
    fixture = VietnamOrder("12/12/2026", "10:30", "province", "01", "79", freight_vnd=45000, item_count=2,
                           order_weight_g=750, order_volume_cm3=3200)
    over = VietnamOrder("12/12/2026", "10:30", "manual", distance_km=4000, freight_vnd=150000, item_count=2,
                        order_weight_g=750, order_volume_cm3=3200)
    vietnam = lambda order: predict_vietnam_order(predictor, prepare_vietnam_order(refs, order))
    brazil = lambda: predictor.predict_one(MODEL_REQUEST)
    for name, fn in (("brazil_single_with_explanation", brazil), ("vietnam_single_with_explanation", lambda: vietnam(fixture))):
        _microbench(rows, name, "first_prediction", 1, fn)
        _microbench(rows, name, "warm", 30, fn)
    expected_brazil, expected_vietnam = brazil().scores.risk_score.iloc[0], vietnam(fixture).risk_score
    for _ in range(20):
        require(brazil().scores.risk_score.iloc[0] == expected_brazil and vietnam(fixture).risk_score == expected_vietnam
                and vietnam(over).flagged, "Repeated Brazil/Vietnam prediction changed")
    batch = (ROOT / "examples/prediction_sample_en.csv").read_bytes()
    header, *orders = batch.splitlines()
    for size, payload in ((20, batch), (1000, b"\n".join([header, *(orders * 50), b""]))):
        exported = _microbench(rows, f"brazil_csv_read_score_export_{size}", "warm", 12,
                               lambda: prediction_export(predictor.predict_csv(normalize_csv(payload, require_order_time=True)).scores),
                               records_per_call=size)
        require(len(exported.splitlines()) == size + 1, "Batch export lost orders")
    _microbench(rows, "lookup_osrm_directed_pair", "in_process_cache", 50, lambda: refs.lookup_route("01", "79"))
    for params in (("GHN", "Giao hàng GHN", "Hà Nội, phường/xã TP.HCM", "Nội thành"),
                   ("GHTK", "Express", "Gửi từ Hà Nội hoặc TP.HCM", "Xã")):
        carrier, service, scope, destination = params
        reference = _microbench(rows, f"lookup_{carrier.lower()}_tariff", "in_process_cache", 40,
                                lambda: refs.lookup_carrier(carrier, service, origin_scope=scope, route_class="Nội tỉnh",
                                                            destination_class=destination, weight_g=750))
        require(reference.status == "available", f"No applicable {carrier} result")
    _record_ram(rows, "after_repeated_model_and_data_operations", ctypes.windll.kernel32.GetCurrentProcessId())
    _missing_fixtures(ROOT)
    _cold_application(ROOT, rows)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return {"python": sys.version.split()[0], "bits": 64, "independent_venv": True, "versions": versions,
            "missing_model_data_and_route_messages": "PASS", "alternating_predictions": 60,
            "performance_rows": len(rows), "threshold": predictor.threshold}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--prepare", type=Path, help="Create a runtime-only copy at a new directory")
    command.add_argument("--measure", type=Path, help="Write performance CSV from the runtime-only copy")
    args = parser.parse_args()
    result = prepare(args.prepare.resolve()) if args.prepare else measure(args.measure.resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
