from __future__ import annotations

from typing import Dict

import networkx as nx


def compute_pagerank(graph: nx.MultiDiGraph) -> Dict[str, float]:
    try:
        # GRAPH RAG CONCEPT: PageRank centrality
        simple = nx.DiGraph()
        for u, v, data in graph.edges(data=True):
            simple.add_edge(u, v, weight=float(data.get("percentage", 1.0)))
        return nx.pagerank(simple, weight="weight") if simple.number_of_nodes() else {}
    except Exception as exc:
        raise RuntimeError(f"PageRank failed: {exc}") from exc
