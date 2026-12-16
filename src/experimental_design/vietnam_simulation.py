"""Run the pre-registered Vietnam simulations against frozen, local data."""

import hashlib
import json
import math
from dataclasses import replace
from pathlib import Path

import pandas as pd
from scipy.special import expit

from src.experimental_design.run_ablation import locked_state
from src.feature_engineering.features import CANDIDATES, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, VOLUME, WEIGHT, WEEKEND
from src.streamlit_core.model import load_predictor, verified_bytes
from src.streamlit_core.vietnam_input import DOMAIN_LABELS, VietnamOrder, predict_vietnam_order, prepare_vietnam_order
from src.streamlit_core.vietnam_reference import DATA, REPORTS, load_vietnam_references

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path("results/vietnam")
DESIGN = Path("configs/vietnam_experiments.json")
DESIGN_LOCK = OUTPUT / "design_lock.json"
WHAT_IF_FIELDS = {"distance_km": DISTANCE, "freight_vnd": FREIGHT, WEIGHT: WEIGHT, VOLUME: VOLUME,
                  ITEM_COUNT: ITEM_COUNT, HOUR: HOUR, WEEKEND: WEEKEND}
CASES = ("EXP11", "EXP12", "EXP13")
ORDER_SCOPE = "__order__"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_source(root):
    spec = json.loads((root / DESIGN_LOCK).read_bytes())
    require(spec["status"] == "LOCKED_BEFORE_INFERENCE" and not spec["design_changes"], "Sai khóa thiết kế.")
    for rec in spec["design"]:
        verified_bytes(root, rec["file"], rec["sha256"])
    core = json.loads(verified_bytes(root, REPORTS / "vietnam_core_manifest.json", spec["core_manifest_sha256"]))
    require(core["status"] == "CLOSED_LOCAL" and core["research_locks"] == locked_state(root),
            "Hồ sơ nghiệm thu hoặc khóa nghiên cứu không khớp.")
    for rec in core["verified_inputs"] + core["artifacts"] + core["reference_manifests"]:
        verified_bytes(root, rec["file"], rec["sha256"], rec["bytes"])
    design = json.loads((root / DESIGN).read_bytes())
    predictor = load_predictor(root)
    require(predictor.threshold == design["threshold"] and design["model"] == core["model"]["candidate"]
            and design["fx_years"] == [2016, 2017, 2018, 2024, 2026], "Cấu hình khóa không khớp.")
    return design, load_vietnam_references(root), predictor


def scenario_orders(design):
    for record in design["scenarios"]:
        info = {key: record[key] for key in ("id", "label", "fee_basis")}
        yield info, VietnamOrder(**{k: v for k, v in record.items() if k not in info})


def what_if_orders(design):
    base = VietnamOrder(**design["what_if_base"])
    for field, levels in design["one_at_a_time"].items():
        for level in levels:
            match field:
                case "purchase_hour":
                    order = replace(base, purchase_time=f"{level:02d}:00")
                case "is_weekend_order":
                    order = replace(base, purchase_date=design["weekend_date"] if level else base.purchase_date)
                case _:
                    order = replace(base, **{field: level})
            yield "one_at_a_time", field, level, order
    pairs = design["joint_distance_freight"]
    require(all(a[0] < b[0] and a[1] < b[1] for a, b in zip(pairs, pairs[1:])), "Dãy khoảng cách–phí sai thiết kế.")
    for distance, fee in pairs:
        yield "joint", "distance_freight", distance, replace(base, distance_km=distance, freight_vnd=fee)
    density_min, density_max = design["joint_parcel_density_g_per_cm3"]
    for count, weight, volume in design["joint_parcel"]:
        require(weight == 500 * count and volume == 2500 * count and density_min <= weight / volume <= density_max,
                "Tổ hợp kiện sai giả định.")
        yield "joint", "parcel", count, replace(base, item_count=count, order_weight_g=weight, order_volume_cm3=volume)


