from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv
import os


ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    AZURE_OPENAI_API_KEY: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_DEPLOYMENT_NAME: str = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "")
    AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT: str = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "")
    NEO4J_URI: str = os.getenv("NEO4J_URI", "")
    NEO4J_USERNAME: str = os.getenv("NEO4J_USERNAME", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")
    DATA_DIR: Path = ROOT_DIR / "data"
    UPLOAD_DIR: Path = ROOT_DIR / "data" / "uploads"
    SYNTHETIC_DIR: Path = ROOT_DIR / "data" / "synthetic"

    def missing(self) -> Dict[str, List[str]]:
        azure = [
            name
            for name in (
                "AZURE_OPENAI_API_KEY",
                "AZURE_OPENAI_ENDPOINT",
                "AZURE_OPENAI_DEPLOYMENT_NAME",
                "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
            )
            if not getattr(self, name)
        ]
        neo4j = [name for name in ("NEO4J_URI", "NEO4J_PASSWORD") if not getattr(self, name)]
        return {"azure": azure, "neo4j": neo4j}

    def validate_azure(self) -> None:
        missing = self.missing()["azure"]
        if missing:
            raise ValueError(f"Azure OpenAI API error. Check API key and deployment name. Missing: {', '.join(missing)}")

    def validate_neo4j(self) -> None:
        missing = self.missing()["neo4j"]
        if missing:
            raise ValueError(f"Neo4j connection failed. Check .env credentials. Missing: {', '.join(missing)}")


settings = Settings()
