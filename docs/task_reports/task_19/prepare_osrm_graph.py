"""Build the approved Vietnam PBF into a pinned OSRM car/MLD graph."""

import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
PROCESSED = ROOT / "data/processed/vietnam"
GRAPH = PROCESSED / "osrm_v6_0_0_mld"
BUILD = GRAPH / "graph_build.json"
SNAPSHOT = "2026-12-01"
BASENAME = "vietnam-261201"
PBF_SHA256 = "dea15bd9b560cd20f516d6932c7de6adcf8d7f3a50605574aa0a5eb61ab3f132"
PROVINCES_SHA256 = "a5a2956ec10684647653a36f7f527dbf04ed08f11fbbf416fc71329544c3d9f6"
VERSION = "v6.0.0"
IMAGE = "ghcr.io/project-osrm/osrm-backend@sha256:5116c66d814485be70bc7b239be890e4d36f62b1025a2f1c8139c20fa2697309"
DOCKER = ["docker", "--context", "desktop-linux"]
CPU_LIMIT = 4


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def docker(*args):
    return subprocess.check_output([*DOCKER, *args], text=True).strip()


def save_receipt(record):
    temp = BUILD.with_suffix(".json.tmp")
    temp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    temp.replace(BUILD)


def run_stage(binary, args, memory_limit, swap_ceiling, job, graph_disk):
    name = f"olist-task193-{job}-{binary.removeprefix('osrm-')}"
    command = [*DOCKER, "run", "--rm", "--name", name, "--platform", "linux/amd64",
               "--label", "org.olist.task=19.3", "--network", "none", "--cpus", str(CPU_LIMIT),
               "--memory", str(memory_limit), "--memory-swap", str(swap_ceiling),
               "--mount", f"type=bind,source={GRAPH},target=/data", IMAGE, binary, *args]
    path = GRAPH / f"{binary}.log"
    start = time.monotonic()
    stats = []
    with path.open("wb") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        try:
            while proc.poll() is None:
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    stat = subprocess.run([*DOCKER, "stats", "--no-stream", "--format",
                                           "{{json .}}", name], capture_output=True, text=True, timeout=10)
                    if stat.returncode == 0:
                        for line in stat.stdout.splitlines():
                            if line:
                                stats.append({"elapsed_seconds": round(time.monotonic() - start, 2),
                                              **json.loads(line)})
        except BaseException:
            subprocess.run([*DOCKER, "stop", name], capture_output=True, timeout=30)
            raise
    print(f"{binary}: exit {proc.returncode}, {time.monotonic() - start:.1f}s", flush=True)
    return {"binary": binary, "command": command, "exit_code": proc.returncode,
            "elapsed_seconds": round(time.monotonic() - start, 3), "sampled_docker_stats": stats,
            "log_file": path.relative_to(ROOT).as_posix(), "log_sha256": digest(path),
            "working_disk_free_bytes_before_all_stages": graph_disk,
            "working_disk_free_bytes_after": shutil.disk_usage(GRAPH).free}


def main():
    pbf = ROOT / "data/raw_data/vietnam" / (BASENAME + ".osm.pbf")
    provinces = PROCESSED / "vietnam_provinces.csv"
    if digest(pbf) != PBF_SHA256 or digest(provinces) != PROVINCES_SHA256:
        raise ValueError("Approved routing input checksum differs")
    engine, operating_system, architecture, cpu, memory, docker_root = docker(
        "info", "--format", "{{.ServerVersion}} {{.OSType}} {{.Architecture}} {{.NCPU}} {{.MemTotal}} {{.DockerRootDir}}"
    ).split()
    if operating_system != "linux" or architecture not in {"x86_64", "amd64"} or int(cpu) < CPU_LIMIT:
        raise RuntimeError("Expected Linux amd64 Docker engine with at least 4 logical CPUs")
    memory_limit = min(21 * 1024**3 // 2, int(memory) - 1024**3)
    if memory_limit < 4 * 1024**3:
        raise RuntimeError("Docker has insufficient memory for this build")
    docker("image", "inspect", IMAGE)
    meminfo = docker("run", "--rm", "--label", "org.olist.task=19.3", "--network", "none",
                     "--entrypoint", "/bin/sh", IMAGE, "-c", "awk '/^SwapFree:/ {print $2}' /proc/meminfo")
    swap_bytes = int(meminfo) * 1024 if docker("info", "--format", "{{.SwapLimit}}") == "true" else 0
    # Use only swap that already exists in the backend, leaving a small buffer for other processes.
    swap_ceiling = memory_limit + min(3 * 1024**3, max(0, swap_bytes - 256 * 1024**2))
    if BUILD.exists():
        ready = json.loads(BUILD.read_bytes())
        if (ready.get("status") == "READY" and ready.get("image") == IMAGE
                and ready.get("pbf_sha256") == PBF_SHA256
                and all(digest(GRAPH / s["file"]) == s["sha256"] for s in ready["graph_files"])):
            print("Reusing existing verified MLD graph", flush=True)
            return
        raise RuntimeError("Existing graph directory needs review before reuse")
    GRAPH.mkdir(exist_ok=False)
    disk = shutil.disk_usage(GRAPH).free
    staging = GRAPH / pbf.name
    shutil.copyfile(pbf, staging)
    result = {"status": "BUILDING", "image": IMAGE, "version": VERSION, "algorithm": "MLD", "profile": "car",
              "pbf_sha256": PBF_SHA256, "province_sha256": PROVINCES_SHA256, "snapshot_date": SNAPSHOT,
              "engine": engine, "docker_cpu": int(cpu), "docker_memory_bytes": int(memory),
              "docker_root": docker_root, "cpu_limit": CPU_LIMIT, "memory_limit_bytes": memory_limit,
              "docker_swap_free_bytes_at_start": swap_bytes, "memory_plus_swap_ceiling_bytes": swap_ceiling,
              "stages": []}
    save_receipt(result)
    job = uuid4().hex[:10]
    graph_path = f"/data/{BASENAME}.osrm"
    for name, args in (
        ("osrm-extract", ["-t", str(CPU_LIMIT), "-p", "/opt/car.lua", f"/data/{staging.name}"]),
        ("osrm-partition", ["-t", str(CPU_LIMIT), graph_path]),
        ("osrm-customize", ["-t", str(CPU_LIMIT), graph_path]),
    ):
        print(f"Starting {name}", flush=True)
        stage = run_stage(name, args, memory_limit, swap_ceiling, job, disk)
        result["stages"].append(stage)
        if stage["exit_code"]:
            result["status"] = "FAILED"
            save_receipt(result)
            raise RuntimeError(f"{name} failed; see {stage['log_file']}")
        save_receipt(result)
    staging.unlink()
    files = sorted(GRAPH.glob(f"{BASENAME}.osrm*"))
    if not {".partition", ".cells", ".cell_metrics"}.issubset({p.suffix for p in files}):
        raise RuntimeError("Expected MLD graph files missing")
    result["graph_files"] = [{"file": file.name, "bytes": file.stat().st_size, "sha256": digest(file)} for file in files]
    result["status"] = "READY"
    save_receipt(result)
    print(f"MLD graph: {len(files)} files, {sum(s['bytes'] for s in result['graph_files'])} bytes", flush=True)


if __name__ == "__main__":
    main()
