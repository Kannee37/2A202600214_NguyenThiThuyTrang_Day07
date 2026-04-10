from __future__ import annotations

from typing import Any, Callable

from .chunking import _dot, compute_similarity
from .embeddings import _mock_embed
from .models import Document


class EmbeddingStore:
    """
    A vector store for text chunks.

    Tries to use ChromaDB if available; falls back to an in-memory store.
    The embedding_fn parameter allows injection of mock embeddings for tests.
    """
    def __init__(
        self,
        collection_name: str = "documents",
        embedding_fn: Callable[[str], list[float]] | None = None,
    ) -> None:
        self._embedding_fn = embedding_fn or _mock_embed
        self._collection_name = collection_name
        self._use_chroma = False
        self._store: list[dict[str, Any]] = []
        self._collection = None
        self._next_index = 0

        try:
            import chromadb

            # TODO: initialize chromadb client + collection
            self._client = chromadb.Client()
            self._collection = self._client.get_or_create_collection(name=collection_name)
            self._use_chroma = True
        except Exception:
            self._use_chroma = False
            self._collection = None

    def _make_record(self, doc):
        embedding = self._embedding_fn(doc.content)

        record = {
            "id": f"chunk_{self._next_index}",
            "text": doc.content,
            "embedding": embedding,
            "metadata": {**(doc.metadata or {}), "doc_id": doc.id},
        }

        self._next_index += 1
        return record

    def _search_records(self, query: str, records: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        # TODO: run in-memory similarity search over provided records
        query_emb = self._embedding_fn(query)
        results = []

        for r in records:
            score = compute_similarity(query_emb, r["embedding"])

            results.append({
                "id": r["id"],
                "content": r["text"],
                "score": score,
                "metadata": r["metadata"]
            })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def add_documents(self, docs: list[Document]) -> None:
        """
        Embed each document's content and store it.

        For ChromaDB: use collection.add(ids=[...], documents=[...], embeddings=[...])
        For in-memory: append dicts to self._store
        """
        # TODO: embed each doc and add to store
        if self._collection:  # dùng ChromaDB
            ids = []
            texts = []
            embeddings = []
            metadatas = []

            for doc in docs:
                emb = self._embedding_fn(doc.content)

                ids.append(f"chunk_{self._next_index}")
                texts.append(doc.content)
                embeddings.append(emb)
                metadatas.append({**(doc.metadata or {}), "doc_id": doc.id})

                self._next_index += 1

            self._collection.add(
                ids=ids,
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
            )
        else:  # in-memory
            for doc in docs:
                record = self._make_record(doc)
                self._store.append(record)

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """
        Find the top_k most similar documents to query.

        For in-memory: compute dot product of query embedding vs all stored embeddings.
        """
        # TODO: embed query, compute similarities, return top_k
        if self._collection:
            query_emb = self._embedding_fn(query)

            results = self._collection.query(
                query_embeddings=[query_emb],
                n_results=top_k,
            )

            output = []
            for i in range(len(results["ids"][0])):
                output.append({
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "score": results["distances"][0][i],
                    "metadata": results["metadatas"][0][i],
                })

            return output

        return self._search_records(query, self._store, top_k)

    def get_collection_size(self) -> int:
        """Return the total number of stored chunks."""
        # TODO
        if self._use_chroma:
            return self._collection.count()
        return len(self._store)

    def search_with_filter(self, query: str, top_k: int = 3, metadata_filter: dict = None) -> list[dict]:
        """
        Search with optional metadata pre-filtering.

        First filter stored chunks by metadata_filter, then run similarity search.
        """
        # TODO: filter by metadata, then search among filtered chunks
        if self._use_chroma:
            results = self._collection.query(
                query_texts=[query],
                n_results=top_k,
                where=metadata_filter if metadata_filter else None,
            )

            output = []
            for i in range(len(results["documents"][0])):
                output.append({
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                })
            return output

        filtered = self._store

        if metadata_filter:
            def match(meta):
                return all(meta.get(k) == v for k, v in metadata_filter.items())

            filtered = [r for r in self._store if match(r["metadata"])]

        return self._search_records(query, filtered, top_k)

    def delete_document(self, doc_id: str) -> bool:
        """
        Remove all chunks belonging to a document.

        Returns True if any chunks were removed, False otherwise.
        """
        # TODO: remove all stored chunks where metadata['doc_id'] == doc_id
        if self._collection:
            results = self._collection.get(
                where={"doc_id": doc_id},
                include=["ids"]
            )

            if results and results["ids"]:
                self._collection.delete(ids=results["ids"])
        else:
            self._store = [
                r for r in self._store
                if r["metadata"].get("doc_id") != doc_id
            ]