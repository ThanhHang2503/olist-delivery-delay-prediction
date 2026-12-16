"""Pin the 2026 deployment quote from the archived VietinBank and BCB publications."""

import csv
import html
import json
import re
import shutil
from decimal import Decimal, localcontext
from pathlib import Path

from prepare_osrm_graph import PROCESSED, ROOT, digest

RAW = ROOT / "data/raw_data/vietnam"
ARCHIVE = RAW / "fx_task_19_2"
VIETIN = "https://www.vietinbank.vn/ty-gia-khcn"
BCB = "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoDolarDia(dataCotacao=@dataCotacao)"


def main():
    dom = (RAW / "fx_vietinbank_2026-12-11.html").read_text(encoding="utf-8")
    text = html.unescape(re.sub(r"<[^>]+>", "", dom))
    printed = re.search(r"Bảng tỷ giá được cập nhật lúc (\d\d:\d\d:\d\d) ngày (11/12/2026)", text)
    value = re.search(r"Tỷ giá trung tâm do NHNN công bố: 1 USD = ([\d.]+) VND", text)
    if not printed or not value:
        raise ValueError("Missing dated VietinBank publication or SBV central FX field")
    vnd = Decimal(value[1].replace(".", ""))
    current_bcb = json.loads((RAW / "fx_ptax_2026-12-11.json").read_bytes(), parse_float=Decimal)
    last_bcb, = json.loads((RAW / "fx_ptax_2026-12-10.json").read_bytes(), parse_float=Decimal)["value"]
    timestamp = last_bcb["dataHoraCotacao"]
    if current_bcb["value"] or not timestamp.startswith("2026-12-10 "):
        raise ValueError("Stored BCB closing-bulletin dates differ")
    bid, ask = (last_bcb[key] for key in ("cotacaoCompra", "cotacaoVenda"))
    if not 0 < bid <= ask or not vnd > 0:
        raise ValueError("Invalid rate in source")
    with localcontext() as ctx:
        ctx.prec = 40
        brl = (bid + ask) / 2
        vnd_per_brl, brl_per_vnd = vnd / brl, brl / vnd
        assert abs(vnd_per_brl * brl_per_vnd - 1) < Decimal("1e-38")
    row = {"year": "2026", "vnd_per_usd": str(vnd), "brl_per_usd": str(brl),
           "vnd_per_brl": str(vnd_per_brl), "brl_per_vnd": str(brl_per_vnd),
           "role": "reference", "rate_type": "deployment_daily_cross",
           "reference_date": "2026-12-11", "vnd_observation_date": "2026-12-11", "brl_observation_date": "2026-12-10"}
    source_records = {
        "vnd": {"publisher": "VietinBank, reporting the SBV central rate", "url": VIETIN,
                "observation_date": row["vnd_observation_date"], "page_updated_at": f"2026-12-11T{printed[1]}+07:00",
                "original_value": str(vnd), "unit": "VND/USD", "file": "data/raw_data/vietnam/fx_vietinbank_2026-12-11.html"},
        "brl": {"publisher": "Banco Central do Brasil", "url": BCB + "?@dataCotacao=%2712-10-2026%27&$format=json",
                "observation_date": row["brl_observation_date"], "bulletin_local_time": timestamp,
                "time_zone": "America/Sao_Paulo", "original_bid": str(bid), "original_ask": str(ask),
                "midpoint": str(brl), "unit": "BRL/USD", "file": "data/raw_data/vietnam/fx_ptax_2026-12-10.json"},
        "brl_no_close_same_date": {"url": BCB + "?@dataCotacao=%2712-11-2026%27&$format=json",
                                   "observation_date": "2026-12-11",
                                   "file": "data/raw_data/vietnam/fx_ptax_2026-12-11.json"},
    }
    for rec in source_records.values():
        rec["sha256"] = digest(ROOT / rec["file"])
    historical_manifest = json.loads((ROOT / "docs/task_reports/task_19/data_sources_manifest.json").read_bytes())
    historical = {Path(rec["file"]).name: rec.get("task_19_2_sha256", rec["sha256"])
                  for rec in historical_manifest["normalized_outputs"]}
    ARCHIVE.mkdir(exist_ok=True)
    for filename in ("exchange_rate.json", "exchange_rate_history.csv"):
        target = ARCHIVE / filename
        if not target.exists():
            source = PROCESSED / filename
            if digest(source) != historical[filename]:
                raise ValueError(f"Unrecognized FX artifact: {filename}")
            shutil.copyfile(source, target)
        if digest(target) != historical[filename]:
            raise ValueError(f"TASK 19.2 archive differs: {filename}")
    original = json.loads((ARCHIVE / "exchange_rate.json").read_bytes())
    with (ARCHIVE / "exchange_rate_history.csv").open(encoding="utf-8", newline="") as stream:
        annual = list(csv.DictReader(stream))
    for entry in annual:
        entry.update(role="EXP12_annual_average", rate_type="annual_average", reference_date="",
                     vnd_observation_date="", brl_observation_date="")
    with (PROCESSED / "exchange_rate_history.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
        writer.writeheader()
        writer.writerows([*annual, row])
    result = {"decision": "DEC-073", "fx_policy": "FX-01", "reference_year": 2026, "reference_date": "2026-12-11",
              "rate_type": "deployment_daily_cross", "usd_bridge": True, "accessed_on": "2026-12-11",
              "precision_significant_digits": 40, "formulas": original["formulas"],
              "reference": {**row, "year": 2026}, "sources": source_records,
              "annual_average_history": {"indicator": original["indicator"], "sources": original["sources"],
                                         "years": [2016, 2017, 2018, 2024]},
              "cross_method": "SBV central VND/USD divided by the midpoint of BCB closing PTAX bid and ask (BRL/USD).",
              "date_alignment": "Latest quotes available at deployment; 11 Dec BCB closing bulletin was not yet published.",
              "display": "internal_only", "selection_uses_predictions": False}
    (PROCESSED / "exchange_rate.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"FX-01: {vnd_per_brl} VND/BRL; latest source dates 11 and 10 December 2026.")


if __name__ == "__main__":
    main()
