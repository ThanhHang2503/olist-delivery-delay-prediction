"""Query OSRM on loopback, preserving every directed interprovincial cell."""
import csv
import json
import math
import subprocess
import sys
import time
from collections import Counter
from itertools import permutations
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener
from uuid import uuid4

from prepare_osrm_graph import (
    BASENAME, BUILD, CPU_LIMIT, DOCKER, GRAPH, IMAGE, PBF_SHA256, PROCESSED,
    PROVINCES_SHA256, ROOT, SNAPSHOT, VERSION, digest, docker,
)

sys.path.insert(0, str(ROOT))
from src.eda.data import EARTH_RADIUS_KM, haversine_km

REPORT = ROOT / "docs/task_reports/task_19"
MATRIX = PROCESSED / "vietnam_route_matrix.csv"
QUALITY = REPORT / "route_quality_report.csv"
OPENER = build_opener(ProxyHandler({}))
RULES = {
    "snap_review_m": 500, "snap_high_m": 2000, "detour_min": .98, "detour_max": 3.0,
    "speed_min_kmh": 15, "speed_max_kmh": 120, "distance_asymmetry_ratio": .15,
    "distance_asymmetry_km": 5, "duration_asymmetry_ratio": .20, "duration_asymmetry_minutes": 15,
}
SAMPLES = {
    ("01", "33"): "short Hanoi to Pho Hien", ("48", "46"): "short central coast",
    ("79", "56"): "medium HCMC to Nha Trang", ("01", "96"): "long north to Ca Mau",
    ("11", "12"): "mountain Dien Bien Phu to Lai Chau", ("12", "11"): "reverse mountain route",
}


def json_write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def csv_write(path, rows):
    temp = path.with_suffix(".csv.tmp")
    with temp.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def coordinates(row):
    return f"{row['longitude']},{row['latitude']}"


def geographic(start, end):
    return float(haversine_km(float(start["latitude"]), float(start["longitude"]),
                              float(end["latitude"]), float(end["longitude"])))


def issue(test, status, origin="", destination="", observed="", threshold="", detail=""):
    return {"check": test, "status": status, "origin_code": origin, "destination_code": destination,
            "observed": observed, "threshold": threshold, "detail": detail}


def valid_number(value):
    return isinstance(value, (int, float)) and math.isfinite(value) and value >= 0


def rounded(value):
    return "" if value is None else round(value, 9)


