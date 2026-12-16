"""Export the locked EXP11–EXP15 results and check byte-for-byte replay."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from src.experimental_design.vietnam_simulation import CASES, DATA, OUTPUT, REPORTS, ROOT, require, run
from src.feature_engineering.features import CANDIDATES
from src.streamlit_core.model import load_predictor, verified_bytes
from src.streamlit_core.vietnam_input import DOMAIN_LABELS

TEAL = "#0f7480"
RED = "#b34e32"
INK = "#173344"
SAND = "#bc8a38"
CONTROL = "#3f566a"
NAMES = {
    "distance_km": "Khoảng cách (km)", "freight_vnd": "Phí vận chuyển (VND)",
    "order_weight_g": "Trọng lượng (g)", "order_volume_cm3": "Thể tích (cm³)",
    "item_count": "Số dòng mặt hàng", "purchase_hour": "Giờ đặt hàng",
    "is_weekend_order": "Loại ngày", "distance_freight": "Khoảng cách và phí", "parcel": "Quy mô kiện",
}
COLORS = [TEAL, SAND, RED, "#7d8993", "#473861"]


def save(fig, folder, name, plt):
    fig.savefig(folder / f"{name}.png", dpi=190, facecolor="white")
    plt.close(fig)


def plot(tables, cut, folder, plt):
    from matplotlib.ticker import FuncFormatter, PercentFormatter

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                         "axes.labelcolor": INK, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "axes.axisbelow": True, "grid.color": "#dce5ea",
                         "figure.constrained_layout.use": True})
    eleven, twelve, thirteen = (tables[f"{exp.lower()}_scores"] for exp in CASES)
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    labels = eleven["case_id"] + " · " + eleven["label"]
    ax.barh(labels, eleven["risk_score"], color=np.where(eleven["flagged"], RED, TEAL), height=.63)
    ax.axvline(cut, color=CONTROL, linestyle="--", label="Ngưỡng đã khóa")
    ax.invert_yaxis()
    ax.set(xlabel="Điểm nguy cơ mô phỏng", xlim=(0, max(cut, eleven["risk_score"].max()) * 1.18),
           title="EXP11 · Phản ứng của mô hình theo tám đơn giả định")
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0, symbol="%"))
    ax.grid(axis="x")
    ax.legend(loc="upper right", framealpha=1, edgecolor="white")
    save(fig, folder, "exp11_scenario_scores", plt)

    delta = twelve.pivot(index="group", columns="fx_year", values="delta_pp_vs_2026")
    flips = twelve.pivot(index="group", columns="fx_year", values="flipped_vs_2026")
    fig, ax = plt.subplots(figsize=(8.1, 4.4))
    limit = max(.01, np.abs(delta.to_numpy()).max())
    hm = ax.imshow(delta, cmap="BrBG", vmin=-limit, vmax=limit, aspect="auto")
    for i, scenario in enumerate(delta.index):
        for j, year in enumerate(delta.columns):
            value = delta.at[scenario, year]
            cell = f"{value:+.5f}".replace(".", ",") if value else "0"
            ax.text(j, i, cell + (" *" if flips.at[scenario, year] else ""),
                    ha="center", va="center", color="white" if abs(value) > .63 * limit else INK, fontsize=9)
    ax.set(xticks=range(len(delta.columns)), xticklabels=delta.columns,
           yticks=range(len(delta.index)), yticklabels=delta.index, xlabel="Mốc tỷ giá (* đổi lớp so với 2026)",
           title="EXP12 · Dịch chuyển điểm so với tỷ giá mặc định")
    fig.colorbar(hm, ax=ax, shrink=.88, label="Chênh lệch điểm phần trăm")
    save(fig, folder, "exp12_fx_delta", plt)

    singles = thirteen.loc[thirteen["label"].eq("one_at_a_time")]
    fig, axes = plt.subplots(2, 4, figsize=(12.6, 6.4), sharey=True)
    fig.suptitle("EXP13 · Độ nhạy khi thay đổi từng đặc trưng", fontweight="bold")
    for (feature, values), ax in zip(singles.groupby("group", sort=False), axes.flat):
        ax.plot(values["level"], values["risk_score"], marker="o", markersize=2.8, color=TEAL)
        ax.axhline(cut, color=CONTROL, linestyle="--", linewidth=.8)
        ax.set_title(NAMES[feature], fontsize=10)
        ax.grid(axis="y")
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
        if feature == "is_weekend_order":
            ax.set(xticks=[0, 1], xticklabels=["Ngày thường", "Cuối tuần"])
        elif feature in {"freight_vnd", "order_volume_cm3", "order_weight_g"}:
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:g}k"))
    axes.flat[-1].axis("off")
    axes.flat[-1].text(0, .73, "Đường đứt · ngưỡng đã khóa\nTrục đứng · điểm nguy cơ mô phỏng\nk · nghìn đơn vị ghi trên từng ô",
                       fontsize=10, linespacing=1.7, transform=axes.flat[-1].transAxes)
    save(fig, folder, "exp13_one_at_a_time", plt)

    joint = thirteen.loc[thirteen["label"].eq("joint")]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.7), sharey=True)
    fig.suptitle("EXP13 · Độ nhạy theo hai tổ hợp đầu vào", fontweight="bold")
    for (group, values), ax in zip(joint.groupby("group", sort=False), axes, strict=True):
        ax.plot(values["level"], values["risk_score"], marker="o", color=TEAL)
        ax.axhline(cut, color=CONTROL, linestyle="--", linewidth=.9, label="Ngưỡng đã khóa")
        ax.set(title=NAMES[group], xlabel="Khoảng cách (km)" if group == "distance_freight" else "Số dòng mặt hàng")
        ax.grid(axis="y")
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    axes[0].set_ylabel("Điểm nguy cơ mô phỏng")
    axes[1].set_xticks(joint.loc[joint["group"].eq("parcel"), "level"])
    axes[1].legend(frameon=False, loc="best")
    save(fig, folder, "exp13_joint", plt)

    counts = tables["exp14_domain_counts"]
    unique = counts.loc[counts["experiment"].eq("all") & counts["basis"].eq("unique_inputs")]
    wide = unique.pivot(index="feature", columns="status", values="fraction").loc[[*CANDIDATES, "__order__"]]
    labels = ["Giờ đặt", "Đơn cuối tuần", "Khoảng cách", "Phí vận chuyển", "Số dòng mặt hàng",
              "Trọng lượng", "Thể tích", "Toàn đơn"]
    fig, ax = plt.subplots(figsize=(9.6, 4.7))
    left = np.zeros(len(wide))
    for (state, label), color in zip(DOMAIN_LABELS.items(), COLORS, strict=True):
        fractions = wide[state].to_numpy()
        if np.any(fractions):
            ax.barh(labels, fractions, left=left, color=color, label=label, height=.63)
        left += fractions
    n = unique["denominator"].iloc[0]
    ax.set(xlabel=f"Tỷ trọng trên {n} vector đầu vào duy nhất", xlim=(0, 1),
           title="EXP14 · Vị trí đầu vào mô phỏng so với Effective Train")
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.17), ncol=2, frameon=False, fontsize=9)
    save(fig, folder, "exp14_training_domain", plt)

    routes = tables["exp15_directed_routes"]
    fig, axes = plt.subplots(1, 2, figsize=(10.7, 4.45))
    fig.suptitle("EXP15 · 1.122 tuyến có hướng từ 561 cặp tỉnh/thành", fontweight="bold")
    ax = axes[0]
    ax.scatter(routes["haversine_km"], routes["road_distance_km"], s=12, color=TEAL, alpha=.3, edgecolor="none")
    upper = routes["road_distance_km"].max() * 1.04
    ax.plot([0, upper], [0, upper], color=CONTROL, linestyle="--", linewidth=1, label="y = x")
    ax.set(xlim=(0, upper), ylim=(0, upper), xlabel="Haversine (km)", ylabel="Đường bộ OSRM (km)",
           title="Khoảng cách đường bộ và địa lý")
    ax.legend(frameon=False)
    ax.grid(alpha=.65)
    ax = axes[1]
    median = routes["detour_ratio"].median()
    ax.hist(routes["detour_ratio"], bins=np.linspace(1.0, 2.0, 26), color=TEAL, edgecolor="white")
    ax.axvline(median, color=CONTROL, linestyle="--", label=f"Trung vị {median:.3f}".replace(".", ","))
    ax.set(xlabel="Hệ số vòng đường", ylabel="Số tuyến có hướng", title="Phân phối hệ số vòng đường")
    ax.legend(frameon=False)
    ax.grid(axis="y")
    save(fig, folder, "exp15_haversine_osrm", plt)


def _materialize(root, folder, plt):
    tables, summary, cut = run(root)
    tabdir, figdir = (folder / name for name in ("tables", "figures"))
    for directory in (tabdir, figdir):
        directory.mkdir(parents=True)
    for name, table in tables.items():
        table.to_csv(tabdir / f"{name}.csv", index=False, lineterminator="\n")
    plot(tables, cut, figdir, plt)
    (folder / "run_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    return summary


def _hashes(folder):
    return {p.relative_to(folder): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def _verify_exports(root, stage):
    tabdir = stage / "tables"
    results = pd.concat([pd.read_csv(tabdir / f"{exp.lower()}_scores.csv", float_precision="round_trip") for exp in CASES])
    predictor = load_predictor(root)
    model_score = predictor.pipeline.predict_proba(results[list(CANDIDATES)])[:, 1]
    require(np.allclose(results["risk_score"], model_score, rtol=0, atol=1e-14), "CSV không khớp pipeline theo lô.")
    source = json.loads((root / REPORTS / "data_sources_manifest.json").read_bytes())
    rate_record = next(r for r in source["normalized_outputs"] if r["file"] == (DATA / "logistics_country_comparison.csv").as_posix())
    verified_bytes(root, rate_record["file"], rate_record["sha256"], rate_record["bytes"])
    source_matrix = pd.read_csv(root / DATA / "vietnam_route_matrix.csv", dtype={"origin_code": str, "destination_code": str})
    saved = pd.read_csv(tabdir / "exp15_directed_routes.csv", dtype={"origin_code": str, "destination_code": str})
    shared = ["origin_code", "destination_code", "haversine_km", "road_distance_km", "driving_duration_hours", "detour_ratio"]
    pd.testing.assert_frame_equal(source_matrix[shared], saved[shared], check_exact=True)
    figures = sorted((stage / "figures").glob("*.png"))
    require(len(figures) == 6 and all(p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") and p.stat().st_size > 25000
                                     for p in figures), "Thiếu hình PNG hoặc hình rỗng.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Repeat all five experiments and compare CSV/PNG bytes.")
    args = parser.parse_args()
    root = ROOT
    output = root / OUTPUT
    with TemporaryDirectory(prefix="vietnam-replay-", dir=root) as folder:
        stage = Path(folder)
        os.environ.setdefault("MPLCONFIGDIR", str(stage / "matplotlib"))
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        first = stage / "first"
        summary = _materialize(root, first, plt)
        _verify_exports(root, first)
        actual = _hashes(first)
        if args.verify:
            second = stage / "second"
            _materialize(root, second, plt)
            require(actual == _hashes(second), "Tái lập lần hai sai byte CSV/PNG.")
        for relative, sha in actual.items():
            target = output / relative
            require(not target.exists() or sha == hashlib.sha256(target.read_bytes()).hexdigest(),
                    f"Bằng chứng đã lưu khác bản tái lập: {relative}.")
        for relative in actual:
            target = output / relative
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((first / relative).read_bytes())
    checks = [
        ("EXP11", "membership_and_fixed_threshold", "8 đơn; cờ đúng theo ngưỡng và đóng góp tái tạo điểm"),
        ("EXP12", "only_freight_conversion_varies", "40 lượt; sáu biến giữ nguyên; FX 2026 khớp EXP11"),
        ("EXP13", "factor_controls_and_plausibility", "67 lượt; giữ biến đối chứng; kiểm tra tổ hợp kiện và tuyến–phí"),
        ("EXP14", "run_and_unique_denominators", f"{summary['total_runs']} lượt và {summary['unique_inputs']} vector duy nhất"),
        ("EXP15", "route_membership_and_raw_numbers", "1.122 tuyến khớp nguồn OSRM; 561 cặp hai chiều"),
        ("ALL", "score_export_matches_batch_and_log_odds", "115 điểm khớp suy luận theo lô và log-odds"),
        ("ALL", "local_artifacts_and_research_locks", "SHA-256 nguồn, predictor, khóa nghiên cứu và thiết kế đều khớp"),
        ("ALL", "figure_integrity", "6 hình PNG hợp lệ đi cùng các bảng kết quả") ]
    if args.verify:
        checks.append(("ALL", "byte_for_byte_replay", f"{len(actual)} tệp trùng byte qua hai lần chạy"))
    table = pd.DataFrame(checks, columns=["experiment", "check", "evidence"])
    table.insert(2, "status", "PASS")
    evidence = root / REPORTS / "vietnam_experiment_test_results.csv"
    if args.verify or not evidence.exists():
        table.to_csv(evidence, index=False, lineterminator="\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
