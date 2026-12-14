
# settings.py

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = PROJECT_ROOT / "config" / "settings.yaml"


class AppSettings(BaseModel):
    name: str
    version: str
    environment: str
    host: str
    port: int
    debug: bool


class ModelSettings(BaseModel):
    embedding_model: str
    reranker_model: str
    ollama_base_url: str
    ollama_model: str
    embedding_device: str
    reranker_device: str


class IngestionSettings(BaseModel):
    supported_extensions: list[str]
    use_ocr_fallback: bool
    remove_configured_boilerplate: bool


class ChunkingSettings(BaseModel):
    target_tokens_min: int
    target_tokens_max: int
    hard_max_tokens: int
    overlap_tokens: int


class RetrievalSettings(BaseModel):
    dense_top_k: int
    sparse_top_k: int
    rrf_k: int
    fused_top_k: int
    rerank_top_k: int
    final_top_k: int
    min_evidence_chunks: int


class GenerationSettings(BaseModel):
    temperature: float
    num_ctx: int
    num_predict: int
    stream: bool
    max_concurrent_requests: int


class LoggingSettings(BaseModel):
    level: str
    save_query_traces: bool
    log_full_evidence: bool


class Settings(BaseModel):
    app: AppSettings
    models: ModelSettings
    ingestion: IngestionSettings
    chunking: ChunkingSettings
    retrieval: RetrievalSettings
    generation: GenerationSettings
    logging: LoggingSettings


def load_settings() -> Settings:

    if not SETTINGS_FILE.exists():
        raise FileNotFoundError(
            f"Settings file not found: {SETTINGS_FILE}"
        )

    with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
        configuration = yaml.safe_load(file)

    return Settings.model_validate(configuration)


settings = load_settings()