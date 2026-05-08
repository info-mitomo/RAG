"""관련 문서 청크 검색 모듈"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from vectorstore.chroma_store import ChromaVectorStore


@dataclass
class RetrievedChunk:
    text: str
    metadata: Dict
    score: float  # 낮을수록 유사 (cosine distance)


class Retriever:
    def __init__(self, store: Optional[ChromaVectorStore] = None) -> None:
        self._store = store or ChromaVectorStore()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        where: Optional[Dict] = None,
    ) -> List[RetrievedChunk]:
        raw = self._store.query(query, top_k=top_k, where=where)
        return [
            RetrievedChunk(text=doc, metadata=meta, score=dist)
            for doc, meta, dist in raw
        ]

    def format_context(self, chunks: List[RetrievedChunk]) -> str:
        parts = []
        for i, chunk in enumerate(chunks, 1):
            meta = chunk.metadata
            source = f"{meta.get('folder_path', '')}/{meta.get('file_name', '')} [{meta.get('sheet_or_page', '')}]"
            parts.append(f"[출처 {i}] {source}\n{chunk.text}")
        return "\n\n---\n\n".join(parts)
