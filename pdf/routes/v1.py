from fastapi import APIRouter, File, HTTPException, Request, UploadFile, Depends
from sqlalchemy.orm import Session
from pathlib import Path
import os
import uuid
import logging
import asyncio
from datetime import datetime

from worker import process_document_background
from database import get_db, DocumentDB, ProcessingJobDB, DocumentStatusEnum, JobStageEnum, EntityDB, RelationshipDB
from models import HealthResponse, DocumentRecord, ProcessingJob, ChatRequest, ChatResponse, CitationResponse, CompareRequest, Comparison
from database import DocumentChunkDB
from rag.engine import create_rag_engine
from security import verify_user_token, limiter


logger = logging.getLogger(__name__)

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "data/uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))

router = APIRouter(prefix="/api/v1", tags=["Mobile v1"])

@router.get("/health", response_model=HealthResponse)
async def mobile_health() -> HealthResponse:
    return HealthResponse(status="ok", service="DocuMind AI")

ALLOWED_MIME_TYPES = [
    "application/pdf",
    "text/plain",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
]

@router.post("/documents/upload")
@limiter.limit("10/minute")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: dict = Depends(verify_user_token)
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required")
        
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=400, detail=f"File type {file.content_type} not allowed")
    
    # Read chunk by chunk to prevent memory explosion on huge files
    content = bytearray()
    while chunk := await file.read(1024 * 1024):
        content.extend(chunk)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File too large")
        
    safe_stem = Path(file.filename).stem.replace(" ", "_")[:80] or "doc"
    ext = Path(file.filename).suffix.lower()
    stored_name = f"{safe_stem}_{uuid.uuid4().hex[:8]}{ext}"
    destination = UPLOAD_DIR / stored_name
    
    destination.write_bytes(content)
    
    doc = DocumentDB(
        user_id=user.get("uid"),
        filename=file.filename,
        mime_type=file.content_type,
        file_size=len(content),
        storage_key=str(destination),
        status=DocumentStatusEnum.QUEUED,
        category="Uploaded"
    )
    db.add(doc)
    db.flush()
    
    job = ProcessingJobDB(
        document_id=doc.id,
        status="QUEUED",
        stage=JobStageEnum.QUEUED,
        message="Queued for processing"
    )
    db.add(job)
    db.commit()
    db.refresh(doc)
    db.refresh(job)
    
    # Spawn background task via Celery
    process_document_background.delay(doc.id, job.id)
    
    return {
        "document_id": doc.id,
        "job_id": job.id,
        "status": doc.status.value
    }

@router.get("/documents")
async def list_documents(db: Session = Depends(get_db), user: dict = Depends(verify_user_token)):
    docs = db.query(DocumentDB).order_by(DocumentDB.created_at.desc()).all()
    # return matching the canonical DocumentRecord
    return docs

