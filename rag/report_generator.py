from __future__ import annotations

from rag.azure_llm import AzureLLM


def local_report(context: str, query: str, suspicion_score: float) -> str:
    risk = "LOW"
    if suspicion_score >= 0.85:
        risk = "CRITICAL"
    elif suspicion_score >= 0.7:
        risk = "HIGH"
    elif suspicion_score >= 0.4:
        risk = "MEDIUM"
    return f"""# Investigation Report

## Executive Summary
Query reviewed: {query}

The retrieved knowledge graph context identifies a {risk} risk profile with an overall suspicion score of {suspicion_score:.2f}. The evidence below is generated from graph traversal, cycle detection, community analysis, and PageRank centrality before any LLM analysis.

## Graph Evidence
```
{context[:3000]}
```

## Recommended Actions
1. Verify beneficial ownership records against primary registry filings.
2. Request source documents for high-centrality companies and directors.
3. Escalate circular ownership, shared-address clusters, and nominee director patterns for enhanced due diligence.
"""


def generate_report(context: str, query: str, suspicion_score: float, use_azure: bool = True) -> str:
    if use_azure:
        try:
            return AzureLLM().generate_investigation_report(context, query)
        except RuntimeError:
            pass
    return local_report(context, query, suspicion_score)
