"""Read curated, hash-verified aggregate tables and figures from earlier TASKs."""

import io
import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .model import ArtifactError, verified_bytes

CATALOG = Path("configs/streamlit_research_catalog.json")
SECTIONS = {"eda", "final_test", "error_analysis", "sensitivity", "ablation", "explainability"}
IDENTIFIERS = {"order_id", "customer_id", "customer_unique_id", "seller_id", "product_id"}


@dataclass(frozen=True)
class ResearchArtifact:
    key: str
    label: str
    path: str
    sha256: str
    size: int

    @property
    def kind(self):
        return "table" if self.path.endswith(".csv") else "figure"


class ResearchArchive:
    def __init__(self, root):
        self.root = Path(root).resolve()
        try:
            inventory = json.loads((self.root / CATALOG).read_text(encoding="utf-8"))
            self.items = tuple(ResearchArtifact(**record) for record in inventory["artifacts"])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ArtifactError("Không đọc được danh mục kết quả nghiên cứu.") from exc
        self._by_key = {ref.key: ref for ref in self.items}
        if not self.items or len(self.items) != len(self._by_key):
            raise ArtifactError("Danh mục kết quả nghiên cứu trống hoặc trùng mã.")
        for ref in self.items:
            parts = Path(ref.path).parts
            if (len(parts) != 4 or parts[0] != "results" or parts[1] not in SECTIONS
                    or parts[2] not in ("tables", "figures")
                    or Path(ref.path).suffix != (".csv" if parts[2] == "tables" else ".png")
                    or (self.root / ref.path).resolve() != self.root / Path(ref.path)):
                raise ArtifactError("Danh mục chỉ hỗ trợ CSV tổng hợp và PNG đã lưu.")

    def read(self, key):
        item = self._by_key.get(key)
        if item is None:
            raise ArtifactError("Kết quả này không thuộc danh mục được phép đọc.")
        payload = verified_bytes(self.root, item.path, item.sha256, item.size)
        if item.kind == "figure":
            if not payload.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ArtifactError("Biểu đồ đã lưu không đúng định dạng PNG.")
            return payload
        table = pd.read_csv(io.BytesIO(payload))
        if IDENTIFIERS.intersection(column.lower() for column in table.columns):
            raise ArtifactError("Bảng tổng hợp chứa cột định danh cấp đơn.")
        return table
