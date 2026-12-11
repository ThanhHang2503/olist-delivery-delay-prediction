"""Render publication-ready static figures from the exported EDA summaries."""

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

from src.eda.analysis import COMBINATIONS, DAYS, HOUR_BANDS, MISSING, feature_levels
from src.eda.data import FEATURES

INK, A, B, BASE, FLAG = "#24364B", "#C4542C", "#126C83", "#6988A5", "#987000"
PALETTE = LinearSegmentedColormap.from_list("olist_rates", ["#EAF6F5", "#75BFB9", "#146B72", "#12324D"])
RULE_LABELS = {"A_timestamp": "A · timestamp", "B_calendar": "B · ngày lịch"}
SHORT = {
    "purchase_hour": "Giờ", "is_weekend_order": "Cuối tuần",
    "seller_customer_distance_km": "Khoảng cách", "freight_value": "Phí vận chuyển",
    "item_count": "Số dòng hàng", "order_weight_g": "Khối lượng", "order_volume_cm3": "Thể tích",
    "late_b": "Nhãn tạm B",
}


def finish(fig, path, title):
    fig.suptitle(title, fontsize=14, fontweight="bold", color=INK)
    fig.savefig(path, dpi=240, facecolor="white", metadata={"Software": "Olist TASK 03 EDA"})
    plt.close(fig)


def axis_style(ax, ylabel=None):
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=.22, color=BASE)
    ax.set_axisbelow(True)
    for name in ("top", "right"):
        ax.spines[name].set_visible(False)


def set_group_ticks(ax, labels, rotation=0):
    ax.set_xticks(range(len(labels)), labels, rotation=rotation,
                  ha="right" if rotation else "center", fontsize=8)


def plot_rule_rates(ax, group, y_label="Tỷ lệ trễ tạm (%)", connect=True):
    x = np.arange(len(group))
    for rule, color, label, mark in (("a", A, "A · timestamp", "o"), ("b", B, "B · ngày lịch", "s")):
        ax.plot(x, group[f"late_{rule}_pct"], label=label, color=color, marker=mark, markersize=3.8,
                lw=1.4, ls="-" if connect else "none")
    flags = group["small_labeled_group"] | group["low_label_coverage"]
    if "boundary_month" in group:
        flags = flags | group["boundary_month"]
    for i in x[flags.to_numpy(dtype=bool)]:
        ax.axvspan(i-.45, i+.45, color="#F6E8BC", zorder=0)
    axis_style(ax, y_label)


def timing_overview(tables, path):
    rows = tables["overview_rules"].query("scope == 'all_orders'")
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.6), layout="constrained")
    ax = axes[0, 0]
    bars = ax.bar([0, 1], rows["late_pct"], color=[A, B], width=.5)
    labels = [f"{rate:.2f}%\n({count:,} đơn)" for rate, count in zip(rows["late_pct"], rows["late_orders"])]
    ax.bar_label(bars, labels, padding=4, fontsize=9, color=INK)
    ax.set_ylim(0, rows["late_pct"].max() * 1.35)
    set_group_ticks(ax, [RULE_LABELS[value] for value in rows["rule"]])
    ax.set_title(f"So sánh quy tắc · n có nhãn = {int(rows.iloc[0]['labeled_orders']):,}", loc="left")
    axis_style(ax, "Tỷ lệ trễ tạm (%)")
    titles = (
        ("actual_days", "Từ tạo đơn đến giao thực tế"),
        ("estimated_days", "Từ tạo đơn đến ngày hẹn"),
        ("calendar_gap_days", "Ngày giao thực tế trừ ngày hẹn"),
    )
    for ax, (metric, label) in zip((axes[0, 1], axes[1, 0], axes[1, 1]), titles):
        bins = tables["duration_histograms"].query("metric == @metric").sort_values("bin_order")
        ax.bar(range(len(bins)), bins["pct_valid"], color=B if metric == "calendar_gap_days" else BASE)
        set_group_ticks(ax, bins["group"], 32)
        valid = int(bins.iloc[0]["valid_duration_count"])
        ax.set_title(f"{label} · n = {valid:,}", loc="left")
        ax.set_xlabel("Khoảng thời gian (ngày)")
        axis_style(ax, "Tỷ trọng trong mẫu (%)")
    finish(fig, path, "Giao hàng và hai quy tắc nhãn tạm trên toàn kỳ Olist")


