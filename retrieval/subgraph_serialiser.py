from __future__ import annotations

from datetime import date
from typing import Dict, List

import networkx as nx

from utils.helpers import node_label


def serialise_subgraph(graph: nx.MultiDiGraph, query: str, session_id: str, suspicion_report, paths: List[Dict[str, object]], communities: List[Dict[str, object]], pagerank: Dict[str, float], token_budget: int = 4000) -> str:
    try:
        # GRAPH RAG CONCEPT: Subgraph extraction as context
        lines = [
            "SHELL COMPANY INVESTIGATION CONTEXT",
            "=====================================",
            f"QUERY: {query}",
            f"INVESTIGATION DATE: {date.today().isoformat()}",
            f"SESSION: {session_id}",
            "",
            "SUSPICIOUS PATTERNS DETECTED (pre-analysis):",
        ]
        if suspicion_report.patterns_found:
            for pattern in suspicion_report.patterns_found[:12]:
                lines.append(f"  - {pattern['pattern']}: {pattern['explanation']}")
        else:
            lines.append("  - None detected in the retrieved subgraph.")

        lines.extend(["", "OWNERSHIP CHAINS:"])
        for i, path in enumerate(paths[:12], start=1):
            names = [node_label(graph.nodes[n]) for n in path["nodes"]]
            lines.append(f"  Chain {i} (Effective ownership: {path['effective_ownership'] * 100:.1f}%):")
            lines.append("    " + " -> ".join(names))

        cycles = [p for p in suspicion_report.patterns_found if p["pattern"] == "Circular ownership"]
        lines.extend(["", "CIRCULAR OWNERSHIP DETECTED:"])
        if cycles:
            for cycle in cycles[:5]:
                lines.append(f"  {' -> '.join(node_label(graph.nodes[n]) for n in cycle['nodes'])}")
        else:
            lines.append("  None.")

        lines.extend(["", "COMMUNITY ANALYSIS:"])
        for community in communities[:8]:
            labels = [node_label(graph.nodes[n]) for n in community["nodes"] if n in graph][:8]
            lines.append(f"  Community {community['community_id']} ({community['size']} entities): {', '.join(labels)}")

        lines.extend(["", "PAGERANK CENTRALITY (top nodes):"])
        for i, (node_id, score) in enumerate(sorted(pagerank.items(), key=lambda item: item[1], reverse=True)[:10], start=1):
            lines.append(f"  {i}. {node_label(graph.nodes[node_id])}: {score:.2f}")

        context = "\n".join(lines)
        return context[: token_budget * 4]
    except Exception as exc:
        raise RuntimeError(f"Subgraph serialisation failed: {exc}") from exc
