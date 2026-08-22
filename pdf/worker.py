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
from database import EntityDB, RelationshipDB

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
        if not file_path or not os.path.exists(file_path):
            raise FileNotFoundError(f"Stored file missing: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        complex_exts = {".pdf", ".jpg", ".jpeg", ".png"}
        use_docling = ext in complex_exts

        if use_docling:
            job.stage = JobStageEnum.OCR
            job.progress = 0.2
            job.message = "Running OCR & Layout analysis via Docling..."
            db.commit()

        processor = DocumentProcessor()
        metadata = {"filename": doc.filename, "document_id": document_id}
        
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
        
        doc.chunk_count = len(chunks)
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
        
        try:
            builder = SimpleGraphBuilder()
            graph_data = builder.extract(document_id, chunks, chunk_metadata)
            
            # Save to DB
            for ent in graph_data["entities"]:
                # Cast hash ID to string safely
                ent["id"] = str(ent["id"])
                db.merge(EntityDB(**ent))
                
            for rel in graph_data["relationships"]:
                rel["id"] = str(rel["id"])
                db.merge(RelationshipDB(**rel))
                
            db.commit()
        except Exception as ge:
            logger.error(f"Graph building failed: {ge}")
            db.rollback()

        # 5. ANALYZING
        job.stage = JobStageEnum.ANALYZING
        job.progress = 0.95
        job.message = "Generating insights (simulated)..."
        db.commit()
        time.sleep(1)

        # 6. COMPLETED
        job.stage = JobStageEnum.COMPLETED
        job.progress = 1.0
        job.message = "Processing complete."
        job.status = "COMPLETED"
        job.completed_at = datetime.utcnow()
        
        doc.status = DocumentStatusEnum.COMPLETED
        doc.completed_at = datetime.utcnow()
        doc.summary = text[:200] + "..." if len(text) > 200 else text
        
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
        db.close()