def _run_case(refs, predictor, order, *, experiment, case_id, group, level=None, year=2026, label=None, fee_basis=None):
    rate = None if year == 2026 else refs.rate_history[year]["vnd_per_brl"]
    prepared = prepare_vietnam_order(refs, order, vnd_per_brl=rate)
    result = predict_vietnam_order(predictor, prepared)
    inputs = prepared.model_inputs()
    identifier = hashlib.sha256(json.dumps(list(inputs.values()), allow_nan=False).encode("ascii")).hexdigest()
    row = {"experiment": experiment, "case_id": case_id, "group": group, "level": level, "label": label,
           "distance_method": order.distance_method, "origin_code": order.origin_code,
           "destination_code": order.destination_code, "purchase_date": order.purchase_date,
           "purchase_time": order.purchase_time, "freight_vnd": order.freight_vnd, "fee_basis": fee_basis,
           "fx_year": year, "fx_type": refs.rate_history[year]["rate_type"], "input_id": identifier, **inputs,
           "risk_score": result.risk_score, "official_threshold": result.threshold, "flagged": result.flagged,
           "classification": result.classification, "intercept": result.intercept, "domain_status": result.domain_status,
           "osrm_reference_status": result.route_reference_status,
           "osrm_road_distance_km": result.route.road_distance_km if result.route else None,
           "osrm_driving_duration_hours": result.route.driving_duration_hours if result.route else None,
           "osrm_detour_ratio": result.route.detour_ratio if result.route else None}
    notes = "^".join(result.warnings)
    detail = [{"experiment": experiment, "case_id": case_id, "input_id": identifier, "feature": x.feature,
               "log_odds_contribution": x.log_odds_contribution, "direction": x.direction,
               "display_value": x.value, "imputed": x.imputed} for x in result.explanation]
    checks = [{"experiment": experiment, "case_id": case_id, "group": group, "input_id": identifier,
               "feature": x.feature, "status": x.status, "warning": x.message if x.status != "within_p01_p99" else ""}
              for x in result.checks]
    checks.append({"experiment": experiment, "case_id": case_id, "group": group, "input_id": identifier,
                   "feature": ORDER_SCOPE, "status": result.domain_status, "warning": notes})
    return row, detail, checks


def _scores(refs, predictor, design):
    rows, detail, checks = [], [], []

    def capture(order, **metadata):
        row, contributions, domains = _run_case(refs, predictor, order, **metadata)
        rows.append(row)
        detail.extend(contributions)
        checks.extend(domains)

    for info, order in scenario_orders(design):
        capture(order, experiment="EXP11", case_id=info["id"], group=info["id"], label=info["label"],
                fee_basis=info["fee_basis"])
        for year in design["fx_years"]:
            capture(order, experiment="EXP12", case_id=f"{info['id']}-{year}", group=info["id"], year=year,
                    label=info["label"], fee_basis=info["fee_basis"])
    for kind, group, level, order in what_if_orders(design):
        capture(order, experiment="EXP13", case_id=f"{group}-{level}", group=group, level=level, label=kind)
    return pd.DataFrame(rows), pd.DataFrame(detail), pd.DataFrame(checks)


def _exp12(fx, baseline):
    fx = fx.merge(baseline[["group", "risk_score", "flagged"]], on="group", suffixes=("", "_2026"), validate="many_to_one")
    fx["delta_pp_vs_2026"] = (fx["risk_score"] - fx["risk_score_2026"]) * 100
    fx["flipped_vs_2026"] = fx["flagged"].ne(fx["flagged_2026"])
    by_year = fx.groupby(["fx_year", "fx_type"], as_index=False).agg(
        scenarios=("case_id", "size"), flips=("flipped_vs_2026", "sum"),
        mean_delta_pp=("delta_pp_vs_2026", "mean"), max_abs_delta_pp=("delta_pp_vs_2026", lambda x: x.abs().max()))
    by_year["flip_fraction"] = by_year["flips"] / by_year["scenarios"]
    by_case = fx.groupby("group", as_index=False).agg(min_score=("risk_score", "min"),
                                                   max_score=("risk_score", "max"),
                                                   n_fx_references=("case_id", "size"),
                                                   n_flips_vs_2026=("flipped_vs_2026", "sum"))
    by_case["span_pp"] = 100 * (by_case["max_score"] - by_case["min_score"])
    return fx, by_year, by_case


