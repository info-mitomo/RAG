# FastAPI Project

FastAPI 기반 Python 웹 애플리케이션입니다.

## 빠른 시작

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env

uvicorn app.main:app --reload
```

서버 실행 후:
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- 헬스체크: http://localhost:8000/health

## 테스트

```bash
pytest
```

## 디렉터리 구조

```
.
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI 앱 엔트리포인트
│   ├── config.py         # pydantic-settings 기반 설정
│   └── routers/
│       ├── __init__.py
│       └── health.py     # /health 엔드포인트
├── tests/
│   ├── __init__.py
│   └── test_main.py
├── legacy/               # 기존 RAG 시스템 (참고용 보관)
├── requirements.txt
├── .env.example
└── README.md
```

## Legacy RAG 시스템

이전의 Google Drive 기반 RAG 시스템은 `legacy/` 폴더에 보관되어 있습니다.
사용 방법은 `legacy/README.md`를 참고하세요.
