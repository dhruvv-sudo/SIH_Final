from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, ForeignKey, Enum as SQLEnum, JSON, Text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
import os
import uuid
import enum

try:
    from pgvector.sqlalchemy import Vector
    HAS_PGVECTOR = True
except ImportError:
    HAS_PGVECTOR = False

DATABASE_URL = os.getenv("POSTGRES_URL", "sqlite:///./documind.db")
IS_POSTGRES = DATABASE_URL.startswith("postgresql")


# Use SQLite by default for development if POSTGRES_URL isn't set, 
# to ensure it works even if postgres isn't running yet.
DATABASE_URL = os.getenv("POSTGRES_URL", "sqlite:///./documind.db")

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class DocumentStatusEnum(str, enum.Enum):
    UPLOADING = "UPLOADING"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class JobStageEnum(str, enum.Enum):
    QUEUED = "QUEUED"
    EXTRACTING = "EXTRACTING"
    OCR = "OCR"
    CHUNKING = "CHUNKING"
    EMBEDDING = "EMBEDDING"
    GRAPH_BUILDING = "GRAPH_BUILDING"
    ANALYZING = "ANALYZING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class UserDB(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True)
    name = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class DocumentDB(Base):
    __tablename__ = "documents"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    filename = Column(String)
    mime_type = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    storage_key = Column(String, nullable=True)
    status = Column(SQLEnum(DocumentStatusEnum), default=DocumentStatusEnum.UPLOADING)
    page_count = Column(Integer, nullable=True)
    title = Column(String, nullable=True)
    summary = Column(String, nullable=True)
    category = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    risk = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    error = Column(String, nullable=True)

class ProcessingJobDB(Base):
    __tablename__ = "processing_jobs"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"))
    status = Column(String, default="QUEUED")
    stage = Column(SQLEnum(JobStageEnum), default=JobStageEnum.QUEUED)
    progress = Column(Float, default=0.0)
    message = Column(String, default="")
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_code = Column(String, nullable=True)
    error_message = Column(String, nullable=True)

class DocumentChunkDB(Base):
    __tablename__ = "document_chunks"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"))
    version_id = Column(String, nullable=True)
    page = Column(Integer, nullable=True)
    text = Column(Text)
    chunk_index = Column(Integer)
    embedding_model = Column(String, nullable=True)
    # Hybrid RAG embeddings
    if IS_POSTGRES and HAS_PGVECTOR:
        embedding = Column(Vector(384)) # typical for all-MiniLM-L6-v2
    else:
        embedding = Column(JSON, nullable=True) # Fallback for SQLite
    
    metadata_ = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class EntityDB(Base):
    __tablename__ = "entities"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"))
    type = Column(String)
    name = Column(String)
    canonical_name = Column(String, nullable=True)
    confidence = Column(Float)
    source_chunk_id = Column(String)

class RelationshipDB(Base):
    __tablename__ = "relationships"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    source_entity_id = Column(String)
    target_entity_id = Column(String)
    type = Column(String)
    confidence = Column(Float)
    source_chunk_id = Column(String)

class InsightDB(Base):
    __tablename__ = "insights"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"))
    title = Column(String)
    items = Column(JSON)
    icon = Column(String, nullable=True)
    tone = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

Base.metadata.create_all(bind=engine)
