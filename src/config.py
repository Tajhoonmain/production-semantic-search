"""Configuration management."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # API Keys
    openai_api_key: str
    embedding_model: str = "text-embedding-ada-002"
    
    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    
    # Database
    database_url: str = "sqlite:///./knowledge_base.db"
    
    # FAISS
    faiss_index_path: str = "./data/faiss_index"
    
    # Celery
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    
    # Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # Chunking
    default_chunk_size: int = 1000
    default_chunk_overlap: int = 200
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

