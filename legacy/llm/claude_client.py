"""Claude API 래퍼 (스트리밍 지원)"""
from __future__ import annotations

from typing import Iterator, List

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings

SYSTEM_PROMPT = """당신은 회사 내부 문서를 기반으로 질문에 답변하는 AI 어시스턴트입니다.

규칙:
1. 제공된 컨텍스트 문서에 근거하여 답변하세요.
2. 컨텍스트에 없는 내용은 "해당 정보를 문서에서 찾을 수 없습니다"라고 명확히 밝히세요.
3. 출처(파일명, 시트명/페이지)를 답변에 포함하세요.
4. 한국어로 답변하세요.
5. 숫자나 수치 데이터는 정확하게 인용하세요.
"""


class ClaudeClient:
    def __init__(self) -> None:
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self._model = settings.claude_model

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    def answer(self, question: str, context: str) -> str:
        user_message = f"""다음 문서들을 참고하여 질문에 답변해주세요.

=== 참고 문서 ===
{context}

=== 질문 ===
{question}
"""
        message = self._client.messages.create(
            model=self._model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        return message.content[0].text

    def answer_stream(
        self, question: str, context: str
    ) -> Iterator[str]:
        user_message = f"""다음 문서들을 참고하여 질문에 답변해주세요.

=== 참고 문서 ===
{context}

=== 질문 ===
{question}
"""
        with self._client.messages.stream(
            model=self._model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        ) as stream:
            for text in stream.text_stream:
                yield text