def time_patterns(tables, path):
    timing = tables["time_geography_rates"]
    monthly = timing.query("analysis == 'year_month'").sort_values("group")
    hourly = timing.query("analysis == 'purchase_hour'").sort_values("group")
    weekly = timing.query("analysis == 'weekday'").sort_values("group_order")
    fig = plt.figure(figsize=(13, 10.8), layout="constrained")
    grid = fig.add_gridspec(4, 2, height_ratios=[1, 1, .8, 1.2])
    counts = fig.add_subplot(grid[0, :])
    rates = fig.add_subplot(grid[1, :], sharex=counts)
    coverage = fig.add_subplot(grid[2, :], sharex=counts)
    ax_hour = fig.add_subplot(grid[3, 0])
    ax_week = fig.add_subplot(grid[3, 1])
    x = range(len(monthly))
    counts.bar(x, monthly["total_orders"], color=BASE)
    counts.set_title("Số đơn theo tháng tạo đơn", loc="left")
    axis_style(counts, "Đơn hàng")
    screened = monthly["small_labeled_group"] | monthly["low_label_coverage"] | monthly["boundary_month"]
    plotted = monthly.copy()
    plotted.loc[screened, ["late_a_pct", "late_b_pct"]] = np.nan
    plot_rule_rates(rates, plotted)
    rates.legend(loc="upper left", ncol=2, frameon=False, fontsize=8)
    rates.set_title("Tỷ lệ trễ tạm · tháng gắn cờ (nền vàng) có số liệu trong CSV", loc="left", fontsize=10)
    coverage.plot(x, monthly["coverage_pct"], color=B, marker="o", markersize=2.8)
    coverage.axhline(90, color=FLAG, ls=":", lw=1)
    coverage.set_ylim(0, 105)
    axis_style(coverage, "Độ phủ nhãn (%)")
    set_group_ticks(coverage, monthly["group"], 50)
    counts.tick_params(labelbottom=False)
    rates.tick_params(labelbottom=False)
    plot_rule_rates(ax_hour, hourly)
    hours = range(0, len(hourly), 3)
    ax_hour.set_xticks(list(hours), [hourly.iloc[i]["group"] for i in hours], fontsize=8)
    ax_hour.set_xlabel("Giờ tạo đơn (giờ ghi trong nguồn)")
    ax_hour.set_title("Theo giờ", loc="left")
    plot_rule_rates(ax_week, weekly)
    set_group_ticks(ax_week, weekly["group"])
    ax_week.set_title("Theo thứ trong tuần", loc="left")
    finish(fig, path, "Diễn biến toàn kỳ và thời điểm tạo đơn")


def geography(tables, path):
    geo = tables["time_geography_rates"]
    states = geo.query("analysis == 'customer_state'").nlargest(10, "total_orders").sort_values("total_orders")
    routes = geo.query("analysis == 'route'").sort_values("group_order")
    distance = geo.query("analysis == 'distance_group'").sort_values("group_order")
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.3), layout="constrained")
    state_count, state_rate, route_ax, distance_ax = axes.ravel()
    y = np.arange(len(states))
    state_count.barh(y, states["total_orders"], color=BASE, height=.58)
    state_count.set_yticks(y, states["group"])
    state_count.set_xlim(left=0)
    state_count.set_xlabel("Đơn hàng")
    state_count.set_title("10 bang khách hàng có nhiều đơn nhất", loc="left")
    state_count.grid(axis="x", alpha=.2)
    state_count.set_axisbelow(True)
    state_rate.scatter(states["late_a_pct"], y, color=A, label="A · timestamp", s=22)
    state_rate.scatter(states["late_b_pct"], y, color=B, label="B · ngày lịch", s=22)
    state_rate.set_yticks(y, states["group"])
    state_rate.set_xlim(left=0)
    state_rate.set_xlabel("Tỷ lệ trễ tạm (%)")
    state_rate.set_title("Cùng 10 bang, xếp theo lượng đơn", loc="left")
    state_rate.legend(loc="lower right", frameon=False, fontsize=8)
    state_rate.grid(axis="x", alpha=.2)
    plot_rule_rates(route_ax, routes, connect=False)
    set_group_ticks(route_ax, routes["group"])
    route_ax.set_title("Theo quan hệ bang khách – người bán", loc="left")
    plot_rule_rates(distance_ax, distance, connect=False)
    set_group_ticks(distance_ax, distance["group"])
    distance_ax.set_title("Theo khoảng cách địa lý lớn nhất", loc="left")
    distance_ax.set_xlabel("Nhóm khoảng cách ước tính (km), gồm nhóm thiếu")
    finish(fig, path, "Địa lý và giao trễ theo hai quy tắc tạm · nền vàng: nhóm cần thận trọng")


