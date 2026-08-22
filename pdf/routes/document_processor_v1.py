"""
Background document processing for mobile v1 uploads.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from routes.document_store import DocumentRecord, document_store

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}


def _extract_image_text(file_path: str) -> str:
    """Best-effort text extraction from camera captures."""
    try:
        import pytesseract
        from PIL import Image

        return pytesseract.image_to_string(Image.open(file_path)).strip()
    except Exception as exc:
        logger.info("Image OCR unavailable (%s); using placeholder text", exc)
        return ""


def _guess_document_type(text: str, filename: str) -> Tuple[str, float]:
    lowered = f"{text}\n{filename}".lower()
    rules = [
        ("Invoice", [r"\binvoice\b", r"\bbill\b", r"inv-\d", r"total amount"]),
        ("Receipt", [r"\breceipt\b", r"\bpaid\b"]),
        ("Contract", [r"\bagreement\b", r"\bcontract\b"]),
        ("Report", [r"\breport\b", r"\bsummary\b"]),
    ]
    for doc_type, patterns in rules:
        if any(re.search(pattern, lowered) for pattern in patterns):
            return doc_type, 0.85
    if text.strip():
        return "Document", 0.7
    return "Image", 0.6


def _extract_simple_fields(text: str) -> Dict[str, Any]:
    fields: Dict[str, Any] = {}
    invoice_match = re.search(r"(?i)(inv[-\s]?\d[\w-]*)", text)
    if invoice_match:
        fields["Invoice Number"] = invoice_match.group(1)

    amount_match = re.search(
        r"(?:(?:total|amount|₹|rs\.?)\s*[:\-]?\s*)([\d,]+(?:\.\d{2})?)",
        text,
        re.IGNORECASE,
    )
    if amount_match:
        fields["Total"] = amount_match.group(1)

    date_match = re.search(
        r"\b(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b",
        text,
    )
    if date_match:
        fields["Date"] = date_match.group(1)

    vendor_match = re.search(
        r"(?i)(?:vendor|from|issued by)\s*[:\-]\s*(.+)",
        text,
    )
    if vendor_match:
        fields["Vendor"] = vendor_match.group(1).strip()[:80]

    return fields


def _extract_entities(text: str) -> List[str]:
    entities: List[str] = []
    for match in re.finditer(r"\b[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,3}\b", text):
        value = match.group(0).strip()
        if len(value) > 2 and value not in entities:
            entities.append(value)
        if len(entities) >= 8:
            break
    return entities


def process_document_record(record: DocumentRecord, rag_engine: Any) -> None:
    """Run the mobile processing pipeline for one uploaded document."""
    try:
        from document.processor import DocumentProcessor

        processor = DocumentProcessor()
        metadata = {
            "filename": record.filename,
            "source": "Mobile upload",
            "document_id": record.document_id,
        }

        document_store.set_status(record.document_id, "PROCESSING")
        ext = Path(record.file_path).suffix.lower()

        document_store.set_status(record.document_id, "OCR")
        if ext in IMAGE_EXTENSIONS:
            text = _extract_image_text(record.file_path)
            if not text.strip():
                text = f"Captured image document: {record.filename}"
            chunks, chunk_metadata = processor.process_text(text, metadata=metadata)
        else:
            chunks, chunk_metadata = processor.process_file(
                record.file_path,
                metadata=metadata,
            )
            text = "\n\n".join(chunks)

        document_store.set_status(record.document_id, "EXTRACTING")
        doc_type, confidence = _guess_document_type(text, record.filename)
        extracted_fields = _extract_simple_fields(text)
        entities = _extract_entities(text)
        summary = text.strip()[:280] if text.strip() else f"Stored {record.filename}"

        document_store.set_status(record.document_id, "INDEXING")
        if chunks:
            rag_engine.add_documents(chunks, chunk_metadata)

        document_store.update(
            record.document_id,
            status="COMPLETED",
            document_type=doc_type,
            classification_confidence=confidence,
            summary=summary,
            extracted_fields=extracted_fields,
            entities=entities,
            chunk_count=len(chunks),
            error=None,
        )
    except Exception as exc:
        logger.exception("Mobile document processing failed for %s", record.document_id)
        document_store.update(
            record.document_id,
            status="FAILED",
            error=str(exc),
        )
