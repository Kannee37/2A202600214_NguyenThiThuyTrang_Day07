from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """
    An agent that answers questions using a vector knowledge base.

    Retrieval-augmented generation (RAG) pattern:
        1. Retrieve top-k relevant chunks from the store.
        2. Build a prompt with the chunks as context.
        3. Call the LLM to generate an answer.
    """

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self._store = store
        self._llm_fn = llm_fn

    def answer(self, question: str, top_k: int = 3) -> str:
        # TODO: retrieve chunks, build prompt, call llm_fn
        # 1. Retrieve
        chunks = self._store.search(question, top_k=top_k)

        if not chunks:
            return "I don't have enough information to answer this question."

        # 2. Build context
        context = "\n\n".join(
            [f"- {c['content']}" for c in chunks]
        )

        # 3. Build prompt
        prompt = f"""
You are a helpful assistant. Use ONLY the context below to answer the question.

Context:
{context}

Question:
{question}

Answer:
            """
        # 4. Call LLM
        response = self._llm_fn(prompt)

        return response.strip()
