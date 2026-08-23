import numpy as np

from llm.model import LocalLLM
from rag.engine import RAGEngine


class DummyEmbedder:
    def __init__(self):
        self.dimension = 3

    def embed(self, texts):
        if isinstance(texts, str):
            texts = [texts]
        return np.array([[1.0, 0.0, 0.0] for _ in texts], dtype=float)


class DummyVectorDB:
    def __init__(self):
        self.documents = {
            "doc_a": type("Doc", (), {"id": "doc_a", "text": "Alpha beta gamma", "metadata": {"document_id": "doc_a"}})(),
            "doc_b": type("Doc", (), {"id": "doc_b", "text": "Gamma delta", "metadata": {"document_id": "doc_b"}})(),
        }

    def add_documents(self, documents):
        return [doc.id for doc in documents]

    def search(self, query_embedding, top_k=5, filter_func=None):
        results = []
        for doc in self.documents.values():
            if filter_func and not filter_func(doc):
                continue
            results.append((doc, 0.9))
        return results[:top_k]

    def count_documents(self):
        return len(self.documents)

    def clear(self):
        self.documents = {}


def test_rag_search_respects_document_id_list_filter():
    rag = RAGEngine(embedder=DummyEmbedder(), vector_db=DummyVectorDB(), llm=None, top_k=5, search_type="hybrid")
    results = rag.search("alpha", filter_dict={"document_id": ["doc_a"]})
    assert len(results) == 1
    assert results[0]["metadata"]["document_id"] == "doc_a"


def test_local_llm_uses_context_to_answer_question():
    llm = LocalLLM()
    prompt = "Context:\n[Citation 1] The document says the project deadline is 30 September.\n\nQuestion: What is the deadline?\n"
    answer = llm.generate_response(prompt, max_tokens=128)
    assert "30 September" in answer or "deadline" in answer.lower()
