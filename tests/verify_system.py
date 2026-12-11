"""Read-only TASK 17 integrity, development reproduction and publication checks."""

import argparse
import ast
import csv
import json
import re
import struct
import subprocess
import sys
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_processing.run_data_preparation import file_digest
from src.experimental_design.build_streamlit_ui_data import (
    BINS, UI_CUTOFFS, build_groups, train_groups, validation_results,
)
from src.experimental_design.run_ablation import _context, locked_state
from src.feature_engineering.features import CANDIDATES, TARGET
from src.streamlit_core.model import load_predictor
from src.streamlit_core.ui_data import GROUPS, POOL, TABLES, model_comparison, read_manifest, read_table
from src.streamlit_core.ui_locale import normalize_csv

JSON_INVENTORIES = (
    "results/final_test/result_manifest.json", "results/error_analysis/analysis_manifest.json",
    "results/ablation/manifest.json", "results/explainability/manifest.json",
    "results/streamlit_core/manifest.json", "results/streamlit_ui/manifest.json",
)
CSV_INVENTORIES = (
    "results/data_profile/dataset_manifest.csv", "results/data_preparation/tables/clean_dataset_manifest.csv",
    "results/feature_engineering/tables/feature_dataset_manifest.csv", "results/baseline/tables/baseline_manifest.csv",
    "results/default_models/tables/artifact_manifest.csv", "results/tuning/tables/artifact_manifest.csv",
)
SECRET = re.compile(
    r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----|\bAKIA[A-Z0-9]{16}\b"
    r"|\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{28,}\b"
    r"|\bsk-(?:proj-)?[A-Za-z0-9_-]{22,}\b"
    r"|(?i:password|api[_-]?key|access[_-]?token|client[_-]?secret)[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_+/=-]{16,}[\"']"
)
LOCAL_PATH = re.compile(r"(?i)[A-Z]:[\\/]+Users[\\/]+[^\\/\r\n\"']+")
IDENTIFIER = re.compile(r"(?m)(?:^|[,;])[0-9a-f]{32}(?=[,;\r\n]|$)")
PRIVATE_COLUMNS = {
    "order_id", "customer_id", "customer_unique_id", "seller_id", "review_comment_message",
    "geolocation_lat", "geolocation_lng",
}
TEXT_SUFFIXES = {".csv", ".json", ".jsonl", ".md", ".toml", ".txt", ".py", ".html", ".ps1"}
METADATA_ONLY = {
    "data/splits/nominal_membership.csv", "data/splits/test_membership.csv",
}
PROTECTED_PREFIXES = ("results/final_test/predictions/", "results/error_analysis/diagnostic_access/private/")


