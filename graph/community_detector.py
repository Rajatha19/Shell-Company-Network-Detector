from __future__ import annotations

from typing import Dict, List

import networkx as nx


def run_leiden(graph: nx.MultiDiGraph) -> List[Dict[str, object]]:
    try:
        # GRAPH RAG CONCEPT: Community detection (Leiden)
        # Neo4j GDS Leiden is used in production; this local fallback uses greedy modularity.
        undirected = nx.Graph()
        undirected.add_nodes_from(graph.nodes())
        undirected.add_edges_from((u, v) for u, v in graph.edges())
        communities = nx.algorithms.community.greedy_modularity_communities(undirected) if undirected.number_of_edges() else []
        return [{"community_id": i + 1, "nodes": sorted(nodes), "size": len(nodes)} for i, nodes in enumerate(communities)]
    except Exception as exc:
        raise RuntimeError(f"Community detection failed: {exc}") from exc
