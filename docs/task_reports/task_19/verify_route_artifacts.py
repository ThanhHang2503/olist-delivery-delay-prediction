"""Independently verify CSV/OSRM agreement and summarize the directed matrix."""

import csv
import json
import math
import sys
from collections import Counter
from itertools import permutations
from pathlib import Path

import numpy as np

from build_route_matrix import GRAPH, MATRIX, PROCESSED, QUALITY, ROOT
from prepare_osrm_graph import BUILD, PBF_SHA256, PROVINCES_SHA256, SNAPSHOT, VERSION, digest

sys.path.insert(0, str(ROOT))
from src.eda.data import haversine_km
from src.experimental_design.run_ablation import locked_state


def read_csv(file):
    with file.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def verify():
    baseline = json.loads((ROOT / "docs/task_reports/task_19/data_sources_manifest.json").read_bytes())
    assert baseline["status"] == "CLOSED_LOCAL" and locked_state(ROOT) == baseline["research_locks"]
    model = json.loads((ROOT / "model_selection_manifest.json").read_bytes())["configurations"]["LR-B"]
    assert model["official_threshold"] == .07923154557075505
    assert all(digest(ROOT / rec["file"]) == rec["sha256"] for rec in model["artifacts"].values())
    assert digest(PROCESSED / "vietnam_provinces.csv") == PROVINCES_SHA256
    assert digest(ROOT / "data/raw_data/vietnam/vietnam-261201.osm.pbf") == PBF_SHA256
    provenance = json.loads(BUILD.read_bytes())
    assert provenance["status"] == "READY"
    assert all(s["exit_code"] == 0 for s in provenance["stages"])
    query = json.loads((GRAPH / "table_run.json").read_bytes())
    assert query["status"] == "COMPLETE" and query["container_removed"] is True
    stations = sorted(read_csv(PROCESSED / "vietnam_provinces.csv"), key=lambda r: r["province_code"])
    codes = {r["province_code"]: i for i, r in enumerate(stations)}
    assert len(stations) == len(codes) == 34
    table = json.loads((GRAPH / "osrm_table.json").read_bytes())
    assert table["code"] == "Ok" and not table.get("fallback_speed_cells")
    results = read_csv(MATRIX)
    expected = set(permutations(codes, 2))
    actual = {(r["origin_code"], r["destination_code"]) for r in results}
    assert len(results) == len(actual) == len(expected) == 1122 and expected == actual
    for row in results:
        i, j = codes[row["origin_code"]], codes[row["destination_code"]]
        direct = haversine_km(float(stations[i]["latitude"]), float(stations[i]["longitude"]),
                              float(stations[j]["latitude"]), float(stations[j]["longitude"]))
        assert math.isclose(direct, float(row["haversine_km"]), abs_tol=1e-9)
        assert row["osm_snapshot_date"] == SNAPSHOT and row["osrm_version"] == VERSION
        for key, source in (("origin_snap_distance_m", table["sources"][i]),
                            ("destination_snap_distance_m", table["destinations"][j])):
            assert math.isclose(float(row[key]), source["distance"], abs_tol=1e-9)
        length, duration = table["distances"][i][j], table["durations"][i][j]
        if row["route_status"] == "NO_ROUTE":
            assert length is None and duration is None
            assert all(not row[key] for key in ("road_distance_km", "driving_duration_hours", "detour_ratio"))
            continue
        assert row["route_status"] == "OK"
        assert math.isclose(float(row["road_distance_km"]), length / 1000, abs_tol=1e-9)
        assert math.isclose(float(row["driving_duration_hours"]), duration / 3600, abs_tol=1e-9)
        assert math.isclose(float(row["detour_ratio"]), length / 1000 / direct, abs_tol=1e-9)
        assert math.isclose(float(row["implied_average_speed_kmh"]), 3.6 * length / duration, abs_tol=1e-9)
    status = Counter(r["route_status"] for r in results)
    assert status == query["route_statuses"]
    numeric = {}
    for field in ("haversine_km", "road_distance_km", "driving_duration_hours", "detour_ratio", "implied_average_speed_kmh"):
        values = [float(row[field]) for row in results if row[field]]
        numeric[field] = dict(zip(("min", "p05", "median", "p95", "max"),
                                  map(float, np.quantile(values, [0, .05, .5, .95, 1])), strict=True))
    quality = read_csv(QUALITY)
    count = Counter(row["check"] for row in quality if row["status"] in {"REVIEW", "HIGH", "FAIL", "NO_ROUTE"})
    sample = [row for row in quality if row["check"] == "route_service_sample"]
    geometry = json.loads((GRAPH / "osrm_route_samples.json").read_bytes())
    assert len(sample) == len(geometry) == 6
    for case in geometry:
        code = case["response"]["code"]
        if code == "Ok":
            nodes = case["response"]["routes"][0]["geometry"]["coordinates"]
            assert len(nodes) > 2 and all(101 <= lon <= 111 and 8 <= lat <= 24 for lon, lat in nodes)
    snaps = [waypoint["distance"] for waypoint in table["sources"] + table["destinations"]]
    return {"status": "PASS", "route_statuses": dict(status), "matrix_rows": len(results),
            "statistics": numeric, "review_counts": dict(count),
            "snap_max_m": max(snaps), "manual_review_candidates": sample,
            "unmodified_research_locks": baseline["research_locks"]}


def plot_samples():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    samples = json.loads((GRAPH / "osrm_route_samples.json").read_bytes())
    figure, axes = plt.subplots(2, 3, figsize=(12, 8), layout="constrained")
    figure.suptitle("Đối chiếu hình dạng sáu tuyến từ OSRM Route Service")
    for axis, sample in zip(axes.flat, samples, strict=True):
        response = sample["response"]
        title = f"{sample['origin_code']} → {sample['destination_code']}"
        if response["code"] == "Ok":
            route = response["routes"][0]
            lon, lat = zip(*route["geometry"]["coordinates"], strict=True)
            axis.plot(lon, lat, color="#17668a", linewidth=1.6)
            axis.scatter([lon[0], lon[-1]], [lat[0], lat[-1]], color=["#2a7b48", "#b6512c"], zorder=3)
            title += f"  ·  {route['distance']/1000:.1f} km"
            axis.set_aspect(1 / math.cos(math.radians(sum(lat) / len(lat))))
            axis.ticklabel_format(useOffset=False)
        else:
            axis.text(.5, .5, response["code"], ha="center", transform=axis.transAxes)
        axis.set_title(title)
        axis.set_xlabel("Kinh độ")
        axis.set_ylabel("Vĩ độ")
        axis.grid(alpha=.2)
    figure.savefig(GRAPH / "osrm_route_samples.png", dpi=140)
    plt.close(figure)


if __name__ == "__main__":
    summary = verify()
    plot_samples()
    path = GRAPH / "verified_summary.json"
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