def feature_distributions(tables, path):
    hist = tables["feature_histograms"]
    fig, axes = plt.subplots(2, 4, figsize=(15, 8), layout="constrained")
    for ax, (feature, (title, unit)) in zip(axes.ravel(), FEATURES.items()):
        current = hist.loc[hist["feature"].eq(feature)]
        on_time = current.query("scope == 'B_on_time'").sort_values("group_order")
        late = current.query("scope == 'B_late'").sort_values("group_order")
        levels = list(dict.fromkeys([*on_time["group"], *late["group"]]))
        x = np.arange(len(levels))
        left = on_time.set_index("group").reindex(levels)["pct_scope"].fillna(0)
        right = late.set_index("group").reindex(levels)["pct_scope"].fillna(0)
        ax.bar(x-.19, left, width=.38, color=BASE, label="Đúng hạn B")
        ax.bar(x+.19, right, width=.38, color=B, label="Trễ B")
        if feature == "purchase_hour":
            selected = list(range(0, len(levels)-1, 4)) + [len(levels)-1]
            ax.set_xticks(selected, [levels[i] for i in selected], fontsize=8)
        else:
            set_group_ticks(ax, levels, 42)
        ax.set_title(title, loc="left")
        ax.set_xlabel(unit)
        axis_style(ax, "% đơn trong lớp B")
    ax = axes.ravel()[-1]
    handles, labels = axes.ravel()[0].get_legend_handles_labels()
    ax.legend(handles, labels, loc="center", frameon=False, fontsize=11)
    ax.set_axis_off()
    finish(fig, path, "Phân bố bảy ứng viên theo lớp nhãn tạm B · gồm nhóm thiếu")


def factor_rates(tables, path):
    factors = tables["feature_group_rates"].query("scope == 'all_periods'")
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), layout="constrained")
    for ax, key in zip(axes.ravel(), ("freight_value", "item_count", "order_weight_g", "order_volume_cm3")):
        current = factors.loc[factors["feature"].eq(key)].sort_values("group_order")
        plot_rule_rates(ax, current, connect=False)
        labels = [f"{g}\n n={n:,}" for g, n in zip(current["group"], current["labeled_orders"])]
        set_group_ticks(ax, labels, 28)
        ax.set_title(FEATURES[key][0], loc="left")
        ax.set_xlabel(f"Nhóm ({FEATURES[key][1]}) · n là số đơn có nhãn")
    axes[0, 0].legend(ncol=2, frameon=False, fontsize=8)
    finish(fig, path, "Tỷ lệ trễ tạm theo phí và cấu trúc hàng · nền vàng: nhóm cần thận trọng")