def _exp13(what_if, contributions, base):
    anchor_id = f"distance_km-{base['distance_km']}"
    anchor = what_if.set_index("case_id").loc[anchor_id]
    what_if["delta_pp_vs_base"] = (what_if["risk_score"] - anchor["risk_score"]) * 100
    what_if["flipped_vs_base"] = what_if["flagged"].ne(anchor["flagged"])
    anchor_detail = contributions.loc[contributions["case_id"].eq(anchor_id)].set_index("feature")
    contributions["delta_log_odds_vs_base"] = (contributions["log_odds_contribution"]
                                                - contributions["feature"].map(anchor_detail["log_odds_contribution"]))
    by_group = []
    for (kind, group), frame in what_if.groupby(["label", "group"], sort=False):
        ordered = frame.sort_values("level")
        scores = ordered["risk_score"]
        by_group.append({"kind": kind, "group": group, "n_levels": len(ordered),
                         "score_min": scores.min(), "score_max": scores.max(),
                         "span_pp": 100 * (scores.max() - scores.min()),
                         "first_to_last_pp": (scores.iloc[-1] - scores.iloc[0]) * 100,
                         "flips_vs_base": int(ordered["flipped_vs_base"].sum()),
                         "monotonic_direction": "increasing" if scores.is_monotonic_increasing and scores.nunique() > 1
                         else "decreasing" if scores.is_monotonic_decreasing and scores.nunique() > 1
                         else "constant" if scores.nunique() == 1 else "non_monotonic"})
    return what_if, contributions, pd.DataFrame(by_group)


def domain_counts(checks):
    """Count every state explicitly, by exposure and deduplicated model input."""
    out = []
    scopes = [("all", "all", checks), *((exp, "all", checks.loc[checks["experiment"].eq(exp)]) for exp in CASES),
              *((exp, group, subset) for (exp, group), subset in checks.groupby(["experiment", "group"], sort=False))]
    for experiment, group, subset in scopes:
        for mode, data in (("runs", subset), ("unique_inputs", subset.drop_duplicates(["feature", "input_id"]))):
            for field, rows in data.groupby("feature", sort=False):
                counts = rows["status"].value_counts()
                for state in DOMAIN_LABELS:
                    count = int(counts.get(state, 0))
                    out.append({"experiment": experiment, "group": group, "basis": mode, "feature": field,
                                "status": state, "count": count, "denominator": len(rows), "fraction": count / len(rows)})
    return pd.DataFrame(out)


