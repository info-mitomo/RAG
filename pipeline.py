"""
인덱싱 파이프라인 실행 스크립트

사용법:
  # 전체 인덱싱 (처음 실행 또는 전체 재색인)
  python pipeline.py --mode full

  # 특정 폴더만 인덱싱
  python pipeline.py --mode full --folder-id <FOLDER_ID>

  # 이미 인덱싱된 파일 ID 목록을 기반으로 신규/변경 파일만 처리
  python pipeline.py --mode incremental
"""
from __future__ import annotations

import argparse
import sys
from typing import Optional

from loguru import logger
from tqdm import tqdm

from config import settings
from ingestion.chunker import chunk_parsed
from ingestion.google_drive import GoogleDriveClient
from ingestion.parsers import parse
from vectorstore.chroma_store import ChromaVectorStore


def run_ingestion(
    mode: str = "full",
    folder_id: Optional[str] = None,
) -> None:
    logger.info(f"Starting ingestion — mode={mode}")

    drive = GoogleDriveClient()
    store = ChromaVectorStore()

    folder_ids = [folder_id] if folder_id else settings.drive_folder_ids
    if not folder_ids:
        logger.error("GOOGLE_DRIVE_FOLDER_IDS가 .env에 설정되지 않았습니다.")
        sys.exit(1)

    # 증분 모드: 이미 인덱싱된 file_id 세트 조회
    indexed_ids: set = set()
    if mode == "incremental":
        result = store._collection.get(include=["metadatas"])
        indexed_ids = {m["file_id"] for m in result["metadatas"]}
        logger.info(f"Already indexed: {len(indexed_ids)} unique files")

    files = list(drive.list_files(folder_ids))
    logger.info(f"Found {len(files)} supported files in Google Drive")

    processed = skipped = errors = 0
    batch: list = []

    for drive_file in tqdm(files, desc="Processing files"):
        if mode == "incremental" and drive_file.id in indexed_ids:
            skipped += 1
            continue

        try:
            data = drive.download(drive_file)
            parsed_chunks = parse(data, drive_file.extension, drive_file.name)
            if not parsed_chunks:
                skipped += 1
                continue

            doc_chunks = chunk_parsed(
                parsed_chunks,
                file_id=drive_file.id,
                file_name=drive_file.name,
                folder_path=drive_file.folder_path,
                modified_time=drive_file.modified_time,
            )
            batch.extend(doc_chunks)
            processed += 1

            # 배치 단위로 ChromaDB에 저장 (메모리 관리)
            if len(batch) >= settings.batch_size * 10:
                store.add_chunks(batch)
                batch.clear()

        except Exception as exc:
            logger.error(f"Failed [{drive_file.name}]: {exc}")
            errors += 1

    if batch:
        store.add_chunks(batch)

    logger.info(
        f"Ingestion complete — processed={processed}, skipped={skipped}, errors={errors}"
    )
    logger.info(f"Total chunks in store: {store.count():,}")


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG 인덱싱 파이프라인")
    parser.add_argument(
        "--mode",
        choices=["full", "incremental"],
        default="incremental",
        help="full: 전체 재인덱싱 | incremental: 신규 파일만",
    )
    parser.add_argument(
        "--folder-id",
        default=None,
        help="특정 Google Drive 폴더 ID만 처리",
    )
    args = parser.parse_args()

    run_ingestion(mode=args.mode, folder_id=args.folder_id)


if __name__ == "__main__":
    main()