def get_json(base, path, timeout=90):
    try:
        with OPENER.open(base + path, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        if error.headers.get_content_type() == "application/json":
            return json.load(error)
        raise


def check_snap(provinces, points, role):
    issues = []
    for row, point in zip(provinces, points, strict=True):
        if not point or not valid_number(point.get("distance")):
            raise ValueError(f"OSRM omitted {role} snap for {row['province_code']}")
        lon, lat = point["location"]
        original = (float(row["latitude"]), float(row["longitude"]))
        actual = float(haversine_km(*original, lat, lon)) * 1000
        if abs(actual - point["distance"]) > max(2, .015 * actual):
            raise ValueError(f"Snap geometry inconsistent with reported distance for {row['province_code']}")
        distance = point["distance"]
        status = "HIGH" if distance >= RULES["snap_high_m"] else "REVIEW" if distance >= RULES["snap_review_m"] else "PASS"
        code = row["province_code"]
        issues.append(issue(f"{role}_snap_m", status, code if role == "origin" else "",
                            code if role == "destination" else "", rounded(distance),
                            "500 m review / 2,000 m high",
                            f"OSRM snapped to {lon},{lat}; original {row['longitude']},{row['latitude']}"))
    return issues


def matrix_rows(provinces, table):
    n = len(provinces)
    if table.get("code") != "Ok" or table.get("fallback_speed_cells"):
        raise ValueError("Expected actual OSRM Table response without fallback estimates")
    if any(len(table.get(key, [])) != n for key in ("distances", "durations", "sources", "destinations")):
        raise ValueError("Unexpected Table response dimensions")
    for matrix in (table["distances"], table["durations"]):
        if any(len(row) != n for row in matrix):
            raise ValueError("Unexpected Table response width")
    warnings = check_snap(provinces, table["sources"], "origin")
    warnings.extend(check_snap(provinces, table["destinations"], "destination"))
    rows = {}
    for i, j in permutations(range(n), 2):
        start, end = provinces[i], provinces[j]
        key = (start["province_code"], end["province_code"])
        direct = geographic(start, end)
        assert direct > 0
        meters, seconds = table["distances"][i][j], table["durations"][i][j]
        distance = duration = ratio = speed = None
        if meters is None and seconds is None:
            status = "NO_ROUTE"
            warnings.append(issue("route_available", "NO_ROUTE", *key, detail="Both OSRM cells are null"))
        elif not valid_number(meters) or not valid_number(seconds) or meters == 0 or seconds == 0:
            status = "INVALID_OSRM_CELL"
            warnings.append(issue("route_values", "FAIL", *key, f"{meters},{seconds}", "finite positive values or both null"))
        else:
            status = "OK"
            distance, duration = meters / 1000, seconds / 3600
            ratio, speed = distance / direct, distance / duration
            if not RULES["detour_min"] <= ratio <= RULES["detour_max"]:
                warnings.append(issue("detour_ratio", "REVIEW", *key, rounded(ratio), "0.98–3.00",
                                      "Uses original seat points. Review snap and road geometry."))
            if not RULES["speed_min_kmh"] <= speed <= RULES["speed_max_kmh"]:
                warnings.append(issue("implied_speed_kmh", "REVIEW", *key, rounded(speed), "15–120 km/h"))
        rows[key] = {"origin_code": key[0], "destination_code": key[1], "haversine_km": rounded(direct),
                     "road_distance_km": rounded(distance), "driving_duration_hours": rounded(duration),
                     "detour_ratio": rounded(ratio), "origin_snap_distance_m": rounded(table["sources"][i]["distance"]),
                     "destination_snap_distance_m": rounded(table["destinations"][j]["distance"]),
                     "route_status": status, "osm_snapshot_date": SNAPSHOT, "osrm_version": VERSION,
                     "implied_average_speed_kmh": rounded(speed)}
    assert len(rows) == 1122 and all(a != b and (b, a) in rows for a, b in rows)
    for (a, b), forward in rows.items():
        if a >= b:
            continue
        reverse = rows[(b, a)]
        if forward["route_status"] != reverse["route_status"]:
            warnings.append(issue("two_way_availability", "REVIEW", a, b,
                                  f"{forward['route_status']}/{reverse['route_status']}"))
        if forward["route_status"] != "OK" or reverse["route_status"] != "OK":
            continue
        for field, relative, absolute, test in (
            ("road_distance_km", RULES["distance_asymmetry_ratio"], RULES["distance_asymmetry_km"], "two_way_distance"),
            ("driving_duration_hours", RULES["duration_asymmetry_ratio"], RULES["duration_asymmetry_minutes"] / 60, "two_way_duration"),
        ):
            x, y = forward[field], reverse[field]
            difference = abs(x - y)
            if difference > absolute and difference / min(x, y) > relative:
                warnings.append(issue(test, "REVIEW", a, b, f"{difference:.6f}; {difference/min(x,y):.4%}",
                                      f"> {absolute:g} and > {relative:.0%}", "Both directions are preserved"))
    return rows, warnings


def query_samples(base, provinces, index, table, rows):
    cases, checks = [], []
    for pair, description in SAMPLES.items():
        i, j = (index[code] for code in pair)
        a, b = (coordinates(provinces[k]) for k in (i, j))
        req = f"/route/v1/driving/{a};{b}?overview=simplified&geometries=geojson&steps=false"
        payload = get_json(base, req)
        cases.append({"origin_code": pair[0], "destination_code": pair[1], "description": description,
                      "request": req, "response": payload})
        if payload.get("code") != "Ok":
            checks.append(issue("route_service_sample", "REVIEW", *pair, payload.get("code"), detail=description))
            continue
        reported = payload["routes"][0]
        cell_distance, cell_duration = table["distances"][i][j], table["durations"][i][j]
        delta = abs(reported["distance"] - cell_distance) if cell_distance is not None else None
        delta_time = abs(reported["duration"] - cell_duration) if cell_duration is not None else None
        passed = delta is not None and delta_time is not None and delta <= 5 and delta_time <= 2
        checks.append(issue("route_service_sample", "PASS" if passed else "REVIEW", *pair,
                            f"{reported['distance']} m, {reported['duration']} s", "Table delta <= 5 m, <= 2 s",
                            f"{description}; delta_m={delta}; delta_s={delta_time}; Haversine={rows[pair]['haversine_km']} km"))
    json_write(GRAPH / "osrm_route_samples.json", cases)
    return checks


def main():
    ready = json.loads(BUILD.read_bytes())
    path = PROCESSED / "vietnam_provinces.csv"
    if (ready["status"] != "READY" or ready["image"] != IMAGE or ready["pbf_sha256"] != PBF_SHA256
            or digest(path) != PROVINCES_SHA256
            or any(digest(GRAPH / row["file"]) != row["sha256"] for row in ready["graph_files"])):
        raise ValueError("Graph receipt or station checksum differs")
    with path.open(encoding="utf-8", newline="") as source:
        provinces = sorted(csv.DictReader(source), key=lambda row: row["province_code"])
    index = {row["province_code"]: i for i, row in enumerate(provinces)}
    if len(provinces) != 34 or len(index) != 34:
        raise ValueError("Expected exactly 34 unique station codes")
    name = f"olist-task193-routed-{uuid4().hex[:10]}"
    args = ["run", "--detach", "--name", name, "--label", "org.olist.task=19.3", "--platform", "linux/amd64",
            "--cpus", str(CPU_LIMIT), "--memory", str(ready["memory_limit_bytes"]),
            "--memory-swap", str(ready["memory_limit_bytes"]), "--publish", "127.0.0.1::5000",
            "--mount", f"type=bind,source={GRAPH},target=/data,readonly", IMAGE,
            "osrm-routed", "--algorithm", "MLD", "-t", str(CPU_LIMIT), "--max-table-size", "100",
            f"/data/{BASENAME}.osrm"]
    identifier = docker(*args)
    started = time.monotonic()
    logs = GRAPH / "osrm-routed.log"
    observation = {}
    try:
        address = docker("port", identifier, "5000/tcp")
        if not address.startswith("127.0.0.1:"):
            raise RuntimeError(f"Expected loopback-only port, found {address}")
        base = f"http://{address}"
        first = coordinates(provinces[0])
        deadline = started + 120
        while time.monotonic() < deadline:
            try:
                payload = get_json(base, f"/nearest/v1/driving/{first}?number=1", timeout=3)
                if payload.get("code") != "Ok":
                    raise RuntimeError(f"OSRM nearest returned {payload.get('code')}")
                break
            except (URLError, ConnectionError, TimeoutError):
                if docker("inspect", "--format", "{{.State.Running}}", identifier) != "true":
                    raise RuntimeError("Local osrm-routed stopped during startup")
                time.sleep(1)
        else:
            raise TimeoutError("Local OSRM never became available")
        request = f"/table/v1/driving/{';'.join(map(coordinates, provinces))}?annotations=distance,duration"
        table_start = time.monotonic()
        table = get_json(base, request)
        table_elapsed = time.monotonic() - table_start
        json_write(GRAPH / "osrm_table.json", table)
        rows, warnings = matrix_rows(provinces, table)
        warnings.extend(query_samples(base, provinces, index, table, rows))
        counts = Counter(r["route_status"] for r in rows.values())
        warnings.insert(0, issue("directed_pairs", "PASS", observed=len(rows), threshold=1122,
                                 detail="Exactly all ordered interprovincial pairs, diagonal excluded"))
        warnings.insert(1, issue("route_status", "PASS" if counts == {"OK": 1122} else "REVIEW",
                                 observed=json.dumps(counts, sort_keys=True), detail="Null routes preserved as blanks"))
        csv_write(MATRIX, list(rows.values()))
        csv_write(QUALITY, warnings)
        observation = {"status": "COMPLETE", "table_request": request, "table_seconds": table_elapsed,
                       "http_runtime_seconds": time.monotonic() - started, "table_dimensions": [34, 34],
                       "routed_stats": json.loads(docker("stats", "--no-stream", "--format", "{{json .}}", identifier)),
                       "route_statuses": dict(counts), "attention_rules": RULES, "earth_radius_km": EARTH_RADIUS_KM}
    finally:
        subprocess.run([*DOCKER, "stop", identifier], check=True, capture_output=True, timeout=30)
        with logs.open("wb") as stream:
            subprocess.run([*DOCKER, "logs", identifier], stdout=stream, stderr=subprocess.STDOUT, check=True)
        subprocess.run([*DOCKER, "rm", identifier], check=True, capture_output=True, timeout=30)
        json_write(GRAPH / "table_run.json", {"command": [*DOCKER, *args], "container_removed": True,
                                             "log_sha256": digest(logs), **observation})
    print(f"Routing status: {dict(counts)}; task container stopped and removed", flush=True)


if __name__ == "__main__":
    main()
