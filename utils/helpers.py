from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict
from uuid import uuid4


def make_id(prefix: str, value: str | None = None) -> str:
    clean = "".join(ch.lower() if ch.isalnum() else "_" for ch in (value or str(uuid4())))
    return f"{prefix}_{clean[:80].strip('_') or uuid4().hex[:8]}"


def parse_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    try:
        return datetime.fromisoformat(str(value)[:10]).date()
    except ValueError:
        return None


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def node_label(node: Dict[str, Any]) -> str:
    return str(node.get("name") or node.get("company_name") or node.get("full_name") or node.get("id"))
