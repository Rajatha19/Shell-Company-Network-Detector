from __future__ import annotations

from dataclasses import dataclass
from typing import List

import networkx as nx


@dataclass
class CycleResult:
    nodes: List[str]
    edges: List[tuple]
    length: int
    suspicion_score: float


def detect_cycles(graph: nx.MultiDiGraph) -> List[CycleResult]:
    try:
        # GRAPH RAG CONCEPT: Cycle detection
        ownership = nx.DiGraph()
        for u, v, data in graph.edges(data=True):
            if data.get("type") == "OWNS":
                ownership.add_edge(u, v, **data)
        results: List[CycleResult] = []
        for cycle in nx.simple_cycles(ownership):
            edges = [(cycle[i], cycle[(i + 1) % len(cycle)]) for i in range(len(cycle))]
            pct = 1.0
            for u, v in edges:
                pct *= float(ownership.edges[u, v].get("percentage", 1.0))
            results.append(CycleResult(cycle, edges, len(cycle), min(1.0, 0.7 + pct)))
        return results
    except Exception as exc:
        raise RuntimeError(f"Cycle detection failed: {exc}") from exc
