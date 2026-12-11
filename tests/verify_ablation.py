"""Verify TASK 13 artifacts using only archived results and the development prefix."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from PIL import Image

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.preprocessing import positive_probability
from src.experimental_design.run_ablation import (
    DESTINATION, REMOVED, REUSE, _assess, _context, _features, _reusable, locked_state,
)
from src.experimental_design.selection_review import csv_frame
from src.experimental_design.what_if import MIN_CHANGE, PHYSICAL, PRODUCT, RELATIVE_MATCH, SCENARIOS, TRANSPORT
from src.feature_engineering.features import CANDIDATES, DISTANCE, FREIGHT, HOUR, ITEM_COUNT, ORDER_ID, TARGET, WEEKEND
from src.training.default_models import read_json


def verify():
    root = Path.cwd()
    base = root / DESTINATION
    manifest = read_json(base / "manifest.json")
    config, selection, train, validation, identity = _context(root)
    assert manifest["status"] == "PASS_PENDING_APPROVAL"
    assert all(manifest[key] == value for key, value in {**identity, **locked_state(root)}.items())
    refs = manifest["artifacts"]
    assert len(refs) == len({ref["file"] for ref in refs}) == 18
    assert {ref["file"] for ref in refs} == {
        path.relative_to(root).as_posix() for path in base.rglob("*")
        if path.is_file() and path != base / "manifest.json"
    }
    for ref in refs:
        path = root / ref["file"]
        assert path.stat().st_size == ref["bytes"] and file_digest(path) == ref["sha256"]
        if path.suffix == ".png":
            with Image.open(path) as image:
                image.verify()
        if path.suffix == ".csv" and ref["visibility"] == "aggregate":
            assert ORDER_ID not in pd.read_csv(path, nrows=0).columns

    existing = {ab: _reusable(root, selection, config, identity, train, validation, *candidate, _features(REMOVED[ab]))
                for ab, candidate in REUSE.items()}
    log = read_json(base / "experiment_log.json")
    assert {entry["configuration"]: entry["fit_count"] for entry in log if entry["experiment"] == "EXP-06"} == {
        "AB-01": 0, "AB-02": 1, "AB-03": 1, "AB-04": 1, "AB-05": 0
    }
    assert manifest["new_fits"] == 3
    assert selection["configurations"]["LR-B"]["official_threshold"] == .07923154557075505
    assert selection["configurations"]["LR-A"]["official_threshold"] == .0682172411590179
    expected_params = existing["AB-01"][0].named_steps["model"].get_params()
    metrics = csv_frame(base / "tables/metrics.csv").set_index(["ablation", "mode"])
    assert len(metrics) == 10 and metrics.index.is_unique
    for ab, removed in REMOVED.items():
        features = list(_features(removed))
        csv = csv_frame(base / f"private/{ab}_validation_scores.csv")
        assert validation.rows[ORDER_ID].equals(csv[ORDER_ID])
        assert np.array_equal(csv[TARGET], validation.rows[TARGET])
        pipeline = existing[ab][0] if ab in existing else joblib.load(base / f"artifacts/{ab}.joblib")
        prep = pipeline.named_steps["preprocess"]
        assert pipeline.named_steps["model"].get_params() == expected_params
        assert set(prep.get_feature_names_out()) == set(features) and prep.feature_names_in_.tolist() == features
        for label, fitted, columns in prep.transformers_:
            if label == "numeric_scaled":
                assert np.allclose(fitted.named_steps["impute"].statistics_, train.rows[columns].median())
                assert np.all(fitted.named_steps["scale"].n_samples_seen_ == len(train.rows))
            elif label == "unscaled":
                assert np.allclose(fitted.statistics_, train.rows[columns].median())
        scores = positive_probability(pipeline, validation.rows[features])
        assert np.allclose(scores, csv["score"], atol=1e-14, rtol=0)
        for mode, result in _assess(validation, csv["score"]).items():
            row = metrics.loc[ab, mode]
            assert row.samples == len(csv) and row.features == len(features)
            assert all(np.isclose(row[key], value, atol=1e-14, rtol=0) for key, value in result.items())
    table = csv_frame(base / "tables/delta_ap.csv").set_index("ablation")
    observed = metrics.xs("max_f1_development", level="mode")["ap"]
    assert np.allclose(table["ap"], observed) and np.allclose(table["delta_ap_vs_full"], observed - observed["AB-01"])

    cases = csv_frame(base / "private/what_if_cases.csv")
    assert len(cases) == manifest["what_if_cases"] and not cases.duplicated(["anchor", "scenario", "direction"]).any()
    summaries = csv_frame(base / "tables/what_if_summary.csv").set_index(["scenario", "direction"])
    bounds = csv_frame(base / "tables/what_if_train_bounds.csv").set_index("quantile")
    assert len(summaries) == 12 and summaries["matched"].sum() == len(cases)
    before = cases[[f"before_{name}" for name in CANDIDATES]].set_axis(CANDIDATES, axis=1)
    after = cases[[f"after_{name}" for name in CANDIDATES]].set_axis(CANDIDATES, axis=1)
    for frame in (before, after):
        assert frame[list(PHYSICAL)].ge(bounds.loc[.01]).all().all()
        assert frame[list(PHYSICAL)].le(bounds.loc[.99]).all().all()
        assert frame[ITEM_COUNT].ge(1).all() and frame[ITEM_COUNT].mod(1).eq(0).all()
        assert frame[HOUR].between(0, 23).all() and frame[WEEKEND].isin([0, 1]).all()
    main = existing["AB-01"][0]
    assert np.allclose(positive_probability(main, before), cases["score_before"], rtol=0, atol=1e-14)
    assert np.allclose(positive_probability(main, after), cases["score_after"], rtol=0, atol=1e-14)
    assert np.allclose(cases["score_after"] - cases["score_before"], cases["delta_score"], rtol=0, atol=1e-14)
    physical = train.rows.dropna(subset=list(PHYSICAL))
    observed_transport = set(physical[list(TRANSPORT)].itertuples(index=False, name=None))
    observed_cart = physical.groupby([*PRODUCT, FREIGHT])[DISTANCE]
    observed_times = set(train.rows[[HOUR, WEEKEND]].itertuples(index=False, name=None))
    for (name, direction), group in cases.groupby(["scenario", "direction"]):
        affected = SCENARIOS[name]
        unchanged = [name for name in CANDIDATES if name not in affected]
        assert before.loc[group.index, unchanged].equals(after.loc[group.index, unchanged])
        first, last = before.loc[group.index], after.loc[group.index]
        focus = (ITEM_COUNT,) if name == "basket_and_freight" else affected
        for field in focus:
            assert (direction * (last[field] - first[field]) >= MIN_CHANGE.get(field, 1)).all()
        if name in ("distance", "transport"):
            assert set(last[list(TRANSPORT)].itertuples(index=False, name=None)) <= observed_transport
        if name in ("hour", "weekday_weekend"):
            assert set(last[[HOUR, WEEKEND]].itertuples(index=False, name=None)) <= observed_times
        if name == "freight":
            for distance, fee in last[list(TRANSPORT)].itertuples(index=False, name=None):
                assert ((physical.loc[physical[FREIGHT].eq(fee), DISTANCE] - distance).abs()
                        <= max(5., RELATIVE_MATCH * distance)).any()
        if name == "basket_and_freight":
            for values in last[[*PRODUCT, FREIGHT, DISTANCE]].itertuples(index=False, name=None):
                distance = values[-1]
                assert (observed_cart.get_group(values[:-1]).sub(distance).abs()
                        <= max(5., RELATIVE_MATCH * distance)).any()
        row = summaries.loc[name, direction]
        assert row.matched == len(group) and row.matched <= row.eligible <= row.anchors == 400
        assert np.isclose(row.matched / row.eligible, row.match_rate)
        assert np.isclose(row.median_delta, group["delta_score"].median(), atol=1e-14, rtol=0)
    print(f"PASS: 18 artifact hashes, 5 configurations, 10 metric rows, {len(cases)} What-if pairs, locked seals.")


if __name__ == "__main__":
    verify()
