from __future__ import annotations

from typing import List

from dotenv import load_dotenv
from openai import AzureOpenAI

from config.settings import settings

load_dotenv()


INVESTIGATION_SYSTEM_PROMPT = """
You are a financial crime investigator specialising in shell company
detection and beneficial ownership analysis.

Generate a structured investigation report with:
1. EXECUTIVE SUMMARY - 3-4 sentences, key finding
2. BENEFICIAL OWNERSHIP - Who ultimately controls what and what percentage
3. SUSPICIOUS PATTERNS - Each flagged pattern with evidence
4. RISK ASSESSMENT - Overall risk score (LOW/MEDIUM/HIGH/CRITICAL) with justification
5. RECOMMENDED ACTIONS - Specific next steps for investigators
6. EVIDENCE CITATIONS - Reference specific ownership chains by chain number

Be specific. Cite exact percentages, dates, and entity names.
Never speculate beyond what the graph evidence supports.
Flag when evidence is incomplete.
"""


class AzureLLM:
    def __init__(self):
        self.client = None

    def _client(self) -> AzureOpenAI:
        try:
            settings.validate_azure()
            if self.client is None:
                self.client = AzureOpenAI(
                    api_key=settings.AZURE_OPENAI_API_KEY,
                    api_version=settings.AZURE_OPENAI_API_VERSION,
                    azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                )
            return self.client
        except Exception as exc:
            raise RuntimeError(f"Azure OpenAI API error. Check API key and deployment name. Details: {exc}") from exc

    def generate_investigation_report(self, context: str, query: str) -> str:
        try:
            response = self._client().chat.completions.create(
                model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
                temperature=0.1,
                max_tokens=1500,
                messages=[
                    {"role": "system", "content": INVESTIGATION_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Query: {query}\n\n{context}"},
                ],
            )
            return response.choices[0].message.content or ""
        except Exception as exc:
            raise RuntimeError(f"Azure OpenAI API error. Check API key and deployment name. Details: {exc}") from exc

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        try:
            response = self._client().embeddings.create(model=settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT, input=texts)
            return [item.embedding for item in response.data]
        except Exception as exc:
            raise RuntimeError(f"Azure OpenAI API error. Check API key and deployment name. Details: {exc}") from exc

    def ask_followup(self, context: str, question: str, history: list[dict]) -> str:
        try:
            messages = [{"role": "system", "content": INVESTIGATION_SYSTEM_PROMPT}, *history[-6:], {"role": "user", "content": f"{context}\n\nQuestion: {question}"}]
            response = self._client().chat.completions.create(model=settings.AZURE_OPENAI_DEPLOYMENT_NAME, temperature=0.1, max_tokens=800, messages=messages)
            return response.choices[0].message.content or ""
        except Exception as exc:
            raise RuntimeError(f"Azure OpenAI API error. Check API key and deployment name. Details: {exc}") from exc