def combination_rates(tables, path):
    combined = tables["combined_rates"]
    fig, axes = plt.subplots(1, 3, figsize=(16, 7.8), layout="constrained")
    valid = combined["cell_both_inputs_present"] & ~combined["small_labeled_group"] & ~combined["low_label_coverage"]
    peak = combined.loc[valid, "late_b_pct"].max()
    upper = max(5, 5 * math.ceil(peak / 5)) if not np.isnan(peak) else 10
    cmap = PALETTE.with_extremes(bad="#E9EAEC")
    for ax, (name, (first, second)) in zip(axes, COMBINATIONS.items()):
        current = combined.loc[combined["analysis"].eq(name)]
        labels_y = list(DAYS) if first == "weekday" else feature_levels(first)
        labels_x = list(HOUR_BANDS) if second == "hour_band" else feature_levels(second)
        rates = current.pivot(index="group_1", columns="group_2", values="late_b_pct").reindex(index=labels_y, columns=labels_x)
        counts = current.pivot(index="group_1", columns="group_2", values="labeled_orders").reindex(index=labels_y, columns=labels_x)
        cover = current.pivot(index="group_1", columns="group_2", values="low_label_coverage").reindex(index=labels_y, columns=labels_x)
        allowed = (counts.ge(100) & cover.eq(False)).to_numpy(dtype=bool, na_value=False)
        rate_values = rates.to_numpy(dtype=float, na_value=np.nan)
        count_values = counts.to_numpy(dtype=float, na_value=np.nan)
        target = ax.imshow(np.where(allowed, rate_values, np.nan), cmap=cmap, vmin=0, vmax=upper, aspect="auto")
        for i in range(len(labels_y)):
            for j in range(len(labels_x)):
                value, count = rate_values[i, j], count_values[i, j]
                if not np.isfinite(value):
                    ax.text(j, i, "—", ha="center", va="center", color=INK)
                    continue
                ok = allowed[i, j]
                ax.text(j, i, f"{value:.1f}%{'' if ok else '*'}\n{int(count):,}",
                        ha="center", va="center", fontsize=8,
                        color="white" if ok and value > upper*.58 else INK)
        ax.set_xticks(range(len(labels_x)), labels_x, rotation=38, ha="right", fontsize=8)
        ax.set_yticks(range(len(labels_y)), labels_y, fontsize=8)
        ax.set_xlabel("Ca giờ" if second == "hour_band" else f"{SHORT[second]} ({FEATURES[second][1]})")
        ax.set_ylabel("Thứ trong tuần" if first == "weekday" else f"Khoảng cách ({FEATURES[first][1]})")
        title = f"Có hai đầu vào: {current.iloc[0]['scope_both_inputs_pct']:.1f}% số đơn"
        ax.set_title(title, loc="left", fontsize=9)
    colorbar = fig.colorbar(target, ax=axes, shrink=.65, pad=.03)
    colorbar.set_label("Tỷ lệ trễ tạm B (%)")
    finish(fig, path, "Ba đối chiếu hai yếu tố · mỗi ô ghi tỷ lệ B và số đơn có nhãn\n"
                      "* Nhóm dưới 100 nhãn hoặc độ phủ dưới 90% · — không có tỷ lệ")


def correlation_heatmap(tables, path):
    names = [*FEATURES, "late_b"]
    pairs = tables["spearman"]
    matrix = np.eye(len(names))
    for row in pairs.itertuples(index=False):
        if row.x in names and row.y in names:
            i, j = names.index(row.x), names.index(row.y)
            matrix[i, j] = matrix[j, i] = row.spearman_rho
    fig, ax = plt.subplots(figsize=(8.6, 7), layout="constrained")
    plotted = ax.imshow(matrix, cmap="RdBu_r", vmin=-1, vmax=1)
    labels = [SHORT[name] for name in names]
    ax.set_xticks(range(len(names)), labels, rotation=35, ha="right", fontsize=9)
    ax.set_yticks(range(len(names)), labels, fontsize=9)
    for i in range(len(names)):
        for j in range(len(names)):
            rho = matrix[i, j]
            ax.text(j, i, f"{rho:.2f}", ha="center", va="center", fontsize=9,
                    color="white" if abs(rho) > .62 else INK)
    fig.colorbar(plotted, ax=ax, shrink=.83, label="Hệ số Spearman ρ")
    finish(fig, path, "Tương quan Spearman theo cặp đầy đủ · toàn kỳ, nhãn tạm B")


FIGURES = (
    ("01_delivery_overview.png", timing_overview),
    ("02_time_patterns.png", time_patterns),
    ("03_geography.png", geography),
    ("04_feature_distributions.png", feature_distributions),
    ("05_factor_rates.png", factor_rates),
    ("06_combined_factors.png", combination_rates),
    ("07_spearman.png", correlation_heatmap),
)


def plot_all(tables, directory):
    directory.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.labelcolor": INK,
        "text.color": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.edgecolor": "#9BAAB8", "axes.titleweight": "bold",
    }):
        for name, plot in FIGURES:
            plot(tables, directory / name)
