from __future__ import annotations

from typing import Dict, List, Set

import networkx as nx


def traverse_local_graph(graph: nx.MultiDiGraph, seed_ids: List[str], max_hops: int = 10) -> nx.MultiDiGraph:
    try:
        # GRAPH RAG CONCEPT: Hybrid retrieval
        keep: Set[str] = set(seed_ids)
        for seed in seed_ids:
            if seed not in graph:
                continue
            lengths = nx.single_source_shortest_path_length(graph.to_undirected(), seed, cutoff=max_hops)
            keep.update(lengths.keys())
        if not keep:
            raise RuntimeError("No connections found for this query. Try a broader search.")
        return graph.subgraph(keep).copy()
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(f"Graph traversal failed: {exc}") from exc


def ownership_paths(graph: nx.MultiDiGraph, seed_ids: List[str], max_hops: int = 10) -> List[Dict[str, object]]:
    paths = []
    for seed in seed_ids:
        if seed not in graph:
            continue
        for target in graph.nodes:
            if seed == target:
                continue
            try:
                for path in nx.all_simple_paths(graph, seed, target, cutoff=max_hops):
                    pct = 1.0
                    rels = []
                    for u, v in zip(path, path[1:]):
                        edge = next(iter(graph.get_edge_data(u, v).values()))
                        if edge.get("type") not in {"OWNS", "CONTROLS"}:
                            break
                        pct *= float(edge.get("percentage", 1.0))
                        rels.append(edge.get("type"))
                    else:
                        if rels:
                            paths.append({"nodes": path, "relationships": rels, "effective_ownership": pct})
            except nx.NetworkXNoPath:
                continue
    return paths[:25]
