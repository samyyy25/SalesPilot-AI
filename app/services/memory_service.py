"""
Company Memory / RAG service.

For the demo this uses simple keyword-overlap scoring over
knowledge_base entries — no external vector DB required, so the whole
platform runs with one command. In production, replace `add` / `search`
with calls to a real vector store (pgvector, Chroma, Pinecone, Weaviate)
using embeddings from the configured AI provider. No other module
depends on the implementation details here — they only call
`memory_service.search(...)`.
"""
import re
from typing import List, Dict, Any


class MemoryService:
    def __init__(self):
        # session_id -> list of {"title", "content", "source_type"}
        self._store: Dict[str, List[Dict[str, Any]]] = {}

    def add(self, session_id: str, items: List[Dict[str, Any]]) -> None:
        self._store.setdefault(session_id, []).extend(items)

    def get_all(self, session_id: str) -> List[Dict[str, Any]]:
        return self._store.get(session_id, [])

    def search(self, session_id: str, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        items = self._store.get(session_id, [])
        if not items:
            return []
        q_terms = set(re.findall(r"\w+", query.lower()))

        def score(item):
            terms = set(re.findall(r"\w+", item.get("content", "").lower()))
            return len(q_terms & terms)

        ranked = sorted(items, key=score, reverse=True)
        return ranked[:top_k]


memory_service = MemoryService()
