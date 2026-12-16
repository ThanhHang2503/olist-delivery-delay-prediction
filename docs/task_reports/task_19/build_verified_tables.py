"""Build TASK 19.2 reference tables from downloaded sources and sealed Effective Train."""

import csv
import json
import sys
from decimal import Decimal, localcontext
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.run_ablation import locked_state
from src.experimental_design.test_guard import _development_prefix, _verified_csv
from src.feature_engineering.features import CANDIDATES, ORDER_ID, PURCHASE
from src.training.train_baseline import _membership_sha256

RAW = ROOT / "data/raw_data/vietnam"
OUT = ROOT / "data/processed/vietnam"
WDI = "https://api.worldbank.org/v2/country/{}/indicator/PA.NUS.FCRF?date=2016:2024&format=json"
LPI = "https://documents1.worldbank.org/curated/en/099042123145531599/pdf/P17146804a6a570ac0a4f80895e320dda1e.pdf#page=47"
GHN = "https://ghn.vn/pages/dich-vu-giao-hang"
GHTK = "https://ghtk.vn/dich-vu-giao-hang/giao-hang-tan-noi-express/bang-gia-dich-vu-express-ap-dung-tu-01-12-2025/"
DATE = "2026-12-11"


def write_csv(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def rates():
    years = (2016, 2017, 2018, 2024)
    records, metadata = {}, {}
    for country in ("VNM", "BRA"):
        blob = (RAW / f"wdi_PA.NUS.FCRF_{country}.json").read_text(encoding="utf-8")
        header, entries = json.loads(blob, parse_float=Decimal)
        values = {}
        for row in entries:
            assert row["countryiso3code"] == country and row["indicator"]["id"] == "PA.NUS.FCRF"
            year = int(row["date"])
            assert year not in values
            values[year] = Decimal(row["value"])
        assert set(years) <= values.keys() and all(values[year] > 0 for year in years)
        records[country] = values
        metadata[country] = {"url": WDI.format(country), "last_updated": header["lastupdated"]}
    history = []
    with localcontext() as ctx:
        ctx.prec = 40
        for year in years:
            vnd, brl = records["VNM"][year], records["BRA"][year]
            history.append({"year": year, "vnd_per_usd": str(vnd), "brl_per_usd": str(brl),
                            "vnd_per_brl": str(vnd / brl), "brl_per_vnd": str(brl / vnd),
                            "role": "reference" if year == 2018 else "EXP12_reference_only"})
            assert abs((vnd / brl) * (brl / vnd) - 1) < Decimal("1e-38")
    write_csv("exchange_rate_history.csv", history)
    result = {
        "indicator": "PA.NUS.FCRF", "publisher": "World Bank WDI", "accessed_on": DATE,
        "usd_bridge": True, "reference_year": 2018, "precision_significant_digits": 40,
        "formulas": {"vnd_per_brl": "vnd_per_usd / brl_per_usd", "brl_from_vnd": "vnd_amount * brl_per_vnd"},
        "reference": next(row for row in history if row["year"] == 2018),
        "sources": metadata,
    }
    (OUT / "exchange_rate.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def training():
    # Hash the sealed source opaquely. Parse only its nominal Train prefix.
    folder = ROOT / "data/splits"
    manifest = json.loads((folder / "split_manifest.json").read_bytes())
    selection = json.loads((ROOT / "model_selection_manifest.json").read_bytes())
    assert file_digest(folder / "split_manifest.json") == selection["split_manifest_sha256"]
    source = ROOT / "data/processed/feature_dataset.csv"
    assert file_digest(source) == manifest["feature_dataset_sha256"]
    summary_file = "results/experimental_design/tables/split_summary.csv"
    assert file_digest(ROOT / summary_file) == manifest["artifacts"][summary_file]
    summary = pd.read_csv(ROOT / summary_file).set_index("partition")
    membership = _verified_csv(folder, manifest, "development_effective_membership.csv")
    selected = membership.loc[membership.partition.eq("train") & membership.eligible.eq(True), [ORDER_ID, PURCHASE]]
    assert len(selected) == 64429 and not selected[ORDER_ID].duplicated().any()
    prefix = _development_prefix(source, int(summary.loc["train", "nominal_orders"]),
                                 pd.Timestamp(manifest["validation_start"]), (ORDER_ID, PURCHASE, *CANDIDATES))
    rows = prefix.merge(selected, on=[ORDER_ID, PURCHASE], validate="one_to_one")
    model = json.loads((ROOT / "models/before_tuning/LR-B/manifest.json").read_bytes())
    digest = _membership_sha256(rows[ORDER_ID].tolist())
    assert len(rows) == model["fit_rows"] == 64429 and digest == model["effective_train_membership_sha256"]
    reference_file = "results/experimental_design/tables/development_feature_coverage.csv"
    assert file_digest(ROOT / reference_file) == manifest["artifacts"][reference_file]
    coverage = pd.read_csv(ROOT / reference_file)
    expect = coverage.loc[coverage.partition.eq("train") & coverage.scope.eq("effective")].set_index("feature")
    units = ("hour_0_23", "binary", "km", "BRL", "item_lines", "g", "cm3")
    report = []
    for field, unit in zip(CANDIDATES, units, strict=True):
        values = pd.to_numeric(rows[field].replace("", float("nan")), errors="raise")
        valid = values.dropna()
        missing = int(values.isna().sum())
        q01, q99 = valid.quantile([.01, .99], interpolation="linear")
        assert missing == expect.loc[field, "missing"] and valid.min() <= q01 <= q99 <= valid.max()
        report.append({"feature": field, "unit": unit, "scope": "effective_train",
                       "n_total": len(values), "n_nonmissing": len(valid), "n_missing": missing,
                       "min": valid.min(), "p01": q01, "p99": q99, "max": valid.max(),
                       "quantile_method": "linear_nonmissing", "membership_sha256": digest})
    write_csv("training_feature_ranges.csv", report)


def logistics():
    # Appendix 1, two economy rows. Each metric pair is (reported score, grouped rank).
    values = {
        "VNM": ("Việt Nam", ("3.3", 43), ("3.1", 43), ("3.2", 47), ("3.3", 38),
                ("3.2", 53), ("3.3", 59), ("3.4", 41)),
        "BRA": ("Brazil", ("3.2", 51), ("2.9", 56), ("3.2", 47), ("2.9", 68),
                ("3.3", 46), ("3.5", 46), ("3.2", 54)),
    }
    indicators = ("overall", "customs", "infrastructure", "international_shipments",
                  "logistics_competence_and_quality", "timeliness", "tracking_and_tracing")
    rows = []
    for code, (name, *measures) in values.items():
        for indicator, (score, rank) in zip(indicators, measures, strict=True):
            rows.append({"country_code": code, "country": name, "year": 2023, "indicator": indicator,
                         "score": score, "grouped_rank": rank, "source_url": LPI, "accessed_on": DATE,
                         "usage_limit": "Country-level benchmark; descriptive only; not an order label or score adjustment."})
    write_csv("logistics_country_comparison.csv", rows)


def carriers():
    rows = []
    default = dict(carrier="", kind="", service="", origin_scope="", route_class="", destination_class="",
                   base_weight_g="", service_weight_upper_exclusive_g="", base_fee_vnd="", increment_weight_g="",
                   increment_fee_vnd="", transit_min="", transit_max="", transit_limit="", transit_unit="",
                   transit_start="", vat="", valid_from="", condition="", source_url="", accessed_on=DATE)
    date = "2025-12-01"
    for origin, area, route, zone, price, weight, increment, low, high in (
        ("Hà Nội, phường/xã TP.HCM", "Nội thành", "Nội tỉnh", "", 21000, 3000, 2500, 1, 1),
        ("Hà Nội, phường/xã TP.HCM", "Ngoại thành", "Nội tỉnh", "", 29000, 3000, 2500, 1, 1),
        ("Các tỉnh/thành còn lại", "Nội thành", "Nội tỉnh", "", 15500, 3000, 2500, 1, 1),
        ("Các tỉnh/thành còn lại", "Ngoại thành", "Nội tỉnh", "", 29000, 3000, 2500, 1, 1),
        ("Hà Nội–Vùng 3, Đà Nẵng–Vùng 2, TP.HCM–Vùng 1", "Nội thành", "Nội vùng", "", 29000, 500, 2500, 1, 2),
        ("Hà Nội–Vùng 3, Đà Nẵng–Vùng 2, TP.HCM–Vùng 1", "Ngoại thành", "Nội vùng", "", 34000, 500, 2500, 1, 2),
        ("Theo phân vùng của GHN", "Nội thành", "Liên vùng đặc biệt", "", 29000, 500, 5000, 1, 2),
        ("Theo phân vùng của GHN", "", "Liên vùng đặc biệt", "Mức thứ hai, ô địa bàn không có nhãn chữ", 39000, 500, 5000, 1, 2),
        ("Theo phân vùng của GHN", "Nội thành", "Liên vùng", "", 29000, 500, 5000, 2, 3),
        ("Theo phân vùng của GHN", "Ngoại thành", "Liên vùng", "", 39000, 500, 5000, 2, 3),
    ):
        rows.append(dict(default, carrier="GHN", kind="tariff_and_transit", service="Giao hàng GHN",
                         origin_scope=origin, route_class=route, destination_class=area, base_weight_g=weight,
                         base_fee_vnd=price, increment_weight_g=500, increment_fee_vnd=increment,
                         transit_min=low, transit_max=high, transit_limit=5, transit_unit="day",
                         condition=zone or "Mức tham chiếu theo trang dịch vụ. Mốc tối đa 5 ngày có dấu *.",
                         source_url=GHN))
    hn = "Gửi từ Hà Nội hoặc TP.HCM"
    other = "Gửi từ 32 tỉnh/thành ngoài Hà Nội và TP.HCM"
    for origin, route, ward, commune, weight, increment, detail in (
        (hn, "Nội tỉnh", 22000, 30000, 3000, 2500, "Theo biểu phí của hai thành phố"),
        (hn, "Nội miền", 30000, 35000, 500, 2500, "Hà Nội → miền Bắc; TP.HCM → miền Nam"),
        (hn, "Liên miền gần", 30000, 37000, 500, 5000, "Theo chú thích (2) của biểu phí"),
        (hn, "Liên miền xa", 32000, 40000, 500, 5000, "Theo chú thích (3) của biểu phí"),
        (hn, "Đặc biệt tiêu chuẩn", 30000, 40000, 500, 5000, "Đường bộ; phạm vi tuyến đặc biệt theo biểu phí"),
        (hn, "Đặc biệt nhanh", 40000, 50000, 500, 10000, "Đường bay trừ Đà Nẵng; phạm vi tuyến đặc biệt theo biểu phí"),
        (other, "Nội tỉnh", 30000, 30000, 3000, 2500, "Cùng tỉnh"),
        (other, "Nội miền", 30000, 35000, 500, 2500, "Gửi và nhận cùng miền"),
        (other, "Liên miền gần", 30000, 37000, 500, 5000, "Theo chú thích (2) của nhóm 32 tỉnh/thành"),
        (other, "Liên miền xa", 32000, 40000, 500, 5000, "Theo chú thích (3) của nhóm 32 tỉnh/thành"),
    ):
        for area, price in (("Phường", ward), ("Xã", commune)):
            rows.append(dict(default, carrier="GHTK", kind="tariff", service="Express", origin_scope=origin,
                             route_class=route, destination_class=area, base_weight_g=weight,
                             service_weight_upper_exclusive_g=20000, base_fee_vnd=price,
                             increment_weight_g=500, increment_fee_vnd=increment, vat="included",
                             valid_from=date, condition=detail, source_url=GHTK))
    for route, low, high, unit in (
        ("Nội thành Hà Nội–TP.HCM", 1, 2, "day"), ("Nội tỉnh", 1, 3, "day"),
        ("Nội miền", 2, 4, "day"), ("Đặc biệt tiêu chuẩn", 3, 4, "day"),
        ("Đặc biệt nhanh", 24, 24, "hour"), ("Liên miền", 4, 6, "day"),
    ):
        rows.append(dict(default, carrier="GHTK", kind="transit", service="Express", route_class=route,
                         transit_min=low, transit_max=high, transit_unit=unit, transit_start="pickup",
                         valid_from=date, condition="Trước 10h30 lấy trong khung 13h–18h; sau 10h30 lấy ngày kế tiếp.",
                         source_url=GHTK))
    for rule in (
        "Giao đến xã cộng 1 ngày theo bảng tham chiếu.",
        "Lấy hàng ngoài Hà Nội và TP.HCM cộng 0,5–1 ngày theo bảng tham chiếu.",
        "Hàng cấm bay của gói Nhanh chuyển đường bộ, cộng 3–4 ngày.",
        "Loại trừ ngày nghỉ bưu cục, thời gian lưu kho và gián đoạn khách quan; địa chỉ cơ quan nhà nước loại trừ cuối tuần.",
        "Phụ phí nhiên liệu phát sinh theo điều kiện hãng công bố; bảng này không ấn định một tỷ lệ hiện hành.",
        "Khi phát sinh yêu cầu giao lại trong chính sách áp dụng, mức công bố 10.000 VND/lần thao tác.",
    ):
        rows.append(dict(default, carrier="GHTK", kind="condition", service="Express",
                         condition=rule, valid_from=date, source_url=GHTK))
    write_csv("vietnam_carrier_reference.csv", rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    before = locked_state(ROOT)
    rates()
    training()
    logistics()
    carriers()
    assert before == locked_state(ROOT)
