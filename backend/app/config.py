from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "Hybrid RAG Document & Medical Report Assistant"
    environment: str = "development"
    api_prefix: str = "/api/v1"
    database_url: str = "postgresql+asyncpg://rag:rag_password@localhost:5432/hybrid_rag"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    embedding_provider: str = "google"
    google_embedding_model: str = "gemini-embedding-001"
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 768
    reranker_enabled: bool = True
    reranker_model: str = "ms-marco-MiniLM-L-12-v2"
    top_k_bm25: int = 20
    top_k_vector: int = 20
    top_k_final: int = 5
    rrf_k: int = 60
    min_confidence: float = 0.35
    upload_dir: str = "./data/uploads"
    max_upload_mb: int = 20
    cache_maxsize: int = 512
    cache_ttl_seconds: int = 300
    cors_origins: str = "http://localhost:5173"


        # Authentication
    jwt_secret_key: str = "dev-only-change-this-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
