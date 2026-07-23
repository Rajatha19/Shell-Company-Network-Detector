from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pdfplumber


def clean_text(text: str) -> str:
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.lower().startswith(("page ", "confidential")):
            continue
        if stripped.isdigit():
            continue
        lines.append(stripped)
    return "\n".join(lines)


def extract_pdf_text(path: str | Path) -> List[Dict[str, object]]:
    try:
        blocks: List[Dict[str, object]] = []
        with pdfplumber.open(path) as pdf:
            for page_no, page in enumerate(pdf.pages, start=1):
                text = clean_text(page.extract_text() or "")
                if text:
                    blocks.append({"page": page_no, "text": text})
        return blocks
    except Exception as exc:
        raise RuntimeError(f"Could not parse PDF. Scanned PDFs may return no text. Details: {exc}") from exc
