"""Verified local inputs and logistics reference lookups for the Vietnam adapter."""

import csv
import io
import json
import math
from dataclasses import dataclass
from decimal import Decimal, localcontext
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

from src.eda.data import haversine_km
from src.feature_engineering.features import CANDIDATES
from .model import ArtifactError, verified_bytes

REPORTS = Path("docs/task_reports/task_19")
DATA = Path("data/processed/vietnam")
ARTIFACTS = (
    "vietnam_provinces.csv", "vietnam_route_matrix.csv", "vietnam_carrier_reference.csv",
    "exchange_rate.json", "exchange_rate_history.csv", "training_feature_ranges.csv",
)
FX_DEFAULT = Decimal("4480.040459705969550583352226155804747040")
RANGE_UNITS = ("hour_0_23", "binary", "km", "BRL", "item_lines", "g", "cm3")
CARRIER_COLUMNS = (
    "carrier kind service origin_scope route_class destination_class base_weight_g "
    "service_weight_upper_exclusive_g base_fee_vnd increment_weight_g increment_fee_vnd "
    "transit_min transit_max transit_limit transit_unit transit_start vat valid_from condition source_url accessed_on"
).split()


def _require(condition, message):
    if not condition:
        raise ArtifactError(message)


def _rows(raw, columns):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = reader.fieldnames or []
    rows = list(reader)
    _require(len(set(header)) == len(header) and set(columns) <= set(header) and rows
             and all(None not in row and None not in row.values() for row in rows),
             "Cấu trúc bảng dữ liệu Việt Nam không hợp lệ.")
    return rows


@dataclass(frozen=True)
class Province:
    code: str
    name: str
    seat: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class RouteReference:
    origin_code: str
    destination_code: str
    status: str
    haversine_km: float
    road_distance_km: float | None
    driving_duration_hours: float | None
    detour_ratio: float | None
    osm_snapshot_date: str
    osrm_version: str


@dataclass(frozen=True)
class FeatureRange:
    minimum: float
    p01: float
    p99: float
    maximum: float


@dataclass(frozen=True)
class CarrierReference:
    tariffs: tuple
    transit: tuple
    conditions: tuple

    @property
    def status(self):
        return "available" if self.tariffs or self.transit else "no_matching_reference"


@dataclass(frozen=True)
class VietnamReferences:
    provinces: MappingProxyType
    routes: MappingProxyType
    carriers: tuple
    vnd_per_brl: Decimal
    rate_history: MappingProxyType
    feature_ranges: MappingProxyType

    def lookup_route(self, origin_code, destination_code):
        """A missing or unavailable route has no estimated road metrics."""
        return self.routes.get((origin_code, destination_code))

    def lookup_carrier(self, carrier, service, *, origin_scope=None, route_class=None,
                       destination_class=None, weight_g=None):
        """Use explicitly confirmed carrier categories. Return published components and conditions."""
        if weight_g is not None and (isinstance(weight_g, bool) or not isinstance(weight_g, (int, float, Decimal))
                                     or not math.isfinite(weight_g) or weight_g <= 0):
            raise ValueError("Trọng lượng tra cứu phải là số dương, tính bằng g.")
        records = [r for r in self.carriers if (r["carrier"], r["service"]) == (carrier, service)]
        conditions = tuple(r for r in records if r["kind"] == "condition")
        limits = {r["service_weight_upper_exclusive_g"] for r in records if r["kind"] in {"tariff", "tariff_and_transit"}}
        if weight_g is not None and len(limits) == 1:
            limit = next(iter(limits))
            if limit and weight_g >= int(limit):
                return CarrierReference((), (), conditions)
        tariffs = tuple(r for r in records if r["kind"] in {"tariff", "tariff_and_transit"}
                        and origin_scope and route_class and destination_class and weight_g is not None
                        and (r["origin_scope"], r["route_class"], r["destination_class"])
                        == (origin_scope, route_class, destination_class)
                        and (not r["service_weight_upper_exclusive_g"]
                             or weight_g < int(r["service_weight_upper_exclusive_g"])))
        transit = tuple(r for r in tariffs if r["kind"] == "tariff_and_transit")
        transit += tuple(r for r in records if r["kind"] == "transit"
                         and r["route_class"] == route_class
                         and (not r["origin_scope"] or r["origin_scope"] == origin_scope)
                         and (not r["destination_class"] or r["destination_class"] == destination_class))
        return CarrierReference(tariffs, transit, conditions)