def load(path):
    return json.loads((ROOT / path).read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_ignore(names):
    output = subprocess.run(["git", "check-ignore", "--stdin", "-z"], cwd=ROOT,
                            input=("\0".join(sorted(names)) + "\0").encode("utf-8"),
                            capture_output=True, check=False)
    ignored = set(output.stdout.decode("utf-8").split("\0"))
    require(set(names) <= ignored, f"Local files visible in Git: {sorted(set(names) - ignored)}")


def verify_inventory():
    checks, local, sealed = {}, set(), set()

    def verify(name, digest, size=None, visibility=None):
        name = Path(name).as_posix()
        path = ROOT / name
        require(path.resolve().is_relative_to(ROOT) and path.is_file(), f"Missing or external file: {name}")
        require(size is None or path.stat().st_size == int(size), f"Size differs: {name}")
        if visibility == "local":
            local.add(name)
        if name in METADATA_ONLY or name.startswith(PROTECTED_PREFIXES):
            sealed.add(name)
        else:
            if name not in checks:
                checks[name] = file_digest(path)
            require(checks[name] == digest, f"Integrity differs: {name}")

    for inventory in CSV_INVENTORIES:
        with (ROOT / inventory).open(encoding="utf-8-sig", newline="") as stream:
            for entry in csv.DictReader(stream):
                path = entry["file"]
                if inventory.endswith("data_profile/dataset_manifest.csv"):
                    path = f"data/raw_data/{path}"
                visibility = "local" if path.startswith("data/") else entry.get("visibility")
                verify(path, entry["sha256"], entry["bytes"], visibility)
    for inventory in JSON_INVENTORIES:
        for entry in load(inventory)["artifacts"]:
            verify(entry["file"], entry["sha256"], entry.get("bytes"), entry.get("visibility"))
    ui_approval = load("docs/task_reports/task_16/approval.json")
    verify("results/streamlit_ui/manifest.json", ui_approval["streamlit_ui_manifest_sha256"])
    for file, digest in load("data/splits/split_manifest.json")["artifacts"].items():
        verify(file, digest, visibility="local" if file.startswith("data/splits/") else None)
    for inventory in ("results/default_models/approval.json", "results/tuning/approval.json"):
        for file, digest in load(inventory)["protected_evidence"].items():
            verify(file, digest)
    tuning = load("results/tuning/approval.json")
    entries = sorted(path.relative_to(ROOT).as_posix()
                     for key in ("trials", "holdout_runs")
                     for path in (ROOT / "results" / "tuning" / key).rglob("*.json"))
    journal = "".join(f"{file} {file_digest(ROOT / file)}\n" for file in entries).encode("utf-8")
    require(len(entries) == tuning["journal_files"] and sha256(journal).hexdigest() == tuning["journal_sha256"],
            "The archived tuning journal differs")
    receipt = load("results/error_analysis/diagnostic_access/snapshot_manifest.json")
    verify(receipt["snapshot"], receipt["snapshot_sha256"], visibility="local")
    selection = load("model_selection_manifest.json")
    for candidate in selection["configurations"].values():
        verify(candidate["source_manifest"], candidate["source_manifest_sha256"])
        for entry in candidate["artifacts"].values():
            if entry.get("status") == "not_applicable":
                continue
            verify(entry["file"], entry["sha256"], entry["bytes"], entry.get("visibility"))
    for entry in read_manifest(ROOT)["tables"].values():
        verify(entry["file"], entry["sha256"], entry["bytes"], entry["visibility"])
    check_ignore(local | sealed | {"docs/references/DangKyDeTai.docx",
                                 "docs/references/Vietnamese Data Analysis Project.png",
                                 ".venv/pyvenv.cfg", ".python-runtime/test.exe", ".env", ".streamlit/secrets.toml",
                                 "data/splits/test_access_policy.json"})
    return {"hashes_verified": len(checks), "tuning_journal_files": len(entries), "sealed_files_metadata_only": len(sealed),
            "local_artifacts_ignored": len(local | sealed), "research_locks": locked_state(ROOT)}


def verify_display_and_reproduction():
    _, selection, train, validation, identity = _context(ROOT)
    filled, missing, outcomes, source = validation_results(ROOT, selection, validation.rows, identity)
    state = read_manifest(ROOT)
    require(source == state["validation_predictions"] and source["kind"] == "archived_validation_predictions",
            "Effective Validation prediction provenance differs")
    bins = train_groups(train.rows)
    approved = pd.read_csv(ROOT / BINS)
    require(bins == {rec.feature: (rec.method, json.loads(rec.cutoffs_or_levels)) for rec in approved.itertuples()},
            "Original Train bins differ")
    bins.update({key: ("quartiles", cutoffs) for key, cutoffs in UI_CUTOFFS.items()})
    for path, frame in (
        (GROUPS, build_groups(filled, missing, outcomes, bins)),
        (POOL, train.rows[list(CANDIDATES)].dropna()),
    ):
        encoded = frame.to_csv(index=False, lineterminator="\n").encode("utf-8")
        require(sha256(encoded).hexdigest() == file_digest(ROOT / path), f"Reproduction differs: {path.name}")

    groups = read_table(ROOT, state, GROUPS)
    sums = groups.groupby(["feature_x", "feature_y"])[["n", "late", "flagged", "tp", "score_sum"]].sum()
    require(len(sums) == 28, "Expected 28 combinations")
    require(((sums["n"] == len(outcomes)) & (sums["late"] == outcomes[TARGET].sum())
             & (sums["flagged"] == source["flagged"]) & (sums["tp"] == source["true_positive"])).all(),
            "Grouped display denominators differ")
    n = len(outcomes)
    actual, forecast, mean = outcomes[TARGET].sum() / n, source["flagged"] / n, source["mean_score"]
    for col, ratios in (("late_rate", groups.late / groups.n), ("prediction_rate", groups.flagged / groups.n),
                        ("mean_score", groups.score_sum / groups.n)):
        np.testing.assert_allclose(groups[col], ratios, rtol=0, atol=1e-14)
    np.testing.assert_allclose(sums["score_sum"] / n, mean, rtol=0, atol=1e-14)

    main = model_comparison(ROOT, state, "B").set_index("model_id").loc["LR-B"]
    saved = read_table(ROOT, state, TABLES["errors"]).query("model_id == 'LR-B'").iloc[0]
    require(main.test_ap == saved.ap and main.test_recall == saved.recall, "Overview and saved Test aggregates differ")
    model = load_predictor(ROOT)
    payloads = [normalize_csv((ROOT / "examples" / name).read_bytes(), require_order_time=True)
                for name in ("du_bao_mau_vi.csv", "prediction_sample_en.csv")]
    require(payloads[0] == payloads[1], "VI/EN prediction samples differ")
    batch = model.predict_csv(payloads[0]).scores
    scores = []
    for order in batch.to_dict("records"):
        single = model.predict_one({name: order[name] for name in CANDIDATES}).scores.iloc[0]
        require(single.flagged_at_official_threshold == order["flagged_at_official_threshold"], "Single/batch flag differs")
        scores.append(abs(single.risk_score - order["risk_score"]))
    require(max(scores) <= 1e-14, "Single/batch risk score differs")
    return {
        "train_orders": len(train.rows), "validation_orders": n,
        "actual_late": int(outcomes[TARGET].sum()), "predicted_late": source["flagged"],
        "actual_delay_rate": float(actual), "predicted_delay_rate": forecast, "mean_risk_score": mean,
        "validation_ap": main.validation_ap, "saved_test_ap": main.test_ap, "threshold": model.threshold,
        "group_combinations": len(sums), "group_rows": len(groups), "reproduced_files": [GROUPS.as_posix(), POOL.as_posix()],
        "single_batch_orders": len(batch), "single_batch_max_absolute_delta": max(scores),
    }


def verify_public_candidates():
    raw = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT)
    names = sorted(set(raw.decode("utf-8").split("\0")) - {""})
    files = {name: ROOT / name for name in names if (ROOT / name).is_file()}
    sizes = {name: path.stat().st_size for name, path in files.items()}
    hashes = defaultdict(list)
    issues = []
    for name, path in files.items():
        hashes[file_digest(path)].append(name)
        if path.suffix.lower() in {".joblib", ".pkl", ".pickle", ".zip", ".key", ".pem", ".pfx", ".docx"}:
            issues.append((name, "local file type"))
        if path.suffix.lower() not in TEXT_SUFFIXES or path.name == Path(__file__).name:
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if SECRET.search(text) or LOCAL_PATH.search(text):
            issues.append((name, "secret or personal path pattern"))
        if path.suffix.lower() == ".csv" and text:
            fields = set(next(csv.reader([text.splitlines()[0]])))
            if fields & PRIVATE_COLUMNS or IDENTIFIER.search(text):
                issues.append((name, "per-record identifier pattern"))
    require(not issues, f"Public candidate issues: {issues}")
    largest = max(sizes, key=sizes.get)
    require(sizes[largest] < 100_000_000, f"Large file requires review: {largest}")
    return {"files": len(files), "bytes": sum(sizes.values()), "largest": largest,
            "largest_bytes": sizes[largest], "duplicate_content_sets_preserved": sum(len(v) > 1 for v in hashes.values())}


