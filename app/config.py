from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    gemini_api_key: str = ""
    llm_model: str = ""
    max_output_tokens: int = 1024
    llm_retry_attempts: int = 3
    chroma_path: str = "chroma_data"
    rag_max_distance: float = 1.2
    rag_collection: str = "docs"
    rag_hybrid: bool = False
    rag_translate: bool = True
    rag_per_url: int = 2
    rag_fetch: int = 20

@lru_cache
def get_settings() -> Settings:
    return Settings()