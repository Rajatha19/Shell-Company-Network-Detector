from __future__ import annotations

from difflib import SequenceMatcher
from typing import Dict, Iterable, List


LABELED_EXAMPLES = [
    ("Rajesh Kumar Sharma", "R.K. Sharma", True),
    ("Rajesh Kumar Sharma", "Rajesh Sharma", True),
    ("Alpha Holdings Ltd", "Alpha Holdings Limited", True),
    ("ALPHA HOLDINGS", "Alpha Holdings Ltd", True),
    ("Beta Investments Pte", "Beta Investment Private", True),
    ("Gamma Trust", "Gamma Trading", False),
    ("Asha Rao", "Rajesh Sharma", False),
    ("Cayman Alpha Ltd", "Mumbai Alpha Pvt Ltd", False),
    ("Ocean View Road", "Oceanview Rd", True),
    ("BVI Nominees Ltd", "BVI Nominee Limited", True),
]


def _normalise(value: str) -> str:
    value = value.lower()
    for token in (" limited", " ltd", " private", " pvt", ".", ",", " mr ", " ms "):
        value = value.replace(token, " ")
    return " ".join(value.split())


def resolve_entities(values: Iterable[str], threshold: float = 0.82) -> Dict[str, str]:
    try:
        canonical: List[str] = []
        mapping: Dict[str, str] = {}
        for raw in sorted({v.strip() for v in values if str(v).strip()}):
            norm = _normalise(raw)
            match = None
            for existing in canonical:
                if norm[:3] == _normalise(existing)[:3] and SequenceMatcher(None, norm, _normalise(existing)).ratio() >= threshold:
                    match = existing
                    break
            if match is None:
                canonical.append(raw)
                match = raw
            mapping[raw] = match
        return mapping
    except Exception as exc:
        raise RuntimeError(f"Entity resolution failed: {exc}") from exc
