from __future__ import annotations

from typing import Any, Dict, Iterable, Tuple

import networkx as nx

from utils.helpers import make_id, parse_date, safe_float


OFFSHORE = {"Cayman Islands", "British Virgin Islands", "Panama", "Seychelles", "Mauritius"}


def add_node(graph: nx.MultiDiGraph, node_id: str, node_type: str, **properties: Any) -> None:
    graph.add_node(node_id, id=node_id, type=node_type, suspicion_score=properties.pop("suspicion_score", 0.0), **properties)


def build_graph_from_registry_rows(rows: Iterable[Dict[str, Any]], session_id: str) -> Tuple[nx.MultiDiGraph, Dict[str, int]]:
    try:
        graph = nx.MultiDiGraph(session_id=session_id)
        for row in rows:
            company_name = str(row.get("company_name", "")).strip()
            if not company_name:
                continue
            jurisdiction = str(row.get("jurisdiction", "")).strip()
            company_id = make_id("company", row.get("company_id") or company_name)
            director_id = make_id("person", row.get("director_name"))
            owner_id = make_id("person", row.get("owner_name"))
            address_id = make_id("address", row.get("registered_address"))
            bank_id = make_id("bank", row.get("bank_account"))

            add_node(
                graph,
                company_id,
                "Company",
                name=company_name,
                registration_number=row.get("registration_number", ""),
                jurisdiction=jurisdiction,
                incorporation_date=str(row.get("incorporation_date", ""))[:10],
                status=row.get("status", "active"),
                is_offshore=jurisdiction in OFFSHORE,
                is_shell=bool(row.get("is_shell", False)),
                session_id=session_id,
            )
            if row.get("director_name"):
                add_node(graph, director_id, "Person", name=row.get("director_name"), session_id=session_id)
                graph.add_edge(director_id, company_id, key="CONTROLS", type="CONTROLS", mechanism="director", valid_from=str(row.get("incorporation_date", ""))[:10], valid_to=None, session_id=session_id)
                graph.add_edge(company_id, director_id, key="SHARES_DIRECTOR", type="SHARES_DIRECTOR", person_id=director_id, since=str(row.get("incorporation_date", ""))[:10], valid_from=str(row.get("incorporation_date", ""))[:10], valid_to=None, session_id=session_id)
            if row.get("owner_name"):
                add_node(graph, owner_id, "Person", name=row.get("owner_name"), session_id=session_id)
                # GRAPH RAG CONCEPT: Temporal KG
                graph.add_edge(owner_id, company_id, key="OWNS", type="OWNS", percentage=safe_float(row.get("ownership_percentage"), 100.0) / 100.0, valid_from=str(row.get("incorporation_date", ""))[:10], valid_to=None, session_id=session_id)
            if row.get("registered_address"):
                add_node(graph, address_id, "Address", name=row.get("registered_address"), session_id=session_id)
                graph.add_edge(company_id, address_id, key="REGISTERED_AT", type="REGISTERED_AT", since=str(row.get("incorporation_date", ""))[:10], valid_from=str(row.get("incorporation_date", ""))[:10], valid_to=None, session_id=session_id)
            if row.get("bank_account"):
                add_node(graph, bank_id, "BankAccount", name=row.get("bank_account"), session_id=session_id)
                graph.add_edge(company_id, bank_id, key="TRANSACTS_WITH", type="TRANSACTS_WITH", amount=0.0, frequency="unknown", last_transaction=None, valid_from=str(row.get("incorporation_date", ""))[:10], valid_to=None, session_id=session_id)

        return graph, {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(), "duplicates": 0}
    except Exception as exc:
        raise RuntimeError(f"Knowledge graph build failed: {exc}") from exc
