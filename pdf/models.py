from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

class DocumentStatus(str, Enum):
    UPLOADING = "UPLOADING"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class JobStage(str, Enum):
    QUEUED = "QUEUED"
    EXTRACTING = "EXTRACTING"
    OCR = "OCR"
    CHUNKING = "CHUNKING"
    EMBEDDING = "EMBEDDING"
    GRAPH_BUILDING = "GRAPH_BUILDING"
    ANALYZING = "ANALYZING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class User(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime

class DocumentRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    tenant_id: Optional[str] = None
    filename: str
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    storage_key: Optional[str] = None
    content_sha256: Optional[str] = None
    scan_status: Optional[str] = None
    status: DocumentStatus
    page_count: Optional[int] = None
    title: Optional[str] = None
    summary: Optional[str] = None
    category: Optional[str] = None
    confidence: Optional[float] = None
    risk: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

class ProcessingJob(BaseModel):
    id: str
    document_id: str
    status: str
    stage: JobStage
    progress: float
    message: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None

class DocumentChunk(BaseModel):
    id: str
    document_id: str
    version_id: str
    page: Optional[int] = None
    text: str
    chunk_index: int
    embedding_model: str
    created_at: datetime

class Entity(BaseModel):
    id: str
    document_id: str
    type: str
    name: str
    canonical_name: Optional[str] = None
    confidence: float
    source_chunk_id: str

class Relationship(BaseModel):
    id: str
    source_entity_id: str
    target_entity_id: str
    type: str
    confidence: float
    source_chunk_id: str

class Insight(BaseModel):
    id: str
    document_id: str
    title: str
    items: List[str]
    icon: Optional[str] = None
    tone: Optional[str] = None
    created_at: datetime

class Query(BaseModel):
    id: str
    user_id: str
    text: str
    created_at: datetime

class Citation(BaseModel):
    id: str
    answer_id: str
    document_id: str
    chunk_id: str
    page: Optional[str] = None
    snippet: str
    retrieval_score: float

class Answer(BaseModel):
    id: str
    query_id: str
    text: str
    created_at: datetime

class Comparison(BaseModel):
    id: str
    document_a_id: str
    document_b_id: str
    summary: str
    changes: Dict[str, Any]
    created_at: datetime

class Report(BaseModel):
    id: str
    user_id: str
    title: str
    content: str
    created_at: datetime

class HealthResponse(BaseModel):
    status: str
    service: str

class ChatRequest(BaseModel):
    query: str
    document_ids: Optional[List[str]] = None
    stream: Optional[bool] = False
    
class CitationResponse(BaseModel):
    id: str
    answer_id: str
    document_id: str
    chunk_id: str
    page: Optional[str] = None
    snippet: str
    retrieval_score: float

class ChatResponse(BaseModel):
    answer: str
    citations: List[CitationResponse]

class CompareRequest(BaseModel):
    document_a_id: str
    document_b_id: str
