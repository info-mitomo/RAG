# 회사 문서 RAG 시스템

Google Drive에 저장된 회사 문서(Excel, PDF, DOCX)를 기반으로  
자연어 질의응답을 제공하는 RAG(Retrieval-Augmented Generation) 시스템입니다.

## 아키텍처

```
Google Drive (3TB 데이터 파일)
        │
        ▼
  ┌─────────────┐
  │  Ingestion  │  Excel / PDF / DOCX 파싱 → 청킹
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │  ChromaDB   │  벡터 인덱스 (로컬 영구 저장)
  └──────┬──────┘
         │
    사용자 질문
         │
         ▼
  ┌─────────────┐
  │  Retriever  │  유사 문서 Top-K 검색
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │   Claude    │  컨텍스트 기반 답변 생성
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │  Streamlit  │  웹 챗봇 UI
  └─────────────┘
```

## 사전 준비

### 1. API 키 발급
- **Anthropic**: https://console.anthropic.com → API Keys
- **OpenAI**: https://platform.openai.com → API Keys (임베딩 전용)

### 2. Google Drive 서비스 계정 설정

1. [Google Cloud Console](https://console.cloud.google.com) → 새 프로젝트 생성
2. **API 및 서비스** → **라이브러리** → `Google Drive API` 활성화
3. **서비스 계정** 생성 → JSON 키 다운로드
4. `credentials/service_account.json` 위치에 저장
5. 해당 서비스 계정 이메일을 Google Drive 폴더에 **뷰어** 권한으로 공유

### 3. 환경 변수 설정

```bash
cp .env.example .env
# .env 파일을 열어 API 키 및 폴더 ID 입력
```

**Google Drive 폴더 ID 확인 방법:**  
폴더를 열면 URL이 `https://drive.google.com/drive/folders/<FOLDER_ID>` 형태입니다.

---

## 실행 방법

### Docker (권장)

```bash
# 1) 최초 인덱싱 (전체 문서 처리)
docker compose --profile indexer run indexer python pipeline.py --mode full

# 2) 챗봇 UI 시작
docker compose up chatbot

# 브라우저: http://localhost:8501
```

### 로컬 Python

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1) 인덱싱
python pipeline.py --mode full

# 2) 챗봇 UI
streamlit run ui/app.py
```

---

## 인덱싱 전략

| 모드 | 명령 | 설명 |
|------|------|------|
| 전체 재색인 | `python pipeline.py --mode full` | 모든 파일 처리 (최초 실행) |
| 증분 인덱싱 | `python pipeline.py --mode incremental` | 신규 파일만 추가 |
| 특정 폴더 | `python pipeline.py --folder-id <ID>` | 지정 폴더만 처리 |

> **팁**: cron 또는 Cloud Scheduler로 `incremental` 모드를 매일 실행하면  
> Google Drive 신규 파일이 자동으로 인덱싱됩니다.

---

## 비용 추정 (3TB 데이터 파일 기준)

| 항목 | 내용 | 월 비용 |
|------|------|---------|
| OpenAI 임베딩 | text-embedding-3-small, 최초 1회 인덱싱 | ~$30 (약 2억 토큰 추정) |
| Claude API | 질의응답 (500회/월 기준) | ~$5 |
| Google Drive | 기존 유료 계정 사용 | $0 추가 비용 |
| ChromaDB | 로컬 실행 | $0 |

---

## 디렉토리 구조

```
RAG/
├── config.py              # 설정 (pydantic-settings)
├── pipeline.py            # 인덱싱 파이프라인 CLI
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── credentials/           # Google 서비스 계정 JSON (gitignore)
├── chroma_db/             # ChromaDB 데이터 (gitignore)
├── ingestion/
│   ├── google_drive.py    # Drive API 연동 (파일 목록/다운로드)
│   ├── parsers.py         # Excel/PDF/DOCX/TXT/CSV 파서
│   └── chunker.py         # 텍스트 청킹
├── embeddings/
│   └── embedder.py        # OpenAI 임베딩 (배치)
├── vectorstore/
│   └── chroma_store.py    # ChromaDB CRUD
├── retrieval/
│   └── retriever.py       # 유사도 검색
├── llm/
│   └── claude_client.py   # Claude API (스트리밍)
└── ui/
    └── app.py             # Streamlit 챗봇
```
