from fastapi import APIRouter, File, HTTPException, Request, UploadFile, Depends
from sqlalchemy.orm import Session
from pathlib import Path
from pydantic import BaseModel
from typing import Optional, List
import os
import uuid
import logging
import asyncio
from datetime import datetime

from worker import process_document_background
from database import get_db, DocumentDB, ProcessingJobDB, DocumentStatusEnum, JobStageEnum, EntityDB, RelationshipDB, InsightDB, ReportDB
from models import HealthResponse, DocumentRecord, ProcessingJob, ChatRequest, ChatResponse, CitationResponse, CompareRequest, Comparison
from database import DocumentChunkDB
from rag.engine import create_rag_engine
from security import get_current_identity, limiter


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
    "image/jpeg",
    "image/png",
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
    user: dict = Depends(get_current_identity)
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
        tenant_id=user.get("tenant_id"),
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
async def list_documents(db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
    docs = db.query(DocumentDB).order_by(DocumentDB.created_at.desc()).all()
    # return matching the canonical DocumentRecord
    return docs

@router.get("/documents/{document_id}")
async def get_document(document_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.get("/documents/{document_id}/status")
async def get_document_status(document_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    job = db.query(ProcessingJobDB).filter(ProcessingJobDB.document_id == document_id).order_by(ProcessingJobDB.started_at.desc()).first()
    
    return {
        "document_id": doc.id,
        "status": doc.status.value,
        "error": doc.error,
        "job": {
            "stage": job.stage.value if job else "UNKNOWN",
            "progress": job.progress if job else 0.0,
            "message": job.message if job else "",
            "error_message": job.error_message if job else None,
        }
    }

@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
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
async def reprocess_document(document_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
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

@router.post("/chat", response_model=ChatResponse)
@limiter.limit("5/minute")
async def chat_with_documents(
    request: Request,
    req: ChatRequest, 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_identity)
):
    rag = request.app.state.rag_engine
    
    # Optional filtering by document
    filter_dict = {}
    if req.document_ids:
        filter_dict["document_id"] = req.document_ids
    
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
    
    # Inject GraphRAG Context
    if req.document_ids:
        query_words = set(w.lower() for w in req.query.split() if len(w) > 3)
        graph_rels = []
        entities = db.query(EntityDB).filter(EntityDB.document_id.in_(req.document_ids)).all()
        ent_ids = [e.id for e in entities]
        all_rels = db.query(RelationshipDB).filter(
            RelationshipDB.source_entity_id.in_(ent_ids) | RelationshipDB.target_entity_id.in_(ent_ids)
        ).all()
        ent_map = {e.id: e.name for e in entities}
        for rel in all_rels:
            # Simple keyword matching for GraphRAG
            src_name = ent_map.get(rel.source_entity_id, "")
            tgt_name = ent_map.get(rel.target_entity_id, "")
            if any(w in src_name.lower() or w in tgt_name.lower() for w in query_words):
                graph_rels.append(f"- {src_name} {rel.type} {tgt_name}")
        if graph_rels:
            graph_text = "\n".join(graph_rels[:20])
            context_block += "\n\nKnowledge Graph Facts:\n" + graph_text
            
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
        answer = f"I am running without an LLM. Based on the documents, here is the most relevant snippet: {citations[0].snippet}"

    # Parse citations from the answer to filter the citations list
    import re
    used_citation_indices = set()
    for match in re.finditer(r"\[Citation (\d+)\]", answer, re.IGNORECASE):
        try:
            idx = int(match.group(1))
            if 1 <= idx <= len(citations):
                used_citation_indices.add(idx)
        except ValueError:
            pass

    # If the LLM used citations, only return the ones it used. 
    # Otherwise, return all retrieved citations (or none, depending on product choice, but returning all is safer if LLM forgot to cite).
    if used_citation_indices:
        citations = [citations[i-1] for i in sorted(list(used_citation_indices))]
        
    return ChatResponse(
        answer=answer,
        citations=citations
    )

@router.get("/documents/{document_id}/graph")
async def get_document_graph(document_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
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
async def compare_documents(request: Request, req: CompareRequest, db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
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
    
    rag = request.app.state.rag_engine
    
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


@router.get("/insights")
async def list_insights(db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
    """Real insights derived from documents actually processed for this tenant:
    - per-document risk-language insights recorded by the worker pipeline
    - cross-document relationships computed live from shared extracted entities
    """
    tenant_id = user.get("tenant_id")
    docs = db.query(DocumentDB).filter(DocumentDB.tenant_id == tenant_id).all()
    doc_map = {d.id: d for d in docs}
    doc_ids = list(doc_map.keys())

    insight_rows = (
        db.query(InsightDB)
        .filter(InsightDB.document_id.in_(doc_ids))
        .order_by(InsightDB.created_at.desc())
        .all()
        if doc_ids else []
    )

    items = []
    high_count = 0
    medium_count = 0
    for row in insight_rows:
        doc = doc_map.get(row.document_id)
        severity = "High" if row.tone == "red" else "Medium" if row.tone == "amber" else "Low"
        if severity == "High":
            high_count += 1
        elif severity == "Medium":
            medium_count += 1
        items.append({
            "id": row.id,
            "document_id": row.document_id,
            "title": row.title,
            "detail": " ".join(row.items or []),
            "severity": severity,
            "source": doc.filename if doc else "Unknown document",
            "created_at": row.created_at.isoformat() if row.created_at else None,
        })

    entities = db.query(EntityDB).filter(EntityDB.document_id.in_(doc_ids)).all() if doc_ids else []
    by_name: dict = {}
    for e in entities:
        key = e.canonical_name or e.name.lower()
        by_name.setdefault(key, {"name": e.name, "type": e.type, "doc_ids": set()})
        by_name[key]["doc_ids"].add(e.document_id)

    cross_document = []
    for key, info in by_name.items():
        if len(info["doc_ids"]) >= 2:
            related_docs = sorted({doc_map[d].filename for d in info["doc_ids"] if d in doc_map})
            cross_document.append({
                "id": f"xdoc_{abs(hash(key))}",
                "name": info["name"],
                "type": info["type"] or "CONCEPT",
                "detail": f"Appears across {len(info['doc_ids'])} documents.",
                "related": related_docs,
            })
    cross_document.sort(key=lambda x: -len(x["related"]))

    return {
        "items": items,
        "metrics": {
            "conflicts": high_count,
            "deadlines": medium_count,
            "actions": len(items) + len(cross_document),
        },
        "cross_document": cross_document[:10],
    }


@router.get("/notifications")
async def list_notifications(db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
    """Real notifications synthesized from actual document/job/insight state changes.
    Read/unread state is tracked client-side (there is no fictional server state here).
    """
    tenant_id = user.get("tenant_id")
    docs = (
        db.query(DocumentDB)
        .filter(DocumentDB.tenant_id == tenant_id)
        .order_by(DocumentDB.updated_at.desc())
        .limit(50)
        .all()
    )
    doc_map = {d.id: d for d in docs}
    notifications = []

    for doc in docs:
        if doc.status == DocumentStatusEnum.COMPLETED:
            when = doc.completed_at or doc.updated_at
            notifications.append({
                "id": f"doc_completed_{doc.id}",
                "category": "Document processing",
                "title": "Document processing completed",
                "detail": f"{doc.filename} is ready to review.",
                "time": when.isoformat() if when else None,
                "tone": "green",
            })
        elif doc.status == DocumentStatusEnum.FAILED:
            notifications.append({
                "id": f"doc_failed_{doc.id}",
                "category": "Document processing",
                "title": "Document processing failed",
                "detail": f"{doc.filename}: {doc.error or 'Unknown error'}",
                "time": doc.updated_at.isoformat() if doc.updated_at else None,
                "tone": "amber",
            })

    doc_ids = list(doc_map.keys())
    insight_rows = (
        db.query(InsightDB)
        .filter(InsightDB.document_id.in_(doc_ids))
        .order_by(InsightDB.created_at.desc())
        .limit(20)
        .all()
        if doc_ids else []
    )
    for row in insight_rows:
        doc = doc_map.get(row.document_id)
        notifications.append({
            "id": f"insight_{row.id}",
            "category": "Insights",
            "title": row.title,
            "detail": f"Found in {doc.filename}" if doc else "New insight detected",
            "time": row.created_at.isoformat() if row.created_at else None,
            "tone": "amber" if row.tone == "amber" else "blue",
        })

    notifications.sort(key=lambda n: n["time"] or "", reverse=True)
    return notifications[:40]


class ReportGenerateRequest(BaseModel):
    report_type: str
    document_ids: Optional[List[str]] = None


@router.get("/reports")
async def list_reports(db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
    tenant_id = user.get("tenant_id")
    reports = (
        db.query(ReportDB)
        .filter(ReportDB.tenant_id == tenant_id)
        .order_by(ReportDB.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "report_type": r.report_type,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "document_ids": r.document_ids or [],
        }
        for r in reports
    ]


@router.get("/reports/{report_id}")
async def get_report(report_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_identity)):
    report = db.query(ReportDB).filter(ReportDB.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": report.id,
        "title": report.title,
        "report_type": report.report_type,
        "status": report.status,
        "content": report.content,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "document_ids": report.document_ids or [],
    }


@router.post("/reports")
@limiter.limit("10/minute")
async def generate_report(
    request: Request,
    req: ReportGenerateRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_identity),
):
    tenant_id = user.get("tenant_id")
    query = db.query(DocumentDB).filter(DocumentDB.tenant_id == tenant_id)
    if req.document_ids:
        query = query.filter(DocumentDB.id.in_(req.document_ids))
    docs = query.order_by(DocumentDB.created_at.desc()).limit(20).all()

    if not docs:
        raise HTTPException(status_code=400, detail="No documents available to report on")

    context_parts = []
    for doc in docs:
        context_parts.append(
            f"Document: {doc.filename}\nCategory: {doc.category or 'Unknown'}\nRisk: {doc.risk or 'Unknown'}\nSummary: {doc.summary or 'No summary available.'}"
        )
    context_block = "\n\n".join(context_parts)

    rag = request.app.state.rag_engine
    prompt = (
        f"You are generating a {req.report_type} for a document intelligence workspace. "
        f"Using ONLY the information below, write a concise, well-structured report with clear sections.\n\n"
        f"{context_block}\n\nReport:"
    )

    if rag and rag.llm:
        if hasattr(rag.llm, "generate_openai_response"):
            content = rag.llm.generate_openai_response(prompt, max_tokens=1200)
        elif hasattr(rag.llm, "generate_response"):
            content = rag.llm.generate_response(prompt, max_tokens=1200)
        else:
            content = "LLM not fully configured for report generation."
    else:
        content = "LLM is disabled; report generation requires a configured language model."

    report = ReportDB(
        user_id=user.get("uid"),
        tenant_id=tenant_id,
        title=f"{req.report_type} - {datetime.utcnow().strftime('%d %b %Y')}",
        report_type=req.report_type,
        content=content,
        status="READY",
        document_ids=[d.id for d in docs],
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "id": report.id,
        "title": report.title,
        "report_type": report.report_type,
        "status": report.status,
        "content": report.content,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "document_ids": report.document_ids or [],
    }