@router.get("/documents/{document_id}")
async def get_document(document_id: str, db: Session = Depends(get_db), user: dict = Depends(verify_user_token)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.get("/documents/{document_id}/status")
async def get_document_status(document_id: str, db: Session = Depends(get_db), user: dict = Depends(verify_user_token)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    job = db.query(ProcessingJobDB).filter(ProcessingJobDB.document_id == document_id).order_by(ProcessingJobDB.started_at.desc()).first()
    
    return {
        "document_id": doc.id,
        "status": doc.status.value,
        "job": {
            "stage": job.stage.value if job else "UNKNOWN",
            "progress": job.progress if job else 0.0,
            "message": job.message if job else ""
        }
    }

@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, db: Session = Depends(get_db), user: dict = Depends(verify_user_token)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    # Cascade delete in RAG etc will happen in later phases. For now, delete DB record and file.
    if doc.storage_key and os.path.exists(doc.storage_key):
        try:
            os.remove(doc.storage_key)
        except:
            pass
            
    db.query(ProcessingJobDB).filter(ProcessingJobDB.document_id == document_id).delete()
    db.delete(doc)
    db.commit()
    return {"status": "ok"}

@router.post("/documents/{document_id}/reprocess")
async def reprocess_document(document_id: str, db: Session = Depends(get_db), user: dict = Depends(verify_user_token)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    doc.status = DocumentStatusEnum.QUEUED
    doc.error = None
    
    job = ProcessingJobDB(
        document_id=doc.id,
        status="QUEUED",
        stage=JobStageEnum.QUEUED,
        message="Re-queued for processing"
    )
    db.add(job)
    db.commit()
    
    process_document_background.delay(doc.id, job.id)
    return {"status": "QUEUED"}


# Singleton for RAG engine to avoid reloading models per request
rag_engine_instance = None
def get_rag_engine():
    global rag_engine_instance
    if rag_engine_instance is None:
        rag_engine_instance = create_rag_engine()
    return rag_engine_instance

@router.post("/chat", response_model=ChatResponse)
@limiter.limit("5/minute")
async def chat_with_documents(
    request: Request,
    req: ChatRequest, 
    db: Session = Depends(get_db),
    user: dict = Depends(verify_user_token)
):
    rag = get_rag_engine()
    
    # Optional filtering by document
    filter_dict = {}
    
    # Use the RAG engine to search
    # For Phase 6 we need grounded citations
    search_results = rag.search(req.query, top_k=5, filter_dict=filter_dict)
    
    # In Phase 6, we must ground the LLM. 
    # Let's use the rag_engine to generate a response if LLM is attached, 
    # but the prompt requires returning JSON, or we can just format the context.
    
    context_texts = []
    citations = []
    
    # Make sure we only grab results belonging to document_ids if specified
    filtered_results = []
    for r in search_results:
        doc_id = r["metadata"].get("document_id")
        if req.document_ids and doc_id not in req.document_ids:
            continue
        filtered_results.append(r)
        
    for idx, res in enumerate(filtered_results):
        context_texts.append(f"[Citation {idx+1}] {res['text']}")
        citations.append(CitationResponse(
            id=str(uuid.uuid4()),
            answer_id="ans_" + str(uuid.uuid4())[:8],
            document_id=res["metadata"].get("document_id", "unknown"),
            chunk_id=res["id"],
            page=str(res["metadata"].get("page", "")),
            snippet=res["text"],
            retrieval_score=float(res["score"])
        ))
        
    if not context_texts:
        return ChatResponse(answer="I couldn't find any relevant information to answer your question.", citations=[])
        
    context_block = "\n\n".join(context_texts)
    
    # Let RAG Engine use its LLM to answer (if configured), otherwise mock it.
    if rag.llm:
        prompt = f"Answer the following question based ONLY on the provided context. When you use information from a citation, append [Citation X] to the end of the sentence.\n\nContext:\n{context_block}\n\nQuestion: {req.query}\n\nAnswer:"
        
        if hasattr(rag.llm, "generate_openai_response"):
            answer = rag.llm.generate_openai_response(prompt, max_tokens=1000)
        elif hasattr(rag.llm, "generate_response"):
            answer = rag.llm.generate_response(prompt, max_tokens=1000)
        else:
            answer = "I found relevant documents but the LLM is not fully configured."
    else:
        answer = f"I am running without an LLM. Based on the documents, here is the most relevant snippet: {citations[0].text}"
        
    return ChatResponse(answer=answer, citations=citations)

@router.get("/documents/{document_id}/graph")
async def get_document_graph(document_id: str, db: Session = Depends(get_db), user: dict = Depends(verify_user_token)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    entities = db.query(EntityDB).filter(EntityDB.document_id == document_id).all()
    
    # Get relationships where either source or target is in the entities
    # A simple way for a single doc is just grab relationships for these entities
    ent_ids = [e.id for e in entities]
    relationships = db.query(RelationshipDB).filter(
        RelationshipDB.source_entity_id.in_(ent_ids) | RelationshipDB.target_entity_id.in_(ent_ids)
    ).all()
    
    nodes = []
    for e in entities:
        nodes.append({
            "id": e.id,
            "label": e.name,
            "type": e.type,
            "confidence": e.confidence
        })
        
    edges = []
    for r in relationships:
        edges.append({
            "id": r.id,
            "source": r.source_entity_id,
            "target": r.target_entity_id,
            "label": r.type,
            "confidence": r.confidence
        })
        
    return {
        "nodes": nodes,
        "edges": edges
    }

@router.post("/documents/compare", response_model=Comparison)
async def compare_documents(req: CompareRequest, db: Session = Depends(get_db), user: dict = Depends(verify_user_token)):
    doc_a = db.query(DocumentDB).filter(DocumentDB.id == req.document_a_id).first()
    doc_b = db.query(DocumentDB).filter(DocumentDB.id == req.document_b_id).first()
    
    if not doc_a or not doc_b:
        raise HTTPException(status_code=404, detail="One or both documents not found")
        
    chunks_a = db.query(DocumentChunkDB).filter(DocumentChunkDB.document_id == req.document_a_id).order_by(DocumentChunkDB.chunk_index).all()
    chunks_b = db.query(DocumentChunkDB).filter(DocumentChunkDB.document_id == req.document_b_id).order_by(DocumentChunkDB.chunk_index).all()
    
    text_a = "\n".join([c.text for c in chunks_a if c.text])
    text_b = "\n".join([c.text for c in chunks_b if c.text])
    
    # Trim for LLM context limits roughly
    text_a = text_a[:4000]
    text_b = text_b[:4000]
    
    rag = get_rag_engine()
    
    if rag.llm:
        prompt = f"Compare the following two documents and identify the key differences. Provide a concise summary of structural differences and semantic conflicts.\n\nDocument A:\n{text_a}\n\nDocument B:\n{text_b}\n\nComparison Summary:"
        if hasattr(rag.llm, "generate_openai_response"):
            summary = rag.llm.generate_openai_response(prompt, max_tokens=1000)
        elif hasattr(rag.llm, "generate_response"):
            summary = rag.llm.generate_response(prompt, max_tokens=1000)
        else:
            summary = "LLM not fully configured for comparison."
    else:
        summary = "LLM is disabled. A physical diff would show that Document A is {} chars and Document B is {} chars.".format(len(text_a), len(text_b))
        
    return Comparison(
        id=str(uuid.uuid4()),
        document_a_id=req.document_a_id,
        document_b_id=req.document_b_id,
        summary=summary,
        changes={"added": [], "removed": [], "modified": []}, # In a deep implementation, this would be structured via LLM JSON output
        created_at=datetime.utcnow()
    )
