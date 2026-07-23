from __future__ import annotations

import networkx as nx


def empty_graph(session_id: str) -> nx.MultiDiGraph:
    return nx.MultiDiGraph(session_id=session_id)


def subgraph_for_nodes(graph: nx.MultiDiGraph, node_ids: list[str]) -> nx.MultiDiGraph:
    keep = set(node_ids)
    for node_id in list(node_ids):
        keep.update(graph.predecessors(node_id))
        keep.update(graph.successors(node_id))
    return graph.subgraph(keep).copy()
