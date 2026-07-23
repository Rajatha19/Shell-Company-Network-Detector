from __future__ import annotations

from pathlib import Path
from typing import Iterable

import networkx as nx
import streamlit as st

try:
    from pyvis.network import Network
except ModuleNotFoundError:
    Network = None

OFFSHORE = {"Cayman Islands", "British Virgin Islands", "Panama", "Seychelles", "Mauritius"}


def node_style(data: dict) -> tuple[str, str, int]:
    node_type = data.get("type")
    suspicious = float(data.get("suspicion_score", 0.0)) > 0
    if node_type == "Company":
        return ("#d62728" if suspicious or data.get("jurisdiction") in OFFSHORE else "#1f77b4", "dot", 30 if suspicious else 22)
    if node_type == "Person":
        return "#f1c40f", "diamond", 18
    if node_type == "Address":
        return "#2ecc71", "square", 14
    if node_type == "BankAccount":
        return "#8e44ad", "hexagon", 16
    return "#7f8c8d", "dot", 12


def edge_color(data: dict) -> str:
    if data.get("suspicious"):
        return "#ff0000"
    return {"OWNS": "#1f1f1f", "SHARES_DIRECTOR": "#e67e22", "REGISTERED_AT": "#95a5a6", "CONTROLS": "#c0392b", "TRANSACTS_WITH": "#8e44ad"}.get(data.get("type"), "#888888")


def render_graph(graph: nx.MultiDiGraph, highlight_cycles: bool = True, highlight_communities: bool = True) -> None:
    try:
        from streamlit_agraph import Config, Edge, Node, agraph

        nodes = []
        for node_id, data in graph.nodes(data=True):
            color, shape, size = node_style(data)
            nodes.append(Node(id=node_id, label=str(data.get("name", node_id))[:28], color=color, shape=shape, size=size))
        edges = []
        for u, v, data in graph.edges(data=True):
            label = data.get("type", "")
            if data.get("percentage"):
                label += f" {float(data['percentage']) * 100:.0f}%"
            edges.append(Edge(source=u, target=v, label=label, color=edge_color(data), directed=True))
        config = Config(width="100%", height=620, directed=True, physics=True, hierarchical=False, nodeHighlightBehavior=True)
        selected = agraph(nodes=nodes, edges=edges, config=config)
        if selected and selected in graph.nodes:
            st.sidebar.subheader("Selected node")
            st.sidebar.json(dict(graph.nodes[selected]))
    except Exception:
        st.components.v1.html(export_pyvis_html(graph), height=650, scrolling=True)


def export_pyvis_html(graph: nx.MultiDiGraph, output: str | Path | None = None) -> str:
    if Network is None:
        rows = ["<html><body><h3>Graph</h3><ul>"]
        for node_id, data in graph.nodes(data=True):
            rows.append(f"<li><strong>{data.get('name', node_id)}</strong> ({data.get('type', 'Entity')})</li>")
        rows.append("</ul></body></html>")
        html = "\n".join(rows)
        if output:
            Path(output).write_text(html, encoding="utf-8")
        return html
    network = Network(height="650px", width="100%", directed=True, bgcolor="#ffffff")
    for node_id, data in graph.nodes(data=True):
        color, shape, size = node_style(data)
        network.add_node(node_id, label=str(data.get("name", node_id))[:30], color=color, shape=shape, size=size, title=str(data))
    for u, v, data in graph.edges(data=True):
        label = data.get("type", "")
        if data.get("percentage"):
            label += f" {float(data['percentage']) * 100:.0f}%"
        network.add_edge(u, v, label=label, color=edge_color(data), arrows="to")
    html = network.generate_html()
    if output:
        Path(output).write_text(html, encoding="utf-8")
    return html
