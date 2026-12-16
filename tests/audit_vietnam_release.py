"""Classify the working release without staging files or reading protected data rows."""

import csv
import re
import subprocess
from collections import Counter
from pathlib import Path

from verify_vietnam_release import REPORTS, ROOT, runtime_paths, sha

SECRET = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{45,}|AKIA[0-9A-Z]{16}|"
    r"xox[baprs]-[0-9A-Za-z-]{20,}|AIza[0-9A-Za-z_-]{35}|sk-(?:proj-)?[0-9A-Za-z_-]{30,})\b"
)
ORDER_COLUMNS = {"order_id", "customer_id", "seller_id", "order_delivered_customer_date"}
STUDENT_ID = re.compile(r"(?<![0-9])3[0-9]{9}(?![0-9])")
LOCAL_FORMATS = {".joblib", ".pkl", ".pbf", ".zip", ".osm", ".shp", ".pem", ".key", ".pfx"}
LOCAL_GROUPS = (ROOT / "data", ROOT / "models", ROOT / "results", ROOT / "docs/task_reports/task_18")


def names(*args):
    raw = subprocess.check_output(["git", "ls-files", "-z", *args], cwd=ROOT)
    return {value for value in raw.decode("utf-8").split("\0") if value}


def ignore_status(paths):
    payload = ("\0".join(sorted(paths)) + "\0").encode("utf-8")
    run = subprocess.run(["git", "check-ignore", "--no-index", "-z", "--stdin"], input=payload,
                         cwd=ROOT, capture_output=True)
    if run.returncode not in {0, 1}:
        raise RuntimeError(run.stderr.decode(errors="replace"))
    return set(run.stdout.decode("utf-8").split("\0"))


def classify(relative, ignored):
    path = Path(relative)
    if relative.startswith("data/raw_data/") and path.name != "README.md":
        if relative.startswith("data/raw_data/vietnam/"):
            return "LOCAL_ONLY", "Source-specific rights", "Original source snapshots, OSM extracts and archived FX evidence."
        return "LOCAL_ONLY", "Olist CC BY-NC-SA 4.0 per Data Card", "Raw research records; use the original source distribution."
    if relative.startswith("data/processed/vietnam/"):
        if "osrm" in relative or "route_matrix" in relative or "provinces" in relative:
            return "LOCAL_ONLY", "OpenStreetMap contributors / Geofabrik, ODbL 1.0", "Derived graph or route data; review redistribution before publication."
        if "carrier" in relative:
            return "LOCAL_ONLY", "GHN/GHTK source terms", "Carrier-table redistribution permission has not been confirmed."
        if "exchange_rate" in relative or "logistics_country" in relative:
            return "LOCAL_ONLY", "VietinBank / BCB / World Bank; see Task 19.2–19.3", "Reference snapshot; cite original publisher rather than bundle."
        return "LOCAL_ONLY", "Project-derived research data", "Verified local statistics used by the adapter."
    if relative.startswith("results/vietnam/tables/") and ignored:
        return "LOCAL_ONLY", "OpenStreetMap contributors / Geofabrik, ODbL 1.0", "Includes order-linked OSRM fields or directed route rows."
    if relative.startswith(("docs/task_reports/task_18/submission/", "docs/task_reports/task_18/.build/")):
        return "LOCAL_ONLY", "Academic submission", "Main report or references may contain personal identifiers."
    if relative.startswith(("docs/references/DangKyDeTai.docx", "docs/references/Vietnamese Data Analysis Project.png")):
        return "LOCAL_ONLY", "Private course documents", "Course references kept local under approved instructions."
    if ignored or path.suffix.lower() in LOCAL_FORMATS:
        return "LOCAL_ONLY", "Workspace-only artifact", "Research data, model parameters, caches, or private runtime inputs."
    if relative.startswith("results/vietnam/") or relative.startswith("docs/task_reports/task_19/"):
        return ("PUBLIC_WITH_ATTRIBUTION", "Retain Olist / OSM / World Bank / carrier provenance as applicable",
                "Aggregate or simulated evidence, technical documentation, source metadata, or synthetic screenshots.")
    return "PUBLIC_CANDIDATE", "Project and upstream source notices", "Source code, configuration or non-sensitive approved aggregates."


