"""텍스트 청킹: 토큰 기반 오버랩 분할"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import settings
from ingestion.parsers import ParsedChunk


@dataclass
class DocumentChunk:
    text: str
    metadata: dict = field(default_factory=dict)


def chunk_parsed(
    parsed_chunks: List[ParsedChunk],
    file_id: str,
    file_name: str,
    folder_path: str,
    modified_time: str,
) -> List[DocumentChunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
    )

    result: List[DocumentChunk] = []
    for pc in parsed_chunks:
        sub_texts = splitter.split_text(pc.text)
        for idx, sub in enumerate(sub_texts):
            if not sub.strip():
                continue
            result.append(
                DocumentChunk(
                    text=sub,
                    metadata={
                        "file_id": file_id,
                        "file_name": file_name,
                        "folder_path": folder_path,
                        "sheet_or_page": pc.sheet_or_page,
                        "chunk_index": idx,
                        "modified_time": modified_time,
                    },
                )
            )
    return result
