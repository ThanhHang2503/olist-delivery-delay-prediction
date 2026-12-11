"""Development-only statistics and split diagram."""

import pandas as pd

from src.feature_engineering.features import ACTUAL, CANDIDATES, PURCHASE, TARGET


def labels(frame):
    count = len(frame)
    positive = int(frame[TARGET].sum())
    return {"orders": count, "late": positive, "on_time": count - positive,
            "late_rate": positive / count if count else None}


def date_bounds(frame):
    return {"first_purchase": frame[PURCHASE].min(), "last_purchase": frame[PURCHASE].max()}


def development_audits(dev, effective, boundaries, delays):
    label_rows, coverage, month_rows, sensitivity = [], [], [], []
    for idx, name in enumerate(("train", "validation")):
        nominal = dev.loc[dev.partition.eq(name)]
        selected = effective.loc[effective.partition.eq(name)]
        kept, purged = selected.loc[selected.eligible], selected.loc[~selected.eligible]
        for label, frame in (("nominal", nominal), ("effective", kept), ("purged", purged)):
            delivery_days = (frame[ACTUAL] - frame[PURCHASE]).dt.total_seconds() / 86400
            label_rows.append({
                "partition": name, "scope": label, **labels(frame), **date_bounds(frame),
                "median_delivery_days": delivery_days.median() if len(frame) else None,
                "p95_delivery_days": delivery_days.quantile(.95) if len(frame) else None,
                "max_delivery_days": delivery_days.max() if len(frame) else None,
                "share_of_nominal": len(frame) / len(nominal),
            })
            for month, group in frame.groupby(frame[PURCHASE].dt.strftime("%Y-%m")):
                month_rows.append({"partition": name, "scope": label, "purchase_month": month, **labels(group)})
            if label == "purged":
                continue
            for feature in CANDIDATES:
                values = frame[feature].dropna()
                d = frame[feature]
                if feature == "purchase_hour":
                    invalid = ~values.between(0, 23) | values.mod(1).ne(0)
                elif feature == "is_weekend_order":
                    invalid = ~values.isin([0, 1])
                elif feature == "item_count":
                    invalid = values.le(0) | values.mod(1).ne(0)
                elif feature in ("order_weight_g", "order_volume_cm3"):
                    invalid = values.le(0)
                else:
                    invalid = values.lt(0)
                coverage.append({
                    "partition": name, "scope": label, "feature": feature, "orders": len(frame),
                    "available": d.count(), "missing": d.isna().sum(), "missing_rate": d.isna().mean(),
                    "invalid": int((invalid | values.abs().eq(float("inf"))).sum()),
                    "min": values.min(), "q1": values.quantile(.25), "median": values.median(),
                    "q3": values.quantile(.75), "p95": values.quantile(.95), "max": values.max(),
                })
            complete = frame[list(CANDIDATES)].notna().all(axis=1)
            for set_name, ready in (("Set A", frame[list(CANDIDATES[:2])].notna().all(axis=1)), ("Set B", complete)):
                coverage.append({"partition": name, "scope": label, "feature": set_name, "orders": len(frame),
                                 "available": int(ready.sum()), "missing": int((~ready).sum()),
                                 "missing_rate": float((~ready).mean())})
        for n in delays:
            ready = (nominal[ACTUAL] + pd.to_timedelta(n, unit="days")).lt(boundaries[idx])
            keep = nominal.loc[ready]
            sensitivity.append({"partition": name, "delay_days": n, "nominal": len(nominal),
                                **labels(keep), "purged": int((~ready).sum()), "purged_rate": float((~ready).mean())})
    return (pd.DataFrame(label_rows), pd.DataFrame(coverage), pd.DataFrame(month_rows),
            pd.DataFrame(sensitivity))


def draw_development(figfile, split, cv, distribution, sensitivity):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates

    fig, axes = plt.subplots(2, 2, figsize=(13, 7.4), layout="constrained")
    def interval(axis, begin, end, index, color):
        axis.barh(index, max((end - begin).total_seconds() / 86400, .7),
                  left=mdates.date2num(begin), height=.46, color=color)
    for idx, row in enumerate(split.itertuples(index=False)):
        interval(axes[0, 0], row.first_purchase, row.last_purchase, idx, ("#208b7c", "#ce8d46", "#a4abbb")[idx])
    axes[0, 0].set_yticks([0, 1, 2], ["Train", "Validation", "Test khóa"])
    axes[0, 0].set_title("Phân vùng theo thời điểm đặt", loc="left")
    for i, row in enumerate(cv.itertuples(index=False)):
        interval(axes[0, 1], row.train_from, row.train_to, i, "#208b7c")
        interval(axes[0, 1], row.validation_from, row.validation_to, i, "#ce8d46")
    axes[0, 1].set_yticks(range(len(cv)), [f"Fold {i+1}" for i in range(len(cv))])
    axes[0, 1].set_title("Expanding CV trên Effective Train", loc="left")
    axes[0, 1].set_xlabel("Train hiệu lực (xanh), Validation hiệu lực (cam)")
    for axis in axes[0]:
        axis.xaxis_date()
        axis.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=7))
        axis.xaxis.set_major_formatter(mdates.DateFormatter("%m/%y"))
        axis.invert_yaxis()
        axis.grid(axis="x", alpha=.2)
    for color, (name, values) in zip(("#208b7c", "#ce8d46"), sensitivity.groupby("partition", sort=False)):
        axes[1, 0].plot(values.delay_days, values.purged_rate*100, "o-", label=name.title(), color=color)
    axes[1, 0].set(xlabel="Số ngày trễ ghi nhãn giả định", ylabel="Đơn bị purge (%)")
    axes[1, 0].set_title("Độ nhạy của Label Availability", loc="left")
    axes[1, 0].legend(frameon=False)
    d = distribution.loc[distribution.scope.isin(["nominal", "effective"])]
    axes[1, 1].bar([f"{v.partition.title()}\n{v.scope}" for v in d.itertuples()], d.late_rate*100,
                   color=["#a9d2c9", "#208b7c", "#f1cf9f", "#ce8d46"])
    axes[1, 1].set_ylabel("Tỷ lệ giao trễ (%)")
    axes[1, 1].set_title("Nhãn trên tập phát triển trước/sau purge", loc="left")
    fig.savefig(figfile, dpi=180)
    plt.close(fig)

