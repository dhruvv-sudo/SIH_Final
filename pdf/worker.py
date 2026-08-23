import logging
import os
import time
from sqlalchemy.orm import Session
from database import SessionLocal, DocumentDB, ProcessingJobDB, DocumentStatusEnum, JobStageEnum
from datetime import datetime
from document.processor import DocumentProcessor
from celery_app import celery_app
from rag.engine import create_rag_engine
from document.graph_builder import SimpleGraphBuilder
from document.classifier import classify_document
from database import EntityDB, RelationshipDB, InsightDB
from file_security import FileSecurityError, validate_processing_path
from encryption import EncryptionConfigurationError, EnvelopeEncryptor

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name="process_document")
def process_document_background(self, document_id: str, job_id: str):
    """
    Celery background worker that handles the AI pipeline.
    """
    logger.info(f"Celery worker started for job {job_id}, document {document_id}")
    db: Session = SessionLocal()
    try:
        job = db.query(ProcessingJobDB).filter(ProcessingJobDB.id == job_id).first()
        doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()

        if not job or not doc:
            logger.error("Job or document not found in background worker")
            return

        # 1. EXTRACTING & OCR
        job.stage = JobStageEnum.EXTRACTING
        job.progress = 0.1
        job.message = "Parsing document..."
        doc.status = DocumentStatusEnum.PROCESSING
        db.commit()
        
        file_path = doc.storage_key
        if not file_path:
            raise FileSecurityError("Stored file is unavailable")
        stored_path = validate_processing_path(file_path, os.getenv("UPLOAD_DIR", "data/uploads"))
        processing_path = stored_path
        with stored_path.open("rb") as stored_file:
            encrypted = stored_file.read(len(EnvelopeEncryptor.MAGIC)) == EnvelopeEncryptor.MAGIC
        if encrypted:
            processing_path = EnvelopeEncryptor().decrypt_file_to_temp(stored_path)
        file_path = str(processing_path)

        ext = os.path.splitext(file_path)[1].lower()
        complex_exts = {".pdf", ".jpg", ".jpeg", ".png"}
        use_docling = ext in complex_exts

        if use_docling:
            job.stage = JobStageEnum.OCR
            job.progress = 0.2
            job.message = "Running OCR & Layout analysis via Docling..."
            db.commit()

        processor = DocumentProcessor()
        metadata = {
            "filename": doc.filename,
            "document_id": document_id,
            "tenant_id": doc.tenant_id,
            "user_id": doc.user_id,
        }
        
        chunks, chunk_metadata = processor.process_file(
            file_path=file_path, 
            metadata=metadata,
            document_id=document_id,
            use_docling=use_docling
        )

        text = "\n\n".join(chunks)

        # 2. CHUNKING
        job.stage = JobStageEnum.CHUNKING
        job.progress = 0.5
        job.message = f"Chunking document (generated {len(chunks)} chunks)..."
        db.commit()
        
        time.sleep(1) # simulate chunking DB writing

        # 3. EMBEDDING
        job.stage = JobStageEnum.EMBEDDING
        job.progress = 0.7
        job.message = f"Generating dense and sparse embeddings for {len(chunks)} chunks..."
        db.commit()
        
        # Initialize the Hybrid RAG Engine and add documents to pgvector/bm25 store
        rag = create_rag_engine()
        rag.add_documents(chunks, chunk_metadata)

        # 4. GRAPH_BUILDING
        job.stage = JobStageEnum.GRAPH_BUILDING
        job.progress = 0.85
        job.message = "Extracting entities and relationships..."
        db.commit()
        
        entity_names: list[str] = []
        try:
            builder = SimpleGraphBuilder()
            graph_data = builder.extract(document_id, chunks, chunk_metadata)
            
            # Save to DB
            for ent in graph_data["entities"]:
                # Cast hash ID to string safely
                ent["id"] = str(ent["id"])
                ent["tenant_id"] = doc.tenant_id
                db.merge(EntityDB(**ent))
                entity_names.append(ent["name"])
                
            for rel in graph_data["relationships"]:
                rel["id"] = str(rel["id"])
                rel["tenant_id"] = doc.tenant_id
                db.merge(RelationshipDB(**rel))
                
            db.commit()
        except Exception as ge:
            logger.error(f"Graph building failed: {ge}")
            db.rollback()

        # 5. ANALYZING - real rule-based classification from the extracted text
        job.stage = JobStageEnum.ANALYZING
        job.progress = 0.95
        job.message = "Classifying document and generating insights..."
        db.commit()

        classification = classify_document(
            text=text,
            filename=doc.filename,
            entities=entity_names,
            extraction_had_errors=not bool(text.strip()),
        )
        doc.category = classification.category
        doc.confidence = classification.confidence
        doc.risk = classification.risk

        if classification.risk_signals:
            db.add(InsightDB(
                document_id=document_id,
                title=f"{classification.risk} risk language detected",
                items=[f"Found: \u201c{signal}\u201d" for signal in classification.risk_signals],
                icon="alert-triangle" if classification.risk == "High" else "eye",
                tone="amber" if classification.risk != "High" else "red",
            ))
        db.commit()

        # 6. COMPLETED
        job.stage = JobStageEnum.COMPLETED
        job.progress = 1.0
        job.message = "Processing complete."
        job.status = "COMPLETED"
        job.completed_at = datetime.utcnow()
        
        doc.status = DocumentStatusEnum.COMPLETED
        doc.completed_at = datetime.utcnow()
        doc.summary = text[:280] + "..." if len(text) > 280 else (text or f"No extractable text found in {doc.filename}.")
        if processor.last_page_count:
            doc.page_count = processor.last_page_count
        
        db.commit()
        logger.info(f"Celery worker completed for job {job_id}")

    except Exception as e:
        logger.error(f"Error in background processing: {e}")
        db.rollback()
        try:
            job = db.query(ProcessingJobDB).filter(ProcessingJobDB.id == job_id).first()
            doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
            if job:
                job.stage = JobStageEnum.FAILED
                job.status = "FAILED"
                job.error_message = str(e)
            if doc:
                doc.status = DocumentStatusEnum.FAILED
                doc.error = str(e)
            db.commit()
        except:
            pass
    finally:
        if "processing_path" in locals() and processing_path != stored_path:
            processing_path.unlink(missing_ok=True)
        db.close()
