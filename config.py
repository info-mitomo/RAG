from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List
import os


class Settings(BaseSettings):
    # API Keys
    anthropic_api_key: str
    openai_api_key: str

    # Google Drive
    google_service_account_file: str = "credentials/service_account.json"
    google_drive_folder_ids: str = ""

    # ChromaDB
    chroma_persist_dir: str = "./chroma_db"
    chroma_collection_name: str = "company_docs"

    # Models
    embedding_model: str = "text-embedding-3-small"
    claude_model: str = "claude-sonnet-4-6"

    # Chunking
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k_results: int = 5

    # Ingestion
    skip_mime_types: str = (
        "image/jpeg,image/png,image/gif,image/svg+xml,"
        "video/mp4,application/zip,application/x-zip-compressed"
    )
    batch_size: int = 50

    @property
    def drive_folder_ids(self) -> List[str]:
        return [fid.strip() for fid in self.google_drive_folder_ids.split(",") if fid.strip()]

    @property
    def skip_mime_types_list(self) -> List[str]:
        return [m.strip() for m in self.skip_mime_types.split(",") if m.strip()]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
