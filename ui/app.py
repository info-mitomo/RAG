"""Streamlit 기반 RAG 챗봇 UI"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import streamlit as st
from loguru import logger

from llm.claude_client import ClaudeClient
from retrieval.retriever import Retriever
from vectorstore.chroma_store import ChromaVectorStore

st.set_page_config(
    page_title="회사 문서 AI 검색",
    page_icon="🔍",
    layout="wide",
)


@st.cache_resource
def get_components():
    store = ChromaVectorStore()
    retriever = Retriever(store)
    llm = ClaudeClient()
    return store, retriever, llm


def main() -> None:
    st.title("🔍 회사 문서 AI 검색")
    st.caption("Google Drive 문서 기반 질의응답 시스템")

    store, retriever, llm = get_components()

    # 사이드바
    with st.sidebar:
        st.header("⚙️ 검색 설정")
        top_k = st.slider("참고 문서 수", min_value=1, max_value=10, value=5)
        show_sources = st.checkbox("출처 문서 표시", value=True)
        st.divider()
        st.metric("인덱싱된 청크 수", f"{store.count():,}")
        st.divider()
        if st.button("대화 초기화", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    # 채팅 히스토리 초기화
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # 기존 메시지 출력
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and show_sources and msg.get("sources"):
                with st.expander("📂 참고 문서"):
                    for src in msg["sources"]:
                        st.markdown(
                            f"**{src['file_name']}** › {src['sheet_or_page']}  \n"
                            f"`{src['folder_path']}`  \n"
                            f"유사도: {1 - src['score']:.2%}"
                        )

    # 입력창
    if prompt := st.chat_input("문서에 대해 질문하세요..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("관련 문서 검색 중..."):
                chunks = retriever.retrieve(prompt, top_k=top_k)

            if not chunks:
                answer = "관련 문서를 찾을 수 없습니다. 다른 키워드로 질문해 주세요."
                st.markdown(answer)
                sources = []
            else:
                context = retriever.format_context(chunks)
                sources = [
                    {
                        "file_name": c.metadata.get("file_name", ""),
                        "sheet_or_page": c.metadata.get("sheet_or_page", ""),
                        "folder_path": c.metadata.get("folder_path", ""),
                        "score": c.score,
                    }
                    for c in chunks
                ]

                answer_placeholder = st.empty()
                full_answer = ""
                for token in llm.answer_stream(prompt, context):
                    full_answer += token
                    answer_placeholder.markdown(full_answer + "▌")
                answer_placeholder.markdown(full_answer)
                answer = full_answer

                if show_sources:
                    with st.expander("📂 참고 문서"):
                        for src in sources:
                            st.markdown(
                                f"**{src['file_name']}** › {src['sheet_or_page']}  \n"
                                f"`{src['folder_path']}`  \n"
                                f"유사도: {1 - src['score']:.2%}"
                            )

        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "sources": sources}
        )


if __name__ == "__main__":
    main()
