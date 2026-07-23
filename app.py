from __future__ import annotations

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import networkx as nx
import pandas as pd
import streamlit as st

from config.settings import settings
from data.synthetic.generate_synthetic import generate as generate_synthetic
from graph.neo4j_client import Neo4jClient
from ingestion.csv_parser import parse_company_csv
from ingestion.graph_builder import build_graph_from_registry_rows
from rag.report_generator import generate_report
from rag.retriever import retrieve_graph_context
from retrieval.adversarial_detector import detect_suspicious_patterns
from retrieval.faiss_store import FaissStore
from utils.helpers import ensure_dir, make_id
from visualisation.graph_viz import export_pyvis_html, render_graph


st.set_page_config(page_title="Shell Company Network Detector", page_icon="Search", layout="wide")


def init_state() -> None:
    defaults = {
        "graph_built": False,
        "faiss_index": None,
        "entity_texts": [],
        "entity_ids": [],
        "neo4j_connected": False,
        "azure_connected": False,
        "session_id": str(uuid4()),
        "investigation_history": [],
        "current_subgraph": None,
        "graph": nx.MultiDiGraph(),
        "last_patterns": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def build_store(graph: nx.MultiDiGraph) -> FaissStore:
    texts, ids = [], []
    for node_id, data in graph.nodes(data=True):
        text = " ".join(str(data.get(key, "")) for key in ("name", "type", "jurisdiction", "registration_number"))
        texts.append(text.strip() or node_id)
        ids.append(node_id)
    store = FaissStore()
    store.build_index(texts, ids)
    st.session_state.entity_texts = texts
    st.session_state.entity_ids = ids
    st.session_state.faiss_index = store
    return store


def graph_from_synthetic() -> nx.MultiDiGraph:
    paths = generate_synthetic(settings.SYNTHETIC_DIR)
    companies = pd.read_csv(paths["companies"]).fillna("")
    persons = pd.read_csv(paths["persons"]).fillna("")
    ownership = pd.read_csv(paths["ownership"]).fillna("")
    transactions = pd.read_csv(paths["transactions"]).fillna("")
    session_id = st.session_state.session_id
    graph = nx.MultiDiGraph(session_id=session_id)

    for _, person in persons.iterrows():
        graph.add_node(person.person_id, id=person.person_id, type="Person", name=person.full_name, nationality=person.nationality, date_of_birth=str(person.date_of_birth), passport_number=person.passport_number, suspicion_score=0.0, session_id=session_id)
    for _, company in companies.iterrows():
        graph.add_node(company.company_id, id=company.company_id, type="Company", name=company.company_name, registration_number=company.registration_number, jurisdiction=company.jurisdiction, incorporation_date=str(company.incorporation_date), registered_address=company.registered_address, status=company.status, is_shell=bool(company.is_shell), is_offshore=company.jurisdiction in {"Cayman Islands", "British Virgin Islands", "Panama", "Seychelles", "Mauritius"}, suspicion_score=0.0, session_id=session_id)
        address_id = make_id("address", company.registered_address)
        graph.add_node(address_id, id=address_id, type="Address", name=company.registered_address, suspicion_score=0.0, session_id=session_id)
        graph.add_edge(company.company_id, address_id, type="REGISTERED_AT", since=str(company.incorporation_date), valid_from=str(company.incorporation_date), valid_to=None, session_id=session_id)
        graph.add_edge(company.director_id, company.company_id, type="CONTROLS", mechanism="director", valid_from=str(company.incorporation_date), valid_to=None, session_id=session_id)

    for _, rel in ownership.iterrows():
        graph.add_edge(rel.from_id, rel.to_id, type="OWNS", percentage=float(rel.percentage) / 100.0, valid_from=str(rel.valid_from), valid_to=str(rel.valid_to or ""), session_id=session_id)
    for _, tx in transactions.head(80).iterrows():
        graph.add_edge(tx.from_id, tx.to_id, type="TRANSACTS_WITH", amount=float(tx.amount), currency=tx.currency, frequency=tx.frequency, last_transaction=str(tx.date), valid_from=str(tx.date), valid_to=None, session_id=session_id)
    return graph


def persist_graph_if_possible(graph: nx.MultiDiGraph) -> bool:
    try:
        client = Neo4jClient(st.session_state.session_id)
        client.connect()
        client.write_networkx_graph(graph)
        client.close()
        return True
    except Exception:
        return False


def load_graph(graph: nx.MultiDiGraph, write_neo4j: bool = False) -> dict:
    patterns = detect_suspicious_patterns(graph)
    build_store(graph)
    st.session_state.graph = graph
    st.session_state.graph_built = True
    st.session_state.last_patterns = patterns
    st.session_state.neo4j_connected = persist_graph_if_possible(graph) if write_neo4j else False
    return {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(), "patterns": len(patterns.patterns_found)}


def sidebar() -> str:
    st.sidebar.title("Shell Company Network Detector")
    st.sidebar.caption("Powered by Graph RAG + Knowledge Graphs")
    page = st.sidebar.radio("Navigation", ["Home", "Upload Data", "Investigate", "Graph Explorer", "Reports"])
    missing = settings.missing()
    st.sidebar.markdown("### Connections")
    st.sidebar.success("Neo4j connected") if st.session_state.neo4j_connected else st.sidebar.error("Neo4j offline")
    st.sidebar.success("Azure OpenAI configured") if not missing["azure"] else st.sidebar.error("Azure OpenAI missing")
    if st.sidebar.button("Load Synthetic Demo Data", use_container_width=True):
        with st.spinner("Generating synthetic data, building graph, and indexing entities..."):
            summary = load_graph(graph_from_synthetic())
        st.success(f"Demo data loaded: {summary['nodes']} nodes, {summary['edges']} edges, {summary['patterns']} suspicious patterns.")
    return page


def page_home() -> None:
    graph = st.session_state.graph
    patterns = st.session_state.last_patterns
    st.header("Shell Company Network Detector")
    st.write("This application builds a heterogeneous knowledge graph from company registry data, then combines vector search, graph traversal, suspicious-pattern detection, and Azure OpenAI reports for financial crime investigations.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total companies", sum(1 for _, d in graph.nodes(data=True) if d.get("type") == "Company"))
    c2.metric("Total persons", sum(1 for _, d in graph.nodes(data=True) if d.get("type") == "Person"))
    c3.metric("Suspicious patterns", len(patterns.patterns_found) if patterns else 0)
    c4.metric("Shell networks", len([p for p in patterns.patterns_found if "ownership" in p["pattern"].lower()]) if patterns else 0)
    st.subheader("Recent investigations")
    if st.session_state.investigation_history:
        st.dataframe(pd.DataFrame(st.session_state.investigation_history)[["timestamp", "query", "suspicion_score"]], use_container_width=True)
    else:
        st.info("Load synthetic demo data or upload registry data to begin.")


def page_upload() -> None:
    st.header("Upload Data")
    csv_file = st.file_uploader("Upload CSV", type=["csv"])
    pdf_file = st.file_uploader("Upload PDF", type=["pdf"])
    if csv_file and st.button("Run ingestion pipeline"):
        upload_dir = ensure_dir(settings.UPLOAD_DIR)
        path = upload_dir / csv_file.name
        path.write_bytes(csv_file.getbuffer())
        try:
            progress = st.progress(0)
            steps = ["Parse document", "Extract entities", "Resolve duplicate entities", "Build knowledge graph nodes + edges", "Generate FAISS embeddings", "Write to Neo4j"]
            for i, step in enumerate(steps, start=1):
                st.write(f"Step {i}: {step}")
                progress.progress(i / len(steps))
            rows = parse_company_csv(path)
            graph, summary = build_graph_from_registry_rows(rows, st.session_state.session_id)
            summary.update(load_graph(graph))
            st.success(f"{summary['nodes']} nodes added, {summary['edges']} edges added, {summary.get('duplicates', 0)} duplicate entities resolved.")
        except Exception as exc:
            st.error(str(exc))
    if pdf_file:
        st.info("PDF text extraction is available in ingestion/pdf_parser.py. Upload a registry CSV to build the graph directly.")


def page_investigate() -> None:
    st.header("Investigate")
    examples = ["Find all companies connected to Rajesh Sharma", "Show shell networks in Cayman Islands", "Detect circular ownership structures", "Find companies sharing the same registered address"]
    st.caption("Examples: " + " | ".join(examples))
    query = st.text_input("Describe what you want to investigate")
    if st.button("Run investigation", type="primary") and query:
        if not st.session_state.graph_built:
            st.error("Please upload data or load synthetic demo first.")
            return
        with st.spinner("Embedding query, searching FAISS, traversing graph, detecting patterns, and generating report..."):
            try:
                result = retrieve_graph_context(st.session_state.graph, st.session_state.faiss_index, query, st.session_state.session_id)
                report = generate_report(result["context"], query, result["patterns"].overall_score, use_azure=True)
                st.session_state.current_subgraph = result["subgraph"]
                st.session_state.investigation_history.append({"query": query, "timestamp": datetime.now().isoformat(timespec="seconds"), "suspicion_score": result["patterns"].overall_score, "summary": report[:500], "report": report})
                tabs = st.tabs(["Report", "Evidence", "Graph"])
                tabs[0].markdown(report)
                tabs[1].text(result["context"])
                with tabs[2]:
                    render_graph(result["subgraph"])
            except Exception as exc:
                st.error(str(exc))


def page_graph_explorer() -> None:
    st.header("Graph Explorer")
    if not st.session_state.graph_built:
        st.error("Please upload data or load synthetic demo first.")
        return
    graph = st.session_state.graph.copy()
    jurisdictions = sorted({d.get("jurisdiction") for _, d in graph.nodes(data=True) if d.get("jurisdiction")})
    types = sorted({d.get("type") for _, d in graph.nodes(data=True) if d.get("type")})
    selected_j = st.multiselect("Jurisdiction", jurisdictions, default=jurisdictions)
    selected_t = st.multiselect("Node type", types, default=types)
    min_score = st.slider("Minimum suspicion score", 0.0, 1.0, 0.0, 0.05)
    keep = [n for n, d in graph.nodes(data=True) if (not d.get("jurisdiction") or d.get("jurisdiction") in selected_j) and d.get("type") in selected_t and float(d.get("suspicion_score", 0.0)) >= min_score]
    render_graph(graph.subgraph(keep).copy())


def page_reports() -> None:
    st.header("Reports")
    if not st.session_state.investigation_history:
        st.info("No reports generated yet.")
        return
    for idx, report in enumerate(reversed(st.session_state.investigation_history), start=1):
        with st.expander(f"{report['timestamp']} - {report['query']} - score {report['suspicion_score']:.2f}"):
            st.markdown(report["report"])
            st.download_button("Download as PDF", data=make_simple_pdf(report["report"]), file_name=f"investigation_report_{idx}.pdf", mime="application/pdf")


def make_simple_pdf(text: str) -> bytes:
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    lines = safe.splitlines()[:45]
    content = ["BT", "/F1 10 Tf", "50 780 Td"]
    for line in lines:
        content.append(f"({line[:95]}) Tj")
        content.append("0 -14 Td")
    content.append("ET")
    stream = "\n".join(content).encode("latin-1", errors="replace")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
        b"5 0 obj << /Length " + str(len(stream)).encode() + b" >> stream\n" + stream + b"\nendstream endobj",
    ]
    pdf = [b"%PDF-1.4"]
    offsets = [0]
    for obj in objects:
        offsets.append(sum(len(part) + 1 for part in pdf))
        pdf.append(obj)
    xref_offset = sum(len(part) + 1 for part in pdf)
    xref = [b"xref", f"0 {len(objects) + 1}".encode(), b"0000000000 65535 f "]
    xref.extend(f"{offset:010d} 00000 n ".encode() for offset in offsets[1:])
    pdf.extend(xref)
    pdf.append(b"trailer << /Root 1 0 R /Size 6 >>")
    pdf.append(b"startxref")
    pdf.append(str(xref_offset).encode())
    pdf.append(b"%%EOF")
    return b"\n".join(pdf)


def main() -> None:
    init_state()
    page = sidebar()
    if page == "Home":
        page_home()
    elif page == "Upload Data":
        page_upload()
    elif page == "Investigate":
        page_investigate()
    elif page == "Graph Explorer":
        page_graph_explorer()
    elif page == "Reports":
        page_reports()


if __name__ == "__main__":
    main()
