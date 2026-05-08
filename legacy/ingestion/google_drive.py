"""Google Drive 파일 목록 조회 및 다운로드 모듈"""
from __future__ import annotations

import io
import os
from dataclasses import dataclass, field
from typing import Iterator, List, Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from loguru import logger

from config import settings

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

# RAG 대상 MIME 타입 → 파일 확장자 매핑
SUPPORTED_MIME_TYPES = {
    # Excel
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-excel": ".xls",
    # Google Sheets → xlsx 변환 다운로드
    "application/vnd.google-apps.spreadsheet": ".xlsx",
    # PDF
    "application/pdf": ".pdf",
    # Word
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc",
    # Google Docs → docx 변환 다운로드
    "application/vnd.google-apps.document": ".docx",
    # 텍스트
    "text/plain": ".txt",
    "text/csv": ".csv",
}

# Google Workspace 문서는 별도 export MIME 타입 사용
EXPORT_MIME_MAP = {
    "application/vnd.google-apps.spreadsheet": (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ),
    "application/vnd.google-apps.document": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
}


@dataclass
class DriveFile:
    id: str
    name: str
    mime_type: str
    size: int = 0
    folder_path: str = ""
    modified_time: str = ""
    extension: str = field(init=False)

    def __post_init__(self) -> None:
        self.extension = SUPPORTED_MIME_TYPES.get(self.mime_type, "")


class GoogleDriveClient:
    def __init__(self) -> None:
        creds = service_account.Credentials.from_service_account_file(
            settings.google_service_account_file,
            scopes=SCOPES,
        )
        self._service = build("drive", "v3", credentials=creds)

    def list_files(
        self,
        folder_ids: Optional[List[str]] = None,
    ) -> Iterator[DriveFile]:
        """지정된 폴더(들) 내 지원 파일을 재귀적으로 yield."""
        targets = folder_ids or settings.drive_folder_ids
        skip = set(settings.skip_mime_types_list)

        for folder_id in targets:
            yield from self._walk_folder(folder_id, skip, parent_path="")

    def _walk_folder(
        self,
        folder_id: str,
        skip_mimes: set,
        parent_path: str,
    ) -> Iterator[DriveFile]:
        page_token = None
        query = f"'{folder_id}' in parents and trashed = false"

        while True:
            resp = (
                self._service.files()
                .list(
                    q=query,
                    pageSize=200,
                    fields="nextPageToken, files(id, name, mimeType, size, modifiedTime)",
                    pageToken=page_token,
                )
                .execute()
            )

            for item in resp.get("files", []):
                mime = item["mimeType"]

                if mime == "application/vnd.google-apps.folder":
                    folder_name = os.path.join(parent_path, item["name"])
                    yield from self._walk_folder(item["id"], skip_mimes, folder_name)
                elif mime in skip_mimes:
                    continue
                elif mime in SUPPORTED_MIME_TYPES:
                    yield DriveFile(
                        id=item["id"],
                        name=item["name"],
                        mime_type=mime,
                        size=int(item.get("size", 0)),
                        folder_path=parent_path,
                        modified_time=item.get("modifiedTime", ""),
                    )

            page_token = resp.get("nextPageToken")
            if not page_token:
                break

    def download(self, drive_file: DriveFile) -> bytes:
        """DriveFile 내용을 bytes로 반환."""
        if drive_file.mime_type in EXPORT_MIME_MAP:
            export_mime = EXPORT_MIME_MAP[drive_file.mime_type]
            request = self._service.files().export_media(
                fileId=drive_file.id, mimeType=export_mime
            )
        else:
            request = self._service.files().get_media(fileId=drive_file.id)

        buf = io.BytesIO()
        downloader = MediaIoBaseDownload(buf, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        logger.debug(f"Downloaded: {drive_file.folder_path}/{drive_file.name}")
        return buf.getvalue()
