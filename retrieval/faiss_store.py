from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import numpy as np

from retrieval.embeddings import Embedder

try:
    import faiss
except ModuleNotFoundError:
    faiss = None


class FaissStore:
    def __init__(self):
        self.embedder = Embedder()
        self.index = None
        self.entity_texts: List[str] = []
        self.entity_ids: List[str] = []

    def build_index(self, entity_texts: List[str], entity_ids: List[str]) -> None:
        try:
            # GRAPH RAG CONCEPT: Hybrid retrieval
            embeddings = self.embedder.encode(entity_texts)
            if embeddings.size == 0:
                raise ValueError("No entity text supplied")
            self._normalise(embeddings)
            if faiss:
                self.index = faiss.IndexFlatIP(embeddings.shape[1])
                self.index.add(embeddings)
            else:
                self.index = embeddings
            self.entity_texts = entity_texts
            self.entity_ids = entity_ids
        except Exception as exc:
            raise RuntimeError(f"FAISS index build failed: {exc}") from exc

    def add_to_index(self, new_texts: List[str], new_ids: List[str]) -> None:
        if self.index is None:
            self.build_index(new_texts, new_ids)
            return
        embeddings = self.embedder.encode(new_texts)
        self._normalise(embeddings)
        if faiss:
            self.index.add(embeddings)
        else:
            self.index = np.vstack([self.index, embeddings])
        self.entity_texts.extend(new_texts)
        self.entity_ids.extend(new_ids)

    def search(self, query_text: str, top_k: int = 5) -> List[Dict[str, object]]:
        if self.index is None:
            raise RuntimeError("Please upload data or load synthetic demo first.")
        query = self.embedder.encode([query_text])
        self._normalise(query)
        if faiss:
            scores, ids = self.index.search(query, min(top_k, len(self.entity_ids)))
            pairs = zip(scores[0], ids[0])
        else:
            scores = np.dot(self.index, query[0])
            ids = np.argsort(scores)[::-1][:top_k]
            pairs = [(scores[idx], idx) for idx in ids]
        return [
            {"entity": self.entity_texts[idx], "id": self.entity_ids[idx], "score": float(score)}
            for score, idx in pairs
            if idx >= 0
        ]

    def save_index(self, path: str | Path) -> None:
        if self.index is None:
            raise RuntimeError("Please upload data or load synthetic demo first.")
        if not faiss:
            raise RuntimeError("faiss-cpu is required to save a FAISS index.")
        faiss.write_index(self.index, str(path))

    def load_index(self, path: str | Path) -> None:
        if not faiss:
            raise RuntimeError("faiss-cpu is required to load a FAISS index.")
        self.index = faiss.read_index(str(path))

    def _normalise(self, embeddings: np.ndarray) -> None:
        if faiss:
            faiss.normalize_L2(embeddings)
        else:
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            embeddings[:] = embeddings / np.maximum(norms, 1e-9)