def main():
    tracked = names("--cached")
    visible = tracked | names("--others", "--exclude-standard")
    runtime, local_runtime = runtime_paths(ROOT)
    runtime_names = {p.as_posix() for p in runtime}
    discovered = set(visible)
    for directory in LOCAL_GROUPS:
        discovered |= {p.relative_to(ROOT).as_posix() for p in directory.rglob("*") if p.is_file() and not p.is_symlink()}
    discovered |= {p.as_posix() for p in local_runtime}
    discovered |= {p for p in ("docs/references/DangKyDeTai.docx", "docs/references/Vietnamese Data Analysis Project.png")
                   if (ROOT / p).is_file()}
    target = ROOT / REPORTS / "vietnam_release_inventory.csv"
    discovered.discard(target.relative_to(ROOT).as_posix())
    discovered.discard((REPORTS / "vietnam_final_qa_manifest.json").as_posix())
    ignored = ignore_status(discovered | {".env", ".streamlit/secrets.toml", ".qa19_7-runtime/test.txt"})
    assert {".env", ".streamlit/secrets.toml", ".qa19_7-runtime/test.txt"} <= ignored
    student_identifiers = {student_id for relative in discovered
                           if relative.startswith("docs/task_reports/task_18/submission/")
                           for student_id in STUDENT_ID.findall(Path(relative).name)}
    rows, problems = [], []
    for relative in sorted(discovered):
        path = ROOT / relative
        if not path.is_file():
            continue
        size = path.stat().st_size
        protected = relative in ignored
        category, source, reason = classify(relative, protected)
        if category == "LOCAL_ONLY" and (not protected or relative in tracked):
            problems.append(("local_not_protected", relative))
        if category != "LOCAL_ONLY":
            if size > 20 * 1024**2:
                problems.append(("oversize_public_candidate", relative))
            if path.suffix.lower() in {".txt", ".toml", ".json", ".py", ".md", ".csv", ".svg", ".html", ".yml", ".yaml"}:
                content = path.read_text(encoding="utf-8-sig", errors="replace")
                if SECRET.search(content) or any(re.search(rf"(?<!\d){value}(?!\d)", content)
                                                 for value in student_identifiers):
                    problems.append(("credential_or_student_id_pattern", relative))
                if path.suffix == ".csv" and content:
                    header = next(csv.reader(content.splitlines()), ())
                    if ORDER_COLUMNS.intersection(header):
                        problems.append(("order_identifier_column", relative))
        # Do not record personal names in paths of the local academic submission.
        safe_path = relative
        if relative.startswith("docs/task_reports/task_18/submission/") and STUDENT_ID.search(path.name):
            safe_path = "docs/task_reports/task_18/submission/*_BaoCao" + path.suffix
        rows.append({"file": safe_path, "classification": category, "git_tracked": relative in tracked,
                     "git_ignored": protected, "runtime_required": relative in runtime_names, "bytes": size,
                     "runtime_sha256": sha(path) if relative in runtime_names else "", "source_or_rights": source,
                     "reason": reason})
    if problems:
        raise RuntimeError("Release inventory needs review: " + repr(problems))
    assert sum(r["runtime_required"] for r in rows) == len(runtime)
    with target.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(Counter(r["classification"] for r in rows))
    print(f"PASS {len(rows)} entries; {len(runtime)} runtime files; largest candidates: ",
          sorted(((r["bytes"], r["file"]) for r in rows if r["classification"] != "LOCAL_ONLY"), reverse=True)[:3])


if __name__ == "__main__":
    main()
