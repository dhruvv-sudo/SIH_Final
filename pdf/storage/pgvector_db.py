import logging
from typing import List, Dict, Any, Optional, Tuple, Callable
import numpy as np

from storage.vector_db import VectorDatabase, Document
from database import SessionLocal, DocumentChunkDB, IS_POSTGRES, HAS_PGVECTOR
from sqlalchemy import select, or_, text
from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)

class PostgresVectorDatabase(VectorDatabase):
    def __init__(self, dimension: int = 384):
        super().__init__(dimension)
        # For sparse retrieval if postgres full text search isn't sufficient
        self._bm25_corpus = []
        self._bm25_docs = []
        self._bm25 = None
        self._refresh_bm25()

    def _refresh_bm25(self):
        # Build local BM25 index from DB
        db = SessionLocal()
        try:
            self._last_chunk_count = db.query(DocumentChunkDB).count()
            chunks = [chunk for chunk in db.query(DocumentChunkDB).all() if chunk.text]
            self._bm25_docs = chunks
            self._bm25_corpus = [chunk.text.split() for chunk in chunks]
            if self._bm25_corpus:
                self._bm25 = BM25Okapi(self._bm25_corpus)
            else:
                self._bm25 = None
        finally:
            db.close()

    def add_document(self, document: Document) -> str:
        db = SessionLocal()
        try:
            embedding_val = document.embedding.tolist() if document.embedding is not None else None
            chunk = DocumentChunkDB(
                id=document.id,
                document_id=document.metadata.get("document_id"),
                text=document.text,
                chunk_index=document.metadata.get("chunk_id", 0),
                embedding=embedding_val,
                metadata_=document.metadata
            )
            db.add(chunk)
            db.commit()
            
            # Update BM25 incrementally or refresh
            if chunk.text:
                self._bm25_docs.append(chunk)
                self._bm25_corpus.append(chunk.text.split())
                self._bm25 = BM25Okapi(self._bm25_corpus)
                
            return document.id
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to add document to Postgres DB: {e}")
            raise
        finally:
            db.close()

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        filter_func: Optional[Callable[[Document], bool]] = None
    ) -> List[Tuple[Document, float]]:
        
        db = SessionLocal()
        try:
            if IS_POSTGRES and HAS_PGVECTOR:
                # Use native pgvector
                embedding_list = query_embedding.tolist()
                stmt = select(DocumentChunkDB).order_by(
                    DocumentChunkDB.embedding.cosine_distance(embedding_list)
                ).limit(top_k * 4)

                results = db.execute(stmt).scalars().all()
                docs = []
                for r in results:
                    doc = self._to_document(r)
                    if filter_func is not None and not filter_func(doc):
                        continue
                    docs.append((doc, 1.0))
                return docs[:top_k]
            else:
                chunks = db.query(DocumentChunkDB).all()
                results = []
                for c in chunks:
                    if not c.embedding:
                        continue
                    doc = self._to_document(c)
                    if filter_func is not None and not filter_func(doc):
                        continue
                    doc_emb = np.array(c.embedding)
                    similarity = np.dot(query_embedding, doc_emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(doc_emb) + 1e-9)
                    results.append((doc, float(similarity)))

                results.sort(key=lambda x: x[1], reverse=True)
                return results[:top_k]
        finally:
            db.close()
            
    def keyword_search(self, query: str, top_k: int = 5, filter_func: Optional[Callable[[Document], bool]] = None) -> List[Tuple[Document, float]]:
        db = SessionLocal()
        try:
            current_count = db.query(DocumentChunkDB).count()
            if getattr(self, '_last_chunk_count', -1) != current_count:
                self._refresh_bm25()
        finally:
            db.close()
            
        if not getattr(self, '_bm25', None) or not getattr(self, '_bm25_docs', None):
            return []
            
        tokenized_query = query.split()
        scores = self._bm25.get_scores(tokenized_query)
        
        top_n = np.argsort(scores)[::-1][:top_k * 4]
        results = []
        for idx in top_n:
            if scores[idx] > 0:
                document = self._to_document(self._bm25_docs[idx])
                if filter_func is not None and not filter_func(document):
                    continue
                results.append((document, float(scores[idx])))
        return results[:top_k]

    def _to_document(self, chunk: DocumentChunkDB) -> Document:
        return Document(
            id=chunk.id,
            text=chunk.text,
            metadata=chunk.metadata_ or {},
            embedding=np.array(chunk.embedding) if chunk.embedding else None
        )

    def delete_document(self, doc_id: str) -> bool:
        db = SessionLocal()
        try:
            # Note doc_id here is actually the chunk ID based on the VectorDatabase interface,
            # or logical document_id based on how RAGEngine calls it.
            # RAGEngine calls it with logical document_id from metadata!
            chunks = db.query(DocumentChunkDB).filter(
                or_(
                    DocumentChunkDB.id == doc_id,
                    DocumentChunkDB.document_id == doc_id
                )
            ).all()
            
            if not chunks:
                return False
                
            for c in chunks:
                db.delete(c)
            db.commit()
            self._refresh_bm25()
            return True
        finally:
            db.close()

    def count_documents(self) -> int:
        db = SessionLocal()
        try:
            return db.query(DocumentChunkDB).count()
        finally:
            db.close()
            
    def clear(self) -> None:
        db = SessionLocal()
        try:
            db.query(DocumentChunkDB).delete()
            db.commit()
            self._refresh_bm25()
        finally:
            db.close()
            
    # Unused for Postgres backed
    def get_document(self, doc_id: str) -> Optional[Document]: pass
    def save(self, directory: str) -> None: pass
    @classmethod
    def load(cls, directory: str): pass


    def add_documents(self, documents: List[Document]) -> List[str]:
        db = SessionLocal()
        ids = []
        try:
            for doc in documents:
                embedding_val = doc.embedding.tolist() if doc.embedding is not None else None
                chunk = DocumentChunkDB(
                    id=doc.id,
                    document_id=doc.metadata.get("document_id"),
                    text=doc.text,
                    chunk_index=doc.metadata.get("chunk_id", 0),
                    embedding=embedding_val,
                    metadata_=doc.metadata
                )
                db.add(chunk)
                ids.append(doc.id)
                if chunk.text:
                    self._bm25_docs.append(chunk)
                    self._bm25_corpus.append(chunk.text.split())
            db.commit()
            if self._bm25_corpus:
                self._bm25 = BM25Okapi(self._bm25_corpus)
            return ids
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to add documents to Postgres DB: {e}")
            raise
        finally:
            db.close()
