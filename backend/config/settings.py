from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment / .env (data container)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: str = ""
    qdrant_url: str = ""
    qdrant_api_key: str = ""
    tavily_api_key: str = ""

    database_url: str = "postgresql+psycopg://solar:solar@localhost:5433/solar"

    qdrant_verify_ssl: bool = True

    qdrant_collection: str = "solar_knowledge"
    embedding_model: str = "gemini-embedding-001"
    llm_model: str = "gemini-2.5-pro"
    vector_size: int = 768
    top_k: int = 5

    chunk_size_chars: int = 2048
    chunk_overlap_chars: int = 256
    max_web_results: int = 5
    tavily_max_query_chars: int = 400
    max_gap_searches: int = 4
    max_loop_depth: int = 2
