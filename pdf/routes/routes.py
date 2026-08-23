"""
FastAPI routes for the RAG system API.
"""

import logging
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Query, Depends, File, UploadFile, Request
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal
import tempfile
import os
import time

from security import limiter, require_roles
from file_security import FileSecurityError, discard_upload, quarantine_upload, release_upload
from encryption import EncryptionConfigurationError, EnvelopeEncryptor

# Configure logging
logger = logging.getLogger(__name__)
LEGACY_QUARANTINE_DIR = os.getenv("QUARANTINE_DIR", "data/quarantine")
LEGACY_MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))


# Define Pydantic models for API requests and responses
class DocumentInput(BaseModel):
    """Input model for adding a document."""
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=255)
    text: str = Field(min_length=1, max_length=2_000_000)
    source: Optional[str] = Field(default=None, max_length=500)
    metadata: Dict[str, Any] = Field(default_factory=dict, max_length=50)


class DocumentsInput(BaseModel):
    """Input model for adding multiple documents."""
    model_config = ConfigDict(extra="forbid")

    documents: List[DocumentInput] = Field(min_length=1, max_length=50)


class QueryInput(BaseModel):
    """Input model for querying the RAG system."""
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    search_type: Literal["semantic", "keyword", "hybrid"] = "hybrid"
    filter_dict: Optional[Dict[str, Any]] = Field(default=None, max_length=50)
    max_tokens: int = Field(default=512, ge=1, le=2000)


class SearchResult(BaseModel):
    """Model for search results."""
    id: str
    text: str
    metadata: Dict[str, Any]
    score: float


class RAGResponse(BaseModel):
    """Model for RAG system responses."""
    query: str
    response: str
    retrieved_documents: List[SearchResult]
    search_type: str


class HealthResponse(BaseModel):
    """Model for system health check responses."""
    status: str
    version: str
    document_count: int
    message: Optional[str] = None