def _provinces(raw):
    rows = _rows(raw, ("province_code", "province_name", "admin_seat", "latitude", "longitude", "crs"))
    points = {}
    for row in rows:
        code = row["province_code"]
        latitude, longitude = float(row["latitude"]), float(row["longitude"])
        _require(len(code) == 2 and code.isascii() and code.isdecimal() and code not in points
                 and row["province_name"] and row["admin_seat"] and row["crs"] == "EPSG:4326"
                 and -90 <= latitude <= 90 and -180 <= longitude <= 180, "Điểm đại diện tỉnh không hợp lệ.")
        points[code] = Province(code, row["province_name"], row["admin_seat"], latitude, longitude)
    _require(len(points) == 34 and len({(p.latitude, p.longitude) for p in points.values()}) == 34,
             "Bảng điểm đại diện phải có đúng 34 tỉnh/thành.")
    return points


def _routes(raw, points, routing):
    rows = _rows(raw, ("origin_code", "destination_code", "haversine_km", "road_distance_km",
                       "driving_duration_hours", "detour_ratio", "origin_snap_distance_m",
                       "destination_snap_distance_m", "route_status", "osm_snapshot_date", "osrm_version"))
    snapshot = next(r["date"] for r in routing["inputs"] if r["format"] == "OSM PBF")
    version = routing["engine"]["version"]
    routes = {}
    for row in rows:
        a, b = row["origin_code"], row["destination_code"]
        _require(a != b and a in points and b in points and (a, b) not in routes
                 and row["osm_snapshot_date"] == snapshot and row["osrm_version"] == version,
                 "Mã tỉnh hoặc nguồn gốc tuyến định tuyến không khớp.")
        origin, destination = points[a], points[b]
        direct = float(row["haversine_km"])
        expected = haversine_km(origin.latitude, origin.longitude, destination.latitude, destination.longitude)
        _require(direct > 0 and math.isclose(direct, expected, rel_tol=0, abs_tol=1e-8)
                 and all(math.isfinite(snap) and snap >= 0 for snap in
                         (float(row["origin_snap_distance_m"]), float(row["destination_snap_distance_m"]))),
                 "Khoảng cách địa lý hoặc độ lệch gắn điểm không khớp.")
        status = row["route_status"]
        metrics = tuple(row[key] for key in ("road_distance_km", "driving_duration_hours", "detour_ratio"))
        if status == "OK":
            road, duration, ratio = map(float, metrics)
            _require(all(math.isfinite(v) and v > 0 for v in (road, duration, ratio))
                     and math.isclose(ratio, road / direct, rel_tol=0, abs_tol=1e-8),
                     "Chỉ số tham chiếu tuyến không hợp lệ.")
        else:
            _require(status == "NO_ROUTE" and not any(metrics), "Trạng thái tuyến không khớp dữ liệu.")
            road = duration = ratio = None
        routes[a, b] = RouteReference(a, b, status, direct, road, duration, ratio, snapshot, version)
    _require(len(routes) == 34 * 33, "Ma trận phải có đủ 1.122 cặp tỉnh có hướng.")
    return routes


def _fx(default_raw, history_raw):
    fx = json.loads(default_raw)
    reference = fx["reference"]
    rows = _rows(history_raw, ("year", "vnd_per_usd", "brl_per_usd", "vnd_per_brl",
                               "brl_per_vnd", "role", "rate_type", "reference_date",
                               "vnd_observation_date", "brl_observation_date"))
    history = {int(r["year"]): r for r in rows}
    _require(fx["decision"] == "DEC-073" and fx["reference_year"] == 2026
             and fx["rate_type"] == "deployment_daily_cross" and Decimal(reference["vnd_per_brl"]) == FX_DEFAULT
             and len(rows) == len(history) == 5 and set(history) == {2016, 2017, 2018, 2024, 2026}
             and {**history[2026], "year": 2026} == reference,
             "Tỷ giá FX-01 hoặc lịch sử tỷ giá không khớp DEC-073.")
    with localcontext() as context:
        context.prec = 40
        for year, row in history.items():
            vnd, brl, cross, inverse = map(Decimal, (row["vnd_per_usd"], row["brl_per_usd"],
                                                   row["vnd_per_brl"], row["brl_per_vnd"]))
            _require(all(v.is_finite() and v > 0 for v in (vnd, brl, cross, inverse))
                     and vnd / brl == cross and brl / vnd == inverse
                     and row["rate_type"] == ("deployment_daily_cross" if year == 2026 else "annual_average"),
                     "Công thức hoặc loại tỷ giá lịch sử không nhất quán.")
    return MappingProxyType({year: MappingProxyType(row) for year, row in history.items()})


