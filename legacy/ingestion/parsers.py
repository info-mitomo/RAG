"""Excel / PDF / DOCX / TXT / CSV 파서 모음"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import List

import pandas as pd
import pdfplumber
from docx import Document
from loguru import logger


@dataclass
class ParsedChunk:
    """파서에서 반환하는 텍스트 단위."""
    text: str
    sheet_or_page: str = ""  # 시트명 또는 페이지 번호


def parse_excel(data: bytes, filename: str = "") -> List[ParsedChunk]:
    chunks: List[ParsedChunk] = []
    try:
        xl = pd.ExcelFile(io.BytesIO(data))
        for sheet_name in xl.sheet_names:
            df = xl.parse(sheet_name, dtype=str).fillna("")
            # 헤더 + 데이터를 읽기 쉬운 텍스트로 변환
            lines = ["\t".join(df.columns.astype(str))]
            for _, row in df.iterrows():
                line = "\t".join(row.astype(str).tolist())
                if line.strip():
                    lines.append(line)
            text = "\n".join(lines)
            if text.strip():
                chunks.append(ParsedChunk(text=text, sheet_or_page=sheet_name))
    except Exception as exc:
        logger.warning(f"Excel parse error [{filename}]: {exc}")
    return chunks


def parse_pdf(data: bytes, filename: str = "") -> List[ParsedChunk]:
    chunks: List[ParsedChunk] = []
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                if text.strip():
                    chunks.append(ParsedChunk(text=text, sheet_or_page=f"page {i}"))
    except Exception as exc:
        logger.warning(f"PDF parse error [{filename}]: {exc}")
    return chunks


def parse_docx(data: bytes, filename: str = "") -> List[ParsedChunk]:
    chunks: List[ParsedChunk] = []
    try:
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        if text.strip():
            chunks.append(ParsedChunk(text=text, sheet_or_page="document"))
    except Exception as exc:
        logger.warning(f"DOCX parse error [{filename}]: {exc}")
    return chunks


def parse_txt(data: bytes, filename: str = "") -> List[ParsedChunk]:
    try:
        text = data.decode("utf-8", errors="ignore")
        if text.strip():
            return [ParsedChunk(text=text, sheet_or_page="text")]
    except Exception as exc:
        logger.warning(f"TXT parse error [{filename}]: {exc}")
    return []


def parse_csv(data: bytes, filename: str = "") -> List[ParsedChunk]:
    try:
        text_io = io.StringIO(data.decode("utf-8", errors="ignore"))
        reader = csv.reader(text_io)
        lines = ["\t".join(row) for row in reader if any(cell.strip() for cell in row)]
        text = "\n".join(lines)
        if text.strip():
            return [ParsedChunk(text=text, sheet_or_page="csv")]
    except Exception as exc:
        logger.warning(f"CSV parse error [{filename}]: {exc}")
    return []


EXTENSION_PARSER_MAP = {
    ".xlsx": parse_excel,
    ".xls": parse_excel,
    ".pdf": parse_pdf,
    ".docx": parse_docx,
    ".doc": parse_docx,
    ".txt": parse_txt,
    ".csv": parse_csv,
}


def parse(data: bytes, extension: str, filename: str = "") -> List[ParsedChunk]:
    parser = EXTENSION_PARSER_MAP.get(extension.lower())
    if parser is None:
        logger.warning(f"Unsupported extension [{extension}] for {filename}")
        return []
    return parser(data, filename)
