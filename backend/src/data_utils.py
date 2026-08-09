from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path
from typing import Any


BACKEND_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BACKEND_DIR / "data"
DOCS_DIR = DATA_DIR / "docs"


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _read_csv(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))
    except Exception:
        return []


@lru_cache(maxsize=1)
def load_product_requirements() -> dict[str, Any]:
    return _read_json(DATA_DIR / "product_requirements.json", {})


@lru_cache(maxsize=1)
def load_suppliers() -> list[dict[str, Any]]:
    data = _read_json(DATA_DIR / "suppliers.json", [])
    return data if isinstance(data, list) else []


@lru_cache(maxsize=1)
def load_assumptions() -> dict[str, Any]:
    return _read_json(DATA_DIR / "assumptions.json", {})


@lru_cache(maxsize=1)
def load_reference_answers() -> dict[str, Any]:
    return _read_json(DATA_DIR / "reference_answers.json", {})


@lru_cache(maxsize=1)
def load_quotations() -> list[dict[str, Any]]:
    return _read_csv(DATA_DIR / "quotations.csv")


def load_doc_texts() -> dict[str, str]:
    docs: dict[str, str] = {}
    if not DOCS_DIR.exists():
        return docs
    for path in sorted(DOCS_DIR.glob("*.txt")):
        try:
            docs[path.name] = path.read_text(encoding="utf-8")
        except Exception:
            continue
    return docs


def get_supplier_doc_path(supplier_id: str) -> Path:
    return DOCS_DIR / f"quality_report_{supplier_id}.txt"