# Class to define API routes
class RAGAPIRouter:
    """FastAPI router for the RAG system API."""
    
    def __init__(self, app: FastAPI, rag_engine):
        """
        Initialize the API router.
        
        Args:
            app: FastAPI application
            rag_engine: RAG engine instance
        """
        self.app = app
        self.rag_engine = rag_engine
        
        # Register routes
        self._register_routes()
    
    def _register_routes(self):
        """Register all API routes."""
        read_roles = ("viewer", "contributor", "document_owner", "workspace_admin", "tenant_admin", "security_admin")
        write_roles = ("contributor", "document_owner", "workspace_admin", "tenant_admin", "security_admin")
        admin_roles = ("tenant_admin", "security_admin")
        
        @self.app.post("/documents", response_model=Dict[str, Any], summary="Add documents to the system")
        @limiter.limit("10/minute")
        async def add_documents(request: Request, documents: DocumentsInput, user: dict = Depends(require_roles(*write_roles))):
            """
            Add documents to the search index.
            
            - **documents**: List of documents with text and metadata
            
            Returns:
                Status and number of documents added
            """
            try:
                # Extract text and metadata
                texts = [doc.text for doc in documents.documents]
                metadata = [
                    {
                        **doc.metadata,
                        "title": doc.title,
                        "source": doc.source or "API upload",
                        "tenant_id": user["tenant_id"],
                        "user_id": user["uid"],
                    }
                    for doc in documents.documents
                ]
                
                # Add to RAG engine
                doc_ids = self.rag_engine.add_documents(texts, metadata)
                
                return {
                    "status": "success",
                    "message": f"Added {len(doc_ids)} documents",
                    "document_ids": doc_ids
                }
            except Exception:
                logger.exception("Error adding documents")
                raise HTTPException(status_code=500, detail="Unable to add documents")
        
        @self.app.post("/upload", response_model=Dict[str, Any], summary="Upload and process document files")
        @limiter.limit("10/minute")
        async def upload_document(
            request: Request,
            file: UploadFile = File(...),
            chunk_size: int = Query(1000, ge=100, le=5000),
            chunk_overlap: int = Query(200, ge=0, le=500),
            user: dict = Depends(require_roles(*write_roles)),
        ):
            """
            Upload and process a document file.
            
            - **file**: Document file to upload (PDF, TXT, DOCX, etc.)
            - **chunk_size**: Size of text chunks
            - **chunk_overlap**: Overlap between chunks
            
            Returns:
                Status and number of chunks extracted
            """
            try:
                # Import here to avoid circular imports
                from document.processor import DocumentProcessor

                if os.getenv("ENVIRONMENT", "dev").lower() == "production" and os.getenv("ALLOW_IN_PROCESS_PROCESSING", "false").lower() not in {"1", "true", "yes"}:
                    raise HTTPException(status_code=503, detail="Asynchronous document processing is required")
                
                start_time = time.time()
                content = await file.read(LEGACY_MAX_UPLOAD_BYTES + 1)
                if len(content) > LEGACY_MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="File too large")
                if not file.filename:
                    raise HTTPException(status_code=400, detail="Filename required")
                if not file.content_type:
                    raise HTTPException(status_code=400, detail="Content type required")
                quarantined = quarantine_upload(
                    content,
                    file.filename,
                    file.content_type,
                    LEGACY_QUARANTINE_DIR,
                    max_bytes=LEGACY_MAX_UPLOAD_BYTES,
                )
                released_path = release_upload(quarantined, tempfile.gettempdir())
                encryptor = EnvelopeEncryptor()
                encryptor.encrypt_file_in_place(released_path)
                temp_path = encryptor.decrypt_file_to_temp(released_path)
                
                try:
                    # Process the file
                    processor = DocumentProcessor(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
                    chunks, chunk_metadata = processor.process_file(
                        temp_path,
                        metadata={
                            "filename": file.filename,
                            "source": "API upload",
                            "tenant_id": user["tenant_id"],
                            "user_id": user["uid"],
                        }
                    )
                    
                    if not chunks:
                        return {
                            "status": "warning",
                            "message": "No text extracted from document"
                        }
                    
                    # Add chunks to RAG engine
                    doc_ids = self.rag_engine.add_documents(chunks, chunk_metadata)
                    
                    return {
                        "status": "success",
                        "message": f"Processed document into {len(chunks)} chunks",
                        "document_ids": doc_ids,
                        "processing_time_seconds": round(time.time() - start_time, 2)
                    }
                finally:
                    temp_path.unlink(missing_ok=True)
                    released_path.unlink(missing_ok=True)
                    discard_upload(quarantined)
            except HTTPException:
                raise
            except FileSecurityError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            except EncryptionConfigurationError as exc:
                raise HTTPException(status_code=503, detail="Document encryption is unavailable") from exc
            except Exception:
                logger.exception("Error processing document")
                raise HTTPException(status_code=500, detail="Unable to process document")
        
        @self.app.post("/query", response_model=RAGResponse, summary="Query the RAG system")
        @limiter.limit("30/minute")
        async def query(request: Request, query_input: QueryInput, user: dict = Depends(require_roles(*read_roles))):
            """
            Generate a response for the query using the RAG system.
            
            - **query**: Query text
            - **top_k**: Number of documents to retrieve
            - **search_type**: Type of search ('semantic', 'keyword', 'hybrid')
            - **filter_dict**: Optional metadata filters
            - **max_tokens**: Maximum tokens in response
            
            Returns:
                RAG response with answer and retrieved documents
            """
            try:
                # Query RAG engine
                result = self.rag_engine.generate_response(
                    query=query_input.query,
                    top_k=query_input.top_k,
                    search_type=query_input.search_type,
                    filter_dict={
                        **(query_input.filter_dict or {}),
                        "tenant_id": user["tenant_id"],
                    },
                    max_tokens=query_input.max_tokens
                )
                
                # Convert to response model
                return RAGResponse(
                    query=result["query"],
                    response=result["response"],
                    retrieved_documents=[
                        SearchResult(
                            id=doc["id"],
                            text=doc["text"],
                            metadata=doc["metadata"],
                            score=doc["score"]
                        )
                        for doc in result["retrieved_documents"]
                    ],
                    search_type=result["search_type"]
                )
            except HTTPException:
                raise
            except Exception:
                logger.exception("Error querying RAG system")
                raise HTTPException(status_code=500, detail="Unable to query the system")
        
        @self.app.get("/search", summary="Search for documents without generating a response")
        @limiter.limit("60/minute")
        async def search(
            request: Request,
            query: str = Query(..., min_length=1, max_length=2000),
            top_k: int = Query(5, ge=1, le=20),
            search_type: str = Query("hybrid", pattern="^(semantic|keyword|hybrid)$"),
            user: dict = Depends(require_roles(*read_roles)),
        ):
            """
            Search for documents without generating a response.
            
            - **query**: Search query
            - **top_k**: Number of results to return
            - **search_type**: Type of search
            
            Returns:
                Search results
            """
            try:
                # Search for documents
                results = self.rag_engine.search(
                    query=query,
                    top_k=top_k,
                    search_type=search_type,
                    filter_dict={"tenant_id": user["tenant_id"]},
                )
                
                return {
                    "query": query,
                    "results": results,
                    "search_type": search_type,
                    "count": len(results)
                }
            except Exception:
                logger.exception("Error searching documents")
                raise HTTPException(status_code=500, detail="Unable to search documents")
        
        @self.app.delete("/documents", summary="Clear all documents from the system")
        @limiter.limit("5/minute")
        async def clear_documents(request: Request, user: dict = Depends(require_roles(*admin_roles, require_mfa=True))):
            """
            Clear all documents from the system.
            
            Returns:
                Status message
            """
            try:
                raise HTTPException(
                    status_code=501,
                    detail="Global document deletion is unavailable until tenant-scoped deletion is implemented",
                )
            except HTTPException:
                raise
            except Exception:
                logger.exception("Error clearing documents")
                raise HTTPException(status_code=500, detail="Unable to clear documents")
        
        @self.app.get("/health", response_model=HealthResponse, summary="Check system health")
        async def health_check():
            """
            Check if the system is healthy.
            
            Returns:
                System health status
            """
            try:
                # Get document count
                doc_count = self.rag_engine.count_documents()
                
                return HealthResponse(
                    status="healthy",
                    version="1.0.0",
                    document_count=doc_count,
                    message="System is operational"
                )
            except Exception:
                logger.exception("Health check failed")
                return HealthResponse(
                    status="unhealthy",
                    version="1.0.0",
                    document_count=0,
                    message="System health check failed"
                )