def _exp15(refs, design):
    routes = []
    for (a, b), route in refs.routes.items():
        require(route.status == "OK", f"Trạng thái tuyến đã nghiệm thu không khớp tại {a} → {b}.")
        routes.append({"origin_code": a, "destination_code": b,
                       "origin_name": refs.provinces[a].name, "destination_name": refs.provinces[b].name,
                       "haversine_km": route.haversine_km, "road_distance_km": route.road_distance_km,
                       "driving_duration_hours": route.driving_duration_hours, "detour_ratio": route.detour_ratio,
                       "excess_km": route.road_distance_km - route.haversine_km,
                       "relative_excess_pct": 100 * (route.road_distance_km / route.haversine_km - 1),
                       "osm_snapshot_date": route.osm_snapshot_date, "osrm_version": route.osrm_version})
    directed = pd.DataFrame(routes)
    paired_rows = []
    lookup = directed.set_index(["origin_code", "destination_code"])
    for a, b in lookup.index:
        if a < b:
            f, r = lookup.loc[(a, b)], lookup.loc[(b, a)]
            paired_rows.append({"province_a": a, "province_b": b, "province_a_name": f["origin_name"],
                                "province_b_name": f["destination_name"], "haversine_km": f["haversine_km"],
                                "road_a_b_km": f["road_distance_km"], "road_b_a_km": r["road_distance_km"],
                                "drive_a_b_hours": f["driving_duration_hours"], "drive_b_a_hours": r["driving_duration_hours"],
                                "road_abs_gap_km": abs(f["road_distance_km"] - r["road_distance_km"]),
                                "road_abs_gap_pct_of_shorter": 100 * abs(f["road_distance_km"] - r["road_distance_km"])
                                / min(f["road_distance_km"], r["road_distance_km"]),
                                "drive_abs_gap_minutes": 60 * abs(f["driving_duration_hours"] - r["driving_duration_hours"])})
    pairs = pd.DataFrame(paired_rows)
    n = design["route_extremes_each_tail"]
    ranked = pd.concat([directed.nlargest(n, "detour_ratio").assign(tail="largest"),
                        directed.nsmallest(n, "detour_ratio").assign(tail="smallest")], ignore_index=True)
    asymmetry = pd.concat([pairs.nlargest(n, "road_abs_gap_km").assign(metric="road_abs_gap_km"),
                           pairs.nlargest(n, "drive_abs_gap_minutes").assign(metric="drive_abs_gap_minutes")],
                          ignore_index=True)
    fields = ("haversine_km", "road_distance_km", "excess_km", "relative_excess_pct", "detour_ratio",
              "driving_duration_hours")
    desc = pd.concat([directed[list(fields)].describe(percentiles=[.05, .5, .95]).T,
                      pairs[["road_abs_gap_km", "road_abs_gap_pct_of_shorter", "drive_abs_gap_minutes"]]
                      .describe(percentiles=[.05, .5, .95]).T]).drop(columns=["mean", "std"])
    desc = desc.rename_axis("metric").reset_index()
    correlations = [{"method": method, "n_directed_rows": len(directed), "n_unordered_pairs": len(pairs),
                     "correlation": directed["haversine_km"].corr(directed["road_distance_km"], method=method)}
                    for method in ("pearson", "spearman")]
    return directed, pairs, ranked, asymmetry, desc, pd.DataFrame(correlations)


