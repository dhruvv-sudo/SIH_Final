from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, ForeignKey, Enum as SQLEnum, JSON, Text, UniqueConstraint, inspect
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

class TenantDB(Base):
    __tablename__ = "tenants"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class TenantMembershipDB(Base):
    __tablename__ = "tenant_memberships"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint("tenant_id", "user_id", "role", name="uq_tenant_membership_role"),)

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
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True, index=True)
    filename = Column(String)
    mime_type = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    storage_key = Column(String, nullable=True)
    content_sha256 = Column(String, nullable=True)
    scan_status = Column(String, nullable=True)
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
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True, index=True)
    type = Column(String)
    name = Column(String)
    canonical_name = Column(String, nullable=True)
    confidence = Column(Float)
    source_chunk_id = Column(String)

class RelationshipDB(Base):
    __tablename__ = "relationships"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True, index=True)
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

class ReportDB(Base):
    __tablename__ = "reports"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True, index=True)
    title = Column(String)
    report_type = Column(String)
    content = Column(Text)
    status = Column(String, default="READY")
    document_ids = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class AuditEventDB(Base):
    __tablename__ = "audit_events"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    event_type = Column(String, nullable=False, index=True)
    actor_id = Column(String, nullable=True, index=True)
    tenant_id = Column(String, nullable=True, index=True)
    action = Column(String, nullable=False)
    resource_type = Column(String, nullable=True)
    resource_id = Column(String, nullable=True)
    outcome = Column(String, nullable=False)
    reason = Column(String, nullable=True)
    correlation_id = Column(String, nullable=True, index=True)
    source_ip = Column(String, nullable=True)
    details = Column(JSON, nullable=True)
    previous_hash = Column(String, nullable=True)
    event_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_user_tenant(db, principal: dict) -> str:
    """Persist the trusted identity and resolve its tenant before resource access."""
    user_id = str(principal["uid"])
    tenant_id = str(principal.get("tenant_id") or principal.get("org_id") or f"user:{user_id}")
    if len(tenant_id) > 255:
        raise ValueError("Invalid tenant identity")

    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if user is None:
        user = UserDB(
            id=user_id,
            email=principal.get("email", ""),
            name=principal.get("name") or principal.get("email", ""),
        )
        db.add(user)
    else:
        user.email = principal.get("email", user.email)
        user.name = principal.get("name") or user.name

    tenant = db.query(TenantDB).filter(TenantDB.id == tenant_id).first()
    if tenant is None:
        tenant = TenantDB(id=tenant_id, name=principal.get("tenant_name") or tenant_id)
        db.add(tenant)

    roles = principal.get("roles", frozenset({"viewer"}))
    for role in roles:
        role_name = str(role).strip().lower()
        if not role_name:
            continue
        membership = db.query(TenantMembershipDB).filter(
            TenantMembershipDB.tenant_id == tenant_id,
            TenantMembershipDB.user_id == user_id,
            TenantMembershipDB.role == role_name,
        ).first()
        if membership is None:
            db.add(TenantMembershipDB(tenant_id=tenant_id, user_id=user_id, role=role_name))

    db.flush()
    principal["tenant_id"] = tenant_id
    return tenant_id

Base.metadata.create_all(bind=engine)


def _ensure_compatibility_columns() -> None:
    """Add newly introduced nullable columns to existing SQLite development databases."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    inspector = inspect(engine)
    document_columns = {column["name"] for column in inspector.get_columns("documents")}
    missing_columns = {
        "tenant_id": "VARCHAR",
        "content_sha256": "VARCHAR",
        "scan_status": "VARCHAR",
    }
    with engine.begin() as connection:
        for column_name, column_type in missing_columns.items():
            if column_name not in document_columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE documents ADD COLUMN {column_name} {column_type}"
                )
        for table_name in ("entities", "relationships"):
            columns = {column["name"] for column in inspect(engine).get_columns(table_name)}
            if "tenant_id" not in columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE {table_name} ADD COLUMN tenant_id VARCHAR"
                )


_ensure_compatibility_columns()
