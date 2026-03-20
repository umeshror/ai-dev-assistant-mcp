from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings using pydantic-settings."""
    app_name: str = "AI Developer Security Assistant"
    app_version: str = "2.0.0"
    api_v1_str: str = "/api/v1"
    environment: str = "development"
    log_level: str = "INFO"

    # OpenAI Configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-small"

    # RAG Configuration
    data_dir: Path = Path("data")
    policies_file: Path = Path("data/policies.txt")
    faiss_index_path: Path = Path("data/faiss_index")
    retrieval_k: int = 3

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

def get_settings() -> Settings:
    return Settings()