def verify(tables, design, refs):
    """Check invariants independently of presentation and retain pass evidence."""
    scores = pd.concat([tables[f"{exp.lower()}_scores"] for exp in CASES])
    checks = tables["exp14_case_domain"]
    eleven, twelve, thirteen = (tables[f"{exp.lower()}_scores"] for exp in CASES)
    size_map = dict(scores.groupby("experiment").size().items())
    require(size_map == {"EXP11": 8, "EXP12": 40, "EXP13": 67} and scores["risk_score"].between(0, 1).all()
            and scores["flagged"].eq(scores["risk_score"].ge(design["threshold"])).all(), "Membership hoặc cờ điểm sai.")
    fixes = [c for c in CANDIDATES if c != FREIGHT]
    for row in eleven.itertuples(index=False):
        target = twelve.loc[twelve["group"].eq(row.group)]
        require(target["fx_year"].tolist() == design["fx_years"] and
                target[fixes].eq([getattr(row, k) for k in fixes]).all().all() and
                target.loc[target["fx_year"].eq(2026), "risk_score"].item() == row.risk_score
                and target["freight_vnd"].eq(row.freight_vnd).all(), "EXP12 thay đổi biến ngoài tỷ giá.")
    base = thirteen.set_index("case_id").loc[f"distance_km-{design['what_if_base']['distance_km']}"]
    for row in thirteen.itertuples(index=False):
        allowed = ({WHAT_IF_FIELDS[row.group]} if row.label == "one_at_a_time" else
                   {DISTANCE, FREIGHT} if row.group == "distance_freight" else {ITEM_COUNT, WEIGHT, VOLUME})
        require(all(getattr(row, k) == base[k] for k in set(CANDIDATES) - allowed), "EXP13 thay đổi biến kiểm soát.")
    for exp in CASES:
        name = exp.lower()
        result = tables[f"{name}_scores"].set_index("case_id")
        detail = tables[f"{name}_contributions"]
        require(len(detail) == 7 * len(result) and not detail.duplicated(["case_id", "feature"]).any(),
                "Số dòng đóng góp không khớp.")
        for case_id, rows in detail.groupby("case_id"):
            row = result.loc[case_id]
            require(set(rows["feature"]) == set(CANDIDATES)
                    and math.isclose(expit(row["intercept"] + math.fsum(rows["log_odds_contribution"])),
                                     row["risk_score"], rel_tol=0, abs_tol=1e-14), "Sai tái tạo log-odds.")
    unique = scores[list(CANDIDATES)].drop_duplicates()
    require(len(unique) == scores["input_id"].nunique() and len(checks) == len(scores) * 8
            and (checks.groupby(["input_id", "feature"])["status"].nunique() == 1).all(), "Sai khóa vector EXP14.")
    counts = tables["exp14_domain_counts"]
    for (exp, group, mode, feature), group_counts in counts.groupby(["experiment", "group", "basis", "feature"]):
        s = scores if exp == "all" else scores.loc[scores["experiment"].eq(exp)]
        s = s if group == "all" else s.loc[s["group"].eq(group)]
        expected = len(s) if mode == "runs" else len(s[list(CANDIDATES)].drop_duplicates())
        require(set(group_counts["denominator"]) == {expected} and group_counts["count"].sum() == expected,
                f"Sai mẫu số EXP14 tại {exp}/{group}/{mode}/{feature}.")
    directed, pairs = tables["exp15_directed_routes"], tables["exp15_unordered_pairs"]
    require(len(directed) == 1122 and len(pairs) == 561 and
            set(zip(directed["origin_code"], directed["destination_code"])) == set(refs.routes)
            and not directed.duplicated(["origin_code", "destination_code"]).any()
            and set(pairs["province_a"] + pairs["province_b"]) == {min(a, b) + max(a, b) for a, b in refs.routes},
            "Sai membership EXP15.")
    return {"runs": size_map, "total_runs": len(scores), "unique_inputs": len(unique),
            "unique_inputs_by_exp": dict(scores.groupby("experiment")["input_id"].nunique().items()),
            "directed_routes": len(directed), "unordered_route_pairs": len(pairs)}


def run(root):
    design, refs, predictor = check_source(root)
    scores, details, domain = _scores(refs, predictor, design)
    slices = [scores.loc[scores["experiment"].eq(name)].copy() for name in CASES]
    detail = {f"{exp.lower()}_contributions": details.loc[details["experiment"].eq(exp)].copy() for exp in CASES}
    eleven, twelve, thirteen = slices
    twelve, fx_year, fx_scenario = _exp12(twelve, eleven)
    thirteen, detail["exp13_contributions"], what_if = _exp13(thirteen, detail["exp13_contributions"], design["what_if_base"])
    routes, pairs, ranked, asymmetry, desc, cor = _exp15(refs, design)
    tables = {"exp11_scores": eleven, "exp12_scores": twelve, "exp12_by_year": fx_year,
              "exp12_by_scenario": fx_scenario, "exp13_scores": thirteen, "exp13_effects": what_if,
              "exp14_case_domain": domain, "exp14_domain_counts": domain_counts(domain),
              "exp15_directed_routes": routes, "exp15_unordered_pairs": pairs, "exp15_detour_extremes": ranked,
              "exp15_direction_extremes": asymmetry, "exp15_distribution": desc, "exp15_correlation": cor, **detail}
    verified = verify(tables, design, refs)
    return tables, verified, predictor.threshold
