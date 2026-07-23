from __future__ import annotations

from typing import Dict, Iterable, List


def _load_spacy():
    try:
        import spacy

        return spacy.load("en_core_web_lg")
    except OSError as exc:
        raise RuntimeError("Run: python -m spacy download en_core_web_lg") from exc


def extract_entities(texts: Iterable[str]) -> Dict[str, List[str]]:
    try:
        nlp = _load_spacy()
        result = {"companies": [], "persons": [], "addresses": [], "amounts": [], "dates": [], "jurisdictions": []}
        for doc in nlp.pipe(texts):
            for ent in doc.ents:
                value = ent.text.strip()
                if ent.label_ == "ORG":
                    result["companies"].append(value)
                elif ent.label_ == "PERSON":
                    result["persons"].append(value)
                elif ent.label_ == "GPE":
                    result["jurisdictions"].append(value)
                elif ent.label_ in {"FAC", "LOC"}:
                    result["addresses"].append(value)
                elif ent.label_ == "MONEY":
                    result["amounts"].append(value)
                elif ent.label_ == "DATE":
                    result["dates"].append(value)
        return {key: sorted(set(values)) for key, values in result.items()}
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(f"Entity extraction failed: {exc}") from exc


def extract_from_csv_rows(rows: Iterable[dict]) -> Dict[str, List[str]]:
    texts = [" ".join(str(value) for value in row.values()) for row in rows]
    return extract_entities(texts)
