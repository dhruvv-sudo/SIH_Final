import numpy as np

from document.processor import DocumentProcessor
from rag.engine import RAGEngine
from storage.vector_db import Document


class KeywordVectorStore:
    def __init__(self):
        self.documents = {
            "a": Document("alpha confidential", {"tenant_id": "tenant-a"}, np.array([1.0, 0.0])),
            "b": Document("alpha restricted", {"tenant_id": "tenant-b"}, np.array([1.0, 0.0])),
        }

    def search(self, query_embedding, top_k=5, filter_func=None):
        return [
            (document, 1.0)
            for document in self.documents.values()
            if filter_func is None or filter_func(document)
        ][:top_k]

    def add_documents(self, documents):
        return []


def test_processor_preserves_source_document_id(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("A document with enough text to process safely.", encoding="utf-8")

    _, metadata = DocumentProcessor(min_chunk_size=10).process_file(
        source,
        document_id="document-123",
        metadata={"tenant_id": "tenant-a"},
    )

    assert metadata
    assert all(item["document_id"] == "document-123" for item in metadata)
    assert all(item["tenant_id"] == "tenant-a" for item in metadata)


def test_keyword_retrieval_respects_tenant_filter():
    engine = RAGEngine(
        embedder=type("Embedder", (), {"embed": lambda self, text: np.array([[1.0, 0.0]])})(),
        vector_db=KeywordVectorStore(),
        llm=None,
        search_type="keyword",
    )

    results = engine.search("alpha", filter_dict={"tenant_id": "tenant-a"})

    assert [result["metadata"]["tenant_id"] for result in results] == ["tenant-a"]