def verify_environment():
    require(sys.version_info[:3] == (3, 12, 10) and struct.calcsize("P") == 8, "Python mismatch")
    packages = {}
    for filename in ("requirements.txt", "requirements-streamlit.txt"):
        for line in (ROOT / filename).read_text().splitlines():
            if "==" in line and not line.startswith("#"):
                name, expected = line.split("==")
                require(version(name) == expected, f"Dependency mismatch: {name}")
                packages[name] = expected
    code = [*ROOT.glob("src/**/*.py"), *ROOT.glob("tests/*.py"), ROOT / "streamlit_ui.py", ROOT / "streamlit_app.py"]
    for file in code:
        ast.parse(file.read_bytes(), filename=str(file.relative_to(ROOT)))
    return {"python": "3.12.10 x64", "pin_count": len(packages), "source_files_parsed": len(code),
            "streamlit": packages["streamlit"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save the report JSON inside the workspace.")
    args = parser.parse_args()
    output = {
        "status": "PASS", "environment": verify_environment(), "integrity": verify_inventory(),
        "display_and_reproduction": verify_display_and_reproduction(), "publication_candidates": verify_public_candidates(),
        "final_test_replayed": False,
    }
    content = json.dumps(output, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        destination = args.output.resolve()
        require(destination.is_relative_to(ROOT), "Output must be inside the workspace")
        destination.write_text(content, encoding="utf-8")
    print(content)


if __name__ == "__main__":
    main()