def _ranges(raw, training):
    rows = _rows(raw, ("feature", "unit", "scope", "n_total", "n_nonmissing", "n_missing",
                       "min", "p01", "p99", "max", "quantile_method", "membership_sha256"))
    _require(tuple(r["feature"] for r in rows) == CANDIDATES, "Thống kê Train thiếu hoặc sai thứ tự đặc trưng.")
    result = {}
    for row, unit in zip(rows, RANGE_UNITS, strict=True):
        values = tuple(float(row[key]) for key in ("min", "p01", "p99", "max"))
        total, present, missing = (int(row[key]) for key in ("n_total", "n_nonmissing", "n_missing"))
        _require(row["unit"] == unit and row["scope"] == "effective_train" and row["quantile_method"] == "linear_nonmissing"
                 and total == training["effective_train_rows"] == 64429 and present > 0 and missing >= 0
                 and present + missing == total and row["membership_sha256"] == training["membership_sha256"]
                 and all(map(math.isfinite, values)) and tuple(sorted(values)) == values,
                 "Thống kê miền đặc trưng không khớp Effective Train.")
        result[row["feature"]] = FeatureRange(*values)
    return result


def _carriers(raw):
    rows = _rows(raw, CARRIER_COLUMNS)
    _require({row["carrier"] for row in rows} == {"GHN", "GHTK"}, "Thiếu bảng tham chiếu GHN hoặc GHTK.")
    for row in rows:
        kind = row["kind"]
        valid = kind in {"tariff", "tariff_and_transit", "transit", "condition"}
        valid = valid and bool(row["service"] and row["source_url"] and row["condition"])
        if kind in {"tariff", "tariff_and_transit"}:
            valid = valid and all(int(row[key]) > 0 for key in
                                  ("base_weight_g", "base_fee_vnd", "increment_weight_g", "increment_fee_vnd"))
            valid = valid and (not row["service_weight_upper_exclusive_g"]
                               or int(row["service_weight_upper_exclusive_g"]) > int(row["base_weight_g"]))
        if kind in {"transit", "tariff_and_transit"}:
            valid = valid and 0 < int(row["transit_min"]) <= int(row["transit_max"])
            valid = valid and row["transit_unit"] in {"hour", "day"}
        _require(valid, "Dòng tham chiếu hãng vận chuyển không hợp lệ.")
    return tuple(MappingProxyType(r) for r in rows)


def load_vietnam_references(root):
    """Cache the verified read-only snapshot by resolved workspace path."""
    return _load(Path(root).resolve())


@lru_cache(maxsize=4)
def _load(root):
    try:
        sources = json.loads((root / REPORTS / "data_sources_manifest.json").read_bytes())
        routing = json.loads((root / REPORTS / "routing_manifest.json").read_bytes())
        _require(sources["status"] == routing["status"] == "CLOSED_LOCAL" and routing["decision"] == "DEC-073",
                 "Cần hồ sơ dữ liệu và ma trận định tuyến Việt Nam đã nghiệm thu.")
        records = {r["file"]: r for r in sources["normalized_outputs"] + routing["artifacts"]}
        for record in [r for r in routing["inputs"] if r["file"] == (DATA / ARTIFACTS[0]).as_posix()] + routing["fx"]["fx_artifacts"]:
            _require(records[record["file"]]["sha256"] == record["sha256"], "Checksum giữa hai hồ sơ không khớp.")
        payload = {}
        for name in ARTIFACTS:
            relative = (DATA / name).as_posix()
            record = records[relative]
            payload[name] = verified_bytes(root, relative, record["sha256"], record["bytes"])
        points = _provinces(payload[ARTIFACTS[0]])
        routes = _routes(payload[ARTIFACTS[1]], points, routing)
        carriers = _carriers(payload[ARTIFACTS[2]])
        history = _fx(payload[ARTIFACTS[3]], payload[ARTIFACTS[4]])
        ranges = _ranges(payload[ARTIFACTS[5]], sources["training"])
    except ArtifactError:
        raise
    except (OSError, ValueError, ArithmeticError, KeyError, TypeError, StopIteration, csv.Error) as exc:
        raise ArtifactError("Không đọc được dữ liệu Việt Nam đã nghiệm thu.") from exc
    return VietnamReferences(MappingProxyType(points), MappingProxyType(routes), carriers, FX_DEFAULT, history,
                             MappingProxyType(ranges))
