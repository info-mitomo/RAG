"""ChromaDB 벡터 스토어 래퍼"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import chromadb
from chromadb.config import Settings as ChromaSettings
from loguru import logger

from config import settings
from embeddings.embedder import Embedder
from ingestion.chunker import DocumentChunk


class ChromaVectorStore:
    def __init__(self) -> None:
        self._client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._embedder = Embedder()
        logger.info(
            f"ChromaDB ready — collection '{settings.chroma_collection_name}' "
            f"({self._collection.count()} docs)"
        )

    # ── 인덱싱 ────────────────────────────────────────────────────────────

    def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        if not chunks:
            return

        texts = [c.text for c in chunks]
        embeddings = self._embedder.embed_documents(texts)
        ids = [
            f"{c.metadata['file_id']}_{c.metadata['sheet_or_page']}_{c.metadata['chunk_index']}"
            for c in chunks
        ]

        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=[c.metadata for c in chunks],
        )
        logger.info(f"Upserted {len(chunks)} chunks into ChromaDB")

    def delete_by_file_id(self, file_id: str) -> None:
        self._collection.delete(where={"file_id": file_id})
        logger.info(f"Deleted chunks for file_id={file_id}")

    # ── 검색 ────────────────────────────────────────────────────────────

    def query(
        self,
        query_text: str,
        top_k: Optional[int] = None,
        where: Optional[Dict] = None,
    ) -> List[Tuple[str, Dict, float]]:
        """(document_text, metadata, distance) 리스트 반환."""
        k = top_k or settings.top_k_results
        query_embedding = self._embedder.embed_query(query_text)

        kwargs: Dict = {
            "query_embeddings": [query_embedding],
            "n_results": k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        result = self._collection.query(**kwargs)

        docs = result["documents"][0]
        metas = result["metadatas"][0]
        dists = result["distances"][0]

        return list(zip(docs, metas, dists))

    def count(self) -> int:
        return self._collection.count()
