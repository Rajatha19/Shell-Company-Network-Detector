# Shell Company Network Detector

Shell Company Network Detector is a Streamlit application for exploring suspicious corporate ownership networks. It combines a heterogeneous knowledge graph, FAISS vector retrieval, NetworkX graph analytics, Neo4j AuraDB integration, and Azure OpenAI report generation to help investigators identify circular ownership, nominee directors, shared-address clusters, offshore chains, and other shell-company signatures.

The app can run immediately with synthetic demo data, so you can inspect the full workflow before connecting cloud services. When Azure OpenAI credentials are configured, generated investigation reports use the Azure OpenAI `AzureOpenAI` client. When Neo4j AuraDB credentials are configured, graph data can be written to a session-isolated Neo4j graph.

## Graph RAG Concepts Used

- Multi-hop ownership traversal up to 10 hops
- Cycle detection for circular ownership
- Leiden-style community detection with a NetworkX local fallback
- PageRank centrality scoring
- Hybrid retrieval with FAISS vector search plus graph traversal
- Subgraph extraction and serialisation for LLM context
- Temporal knowledge graph edges with `valid_from` and `valid_to`
- Adversarial suspicious-pattern detection before LLM analysis
- Global retrieval through communities and local retrieval through ownership paths
- Weighted edge traversal using accumulated ownership percentages
- Entity resolution for duplicate names
- Heterogeneous KG node and edge types

## Prerequisites

- Python 3.13
- Neo4j AuraDB Free account for cloud graph persistence
- Azure OpenAI resource with chat and embedding deployments
- No Docker, Kubernetes, desktop app, or system-level package install is required

## Setup

```powershell
cd shell_detector
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` with your Azure OpenAI and Neo4j credentials.

Optional spaCy model:

```powershell
python -m spacy download en_core_web_lg
```

## Neo4j AuraDB Free Credentials

1. Create or sign in to Neo4j Aura.
2. Create a free database instance.
3. Copy the connection URI, username, and password.
4. Put them in `.env` as `NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_PASSWORD`.

## Azure OpenAI Credentials

1. Create an Azure OpenAI resource in Azure.
2. Deploy a chat model, for example `gpt-4o`.
3. Deploy an embedding model, for example `text-embedding-ada-002`.
4. Copy the endpoint, API key, API version, and deployment names into `.env`.

## Run

```powershell
streamlit run app.py
```

## Synthetic Demo Data

Open the app and click **Load Synthetic Demo Data** in the sidebar. The generator creates:

- 50 companies
- 20 persons
- 100+ ownership relationships
- 200 transactions
- Circular ownership structures
- Shared-address clusters
- Nominee director patterns
- Offshore chains

The generated CSV files are stored in `data/synthetic/`.

## Folder Structure

- `app.py` - Streamlit UI and page routing
- `config/` - environment and settings validation
- `ingestion/` - CSV, PDF, entity extraction, resolution, and graph building
- `graph/` - Neo4j client, cycle detection, community detection, and PageRank
- `retrieval/` - FAISS, embeddings, traversal, suspicious-pattern detection, and subgraph context
- `rag/` - Azure OpenAI client and report generation
- `visualisation/` - streamlit-agraph and pyvis rendering
- `data/synthetic/` - synthetic data generator and generated CSVs
- `data/uploads/` - uploaded files
- `utils/` - shared helpers

## Troubleshooting

- `Neo4j connection failed. Check .env credentials.`: verify the AuraDB URI, username, password, and network access.
- `Azure OpenAI API error. Check API key and deployment name.`: verify the endpoint, API key, deployment names, and API version.
- `Please upload data or load synthetic demo first.`: build a graph before running investigations.
- `Run: python -m spacy download en_core_web_lg`: install the spaCy model for PDF/entity extraction workflows.
- Empty graph traversal: broaden the investigation query or load richer source data.
