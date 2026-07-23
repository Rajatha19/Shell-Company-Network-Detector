from __future__ import annotations

from typing import Dict, List

import networkx as nx

from graph.community_detector import run_leiden
from graph.pagerank import compute_pagerank
from retrieval.adversarial_detector import detect_suspicious_patterns
from retrieval.graph_traversal import ownership_paths, traverse_local_graph
from retrieval.subgraph_serialiser import serialise_subgraph


def retrieve_graph_context(graph: nx.MultiDiGraph, store, query: str, session_id: str) -> Dict[str, object]:
    try:
        # GRAPH RAG CONCEPT: Global + Local retrieval
        seeds = store.search(query, top_k=5)
        seed_ids: List[str] = [str(seed["id"]) for seed in seeds]
        subgraph = traverse_local_graph(graph, seed_ids, max_hops=10)
        patterns = detect_suspicious_patterns(subgraph)
        paths = ownership_paths(subgraph, seed_ids, max_hops=10)
        communities = run_leiden(subgraph)
        pagerank = compute_pagerank(subgraph)
        context = serialise_subgraph(subgraph, query, session_id, patterns, paths, communities, pagerank)
        return {"seeds": seeds, "subgraph": subgraph, "patterns": patterns, "paths": paths, "communities": communities, "pagerank": pagerank, "context": context}
    except Exception as exc:
        raise RuntimeError(str(exc)) from exc
