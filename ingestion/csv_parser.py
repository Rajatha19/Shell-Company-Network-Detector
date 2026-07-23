from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd


EXPECTED_COLUMNS = [
    "company_name",
    "registration_number",
    "jurisdiction",
    "incorporation_date",
    "director_name",
    "owner_name",
    "ownership_percentage",
    "registered_address",
    "bank_account",
]


def parse_company_csv(path: str | Path) -> List[Dict[str, object]]:
    try:
        df = pd.read_csv(path)
        missing = [col for col in EXPECTED_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"Missing expected columns: {', '.join(missing)}")
        return df.fillna("").to_dict("records")
    except Exception as exc:
        raise RuntimeError(f"CSV ingestion failed: {exc}") from exc
