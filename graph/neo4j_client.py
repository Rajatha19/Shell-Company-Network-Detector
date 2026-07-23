from __future__ import annotations

from typing import Any, Dict, List

from dotenv import load_dotenv

try:
    from neo4j import GraphDatabase
except ModuleNotFoundError:
    GraphDatabase = None

from config.settings import settings

load_dotenv()


class Neo4jClient:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.driver = None

    def connect(self) -> bool:
        try:
            if GraphDatabase is None:
                raise RuntimeError("Install neo4j==5.18.0 to enable Neo4j AuraDB connectivity.")
            settings.validate_neo4j()
            self.driver = GraphDatabase.driver(settings.NEO4J_URI, auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD), max_connection_pool_size=10)
            self.driver.verify_connectivity()
            return True
        except Exception as exc:
            self.driver = None
            raise RuntimeError(f"Neo4j connection failed. Check .env credentials. Details: {exc}") from exc

    def close(self) -> None:
        if self.driver:
            self.driver.close()

    def run(self, query: str, **params: Any) -> List[Dict[str, Any]]:
        if not self.driver:
            self.connect()
        try:
            params.setdefault("session_id", self.session_id)
            with self.driver.session() as session:
                return [dict(record) for record in session.run(query, **params)]
        except Exception as exc:
            raise RuntimeError(f"Neo4j query failed: {exc}") from exc

    def create_node(self, label: str, properties: Dict[str, Any]) -> None:
        props = {**properties, "session_id": self.session_id}
        self.run(f"MERGE (n:{label} {{id: $id, session_id: $session_id}}) SET n += $props", id=props["id"], props=props)

    def create_edge(self, from_id: str, to_id: str, relation_type: str, properties: Dict[str, Any]) -> None:
        props = {**properties, "session_id": self.session_id}
        self.run(
            f"""
            MATCH (a {{id: $from_id, session_id: $session_id}}), (b {{id: $to_id, session_id: $session_id}})
            MERGE (a)-[r:{relation_type}]->(b)
            SET r += $props
            """,
            from_id=from_id,
            to_id=to_id,
            props=props,
        )

    def write_networkx_graph(self, graph) -> int:
        count = 0
        for node_id, data in graph.nodes(data=True):
            label = data.get("type", "Entity")
            self.create_node(label, {**data, "id": node_id})
            count += 1
        for u, v, data in graph.edges(data=True):
            self.create_edge(u, v, data.get("type", "RELATED_TO"), data)
        return count

    def traverse_ownership_chain(self, start_node_id: str, max_hops: int = 10) -> List[Dict[str, Any]]:
        # GRAPH RAG CONCEPT: Multi-hop traversal
        # GRAPH RAG CONCEPT: Weighted edge traversal
        return self.run(
            f"""
            MATCH path = (start {{id: $start_id, session_id: $session_id}})-[:OWNS|CONTROLS*1..{max_hops}]->(end)
            RETURN path,
                   reduce(pct=1.0, r in relationships(path) | pct * coalesce(r.percentage, 1.0)) AS effective_ownership
            ORDER BY effective_ownership DESC
            """,
            start_id=start_node_id,
        )

    def find_cycles(self) -> List[Dict[str, Any]]:
        return self.run("MATCH path = (a:Company)-[:OWNS*2..]->(a) WHERE a.session_id = $session_id RETURN path")

    def run_pagerank(self) -> List[Dict[str, Any]]:
        return self.run("MATCH (n {session_id: $session_id}) RETURN n.id AS id, coalesce(n.pagerank, 0) AS score ORDER BY score DESC")

    def run_leiden_community_detection(self) -> List[Dict[str, Any]]:
        return self.run("MATCH (n {session_id: $session_id}) RETURN coalesce(n.community, 0) AS community, collect(n.id) AS nodes")

    def find_shared_address_clusters(self) -> List[Dict[str, Any]]:
        return self.run(
            """
            MATCH (c:Company)-[:REGISTERED_AT]->(a:Address)
            WHERE c.session_id = $session_id
            WITH a, collect(distinct c) AS companies
            WHERE size(companies) >= 3
            RETURN a, companies
            """
        )

    def find_shared_director_clusters(self) -> List[Dict[str, Any]]:
        return self.run(
            """
            MATCH (p:Person)-[:CONTROLS]->(c:Company)
            WHERE p.session_id = $session_id
            WITH p, collect(c) AS companies
            WHERE size(companies) >= 3
            RETURN p, companies
            """
        )

    def get_full_subgraph(self, node_ids: List[str]) -> List[Dict[str, Any]]:
        return self.run(
            """
            MATCH p=(n {session_id: $session_id})-[r]-(m {session_id: $session_id})
            WHERE n.id IN $node_ids OR m.id IN $node_ids
            RETURN p
            """,
            node_ids=node_ids,
        )

    def time_filtered_query(self, query: str, as_of_date: str) -> List[Dict[str, Any]]:
        return self.run(query, as_of_date=as_of_date)
