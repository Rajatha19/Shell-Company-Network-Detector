from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from itertools import combinations
from typing import Dict, List, Set

import networkx as nx

from graph.cycle_detector import detect_cycles

OFFSHORE = {"Cayman Islands", "BVI", "British Virgin Islands", "Panama", "Seychelles", "Mauritius"}


@dataclass
class SuspicionReport:
    patterns_found: List[Dict[str, object]]
    overall_score: float
    flagged_nodes: List[str]
    explanations: List[str]


def detect_suspicious_patterns(graph: nx.MultiDiGraph) -> SuspicionReport:
    try:
        # GRAPH RAG CONCEPT: Adversarial subgraph detection
        patterns: List[Dict[str, object]] = []
        flagged: Set[str] = set()

        address_map: Dict[str, List[str]] = defaultdict(list)
        director_map: Dict[str, List[str]] = defaultdict(list)
        for u, v, data in graph.edges(data=True):
            if data.get("type") == "REGISTERED_AT":
                address_map[v].append(u)
            if data.get("type") == "CONTROLS":
                director_map[u].append(v)

        for address, companies in address_map.items():
            if len(companies) >= 3:
                flagged.update([address, *companies])
                patterns.append({"pattern": "Shared address cluster", "score": 0.75, "nodes": [address, *companies], "explanation": f"{len(companies)} companies share one registered address."})

        for director, companies in director_map.items():
            if len(companies) >= 10:
                flagged.update([director, *companies])
                patterns.append({"pattern": "Nominee director pattern", "score": 0.85, "nodes": [director, *companies], "explanation": f"One director controls {len(companies)} companies."})

        for director, companies in director_map.items():
            dated = [(c, _date(graph.nodes[c].get("incorporation_date"))) for c in companies if graph.nodes[c].get("incorporation_date")]
            for trio in combinations(dated, 3):
                dates = [d for _, d in trio if d]
                if len(dates) == 3 and (max(dates) - min(dates)).days <= 183:
                    nodes = [director, *[c for c, _ in trio]]
                    flagged.update(nodes)
                    patterns.append({"pattern": "Simultaneous incorporation", "score": 0.7, "nodes": nodes, "explanation": "3+ companies were incorporated by the same director within 6 months."})
                    break

        for cycle in detect_cycles(graph):
            flagged.update(cycle.nodes)
            patterns.append({"pattern": "Circular ownership", "score": cycle.suspicion_score, "nodes": cycle.nodes, "explanation": f"Circular ownership cycle of {cycle.length} hops detected."})

        for path in nx.all_pairs_shortest_path(graph.to_undirected(), cutoff=5):
            nodes = path[1]
            for node_path in nodes.values():
                chain = [graph.nodes[n].get("jurisdiction") for n in node_path if graph.nodes[n].get("type") == "Company"]
                streak = 0
                for jurisdiction in chain:
                    streak = streak + 1 if jurisdiction in OFFSHORE else 0
                    if streak >= 3:
                        flagged.update(node_path)
                        patterns.append({"pattern": "Offshore jurisdiction chain", "score": 0.8, "nodes": node_path, "explanation": "3+ consecutive ownership hops pass through offshore jurisdictions."})
                        break

        explanations = [str(p["explanation"]) for p in patterns]
        overall = max([float(p["score"]) for p in patterns], default=0.0)
        for node_id in flagged:
            if node_id in graph:
                graph.nodes[node_id]["suspicion_score"] = max(float(graph.nodes[node_id].get("suspicion_score", 0.0)), overall)
        return SuspicionReport(patterns, overall, sorted(flagged), explanations)
    except Exception as exc:
        raise RuntimeError(f"Suspicious pattern detection failed: {exc}") from exc


def _date(value: object):
    try:
        return datetime.fromisoformat(str(value)[:10]).date()
    except ValueError:
        return None
