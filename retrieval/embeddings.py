from __future__ import annotations

from typing import Iterable

import numpy as np


class Embedder:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        try:
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer(model_name)
        except Exception:
            self.model = None

    def encode(self, texts: Iterable[str]) -> np.ndarray:
        values = list(texts)
        if not values:
            return np.zeros((0, 384), dtype="float32")
        if self.model:
            return self.model.encode(values, convert_to_numpy=True, normalize_embeddings=True).astype("float32")
        vectors = np.zeros((len(values), 384), dtype="float32")
        for i, text in enumerate(values):
            for token in text.lower().split():
                vectors[i, hash(token) % 384] += 1
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.maximum(norms, 1e-9)
