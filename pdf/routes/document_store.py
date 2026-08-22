"""
In-memory document registry for mobile v1 API.
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PROCESSING_STATUSES = (
    "UPLOADED",
    "PROCESSING",
    "OCR",
    "EXTRACTING",
    "INDEXING",
    "COMPLETED",
    "FAILED",
)


@dataclass
class DocumentRecord:
    document_id: str
    filename: str
    stored_name: str
    file_path: str
    mime_type: str
    status: str = "UPLOADED"
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    document_type: Optional[str] = None
    classification_confidence: Optional[float] = None
    summary: Optional[str] = None
    extracted_fields: Dict[str, Any] = field(default_factory=dict)
    entities: List[str] = field(default_factory=list)
    chunk_count: int = 0
    error: Optional[str] = None

    def touch(self, status: Optional[str] = None) -> None:
        if status is not None:
            self.status = status
        self.updated_at = datetime.now(timezone.utc).isoformat()


class DocumentStore:
    """Thread-safe in-memory store for uploaded documents."""

    def __init__(self) -> None:
        self._records: Dict[str, DocumentRecord] = {}
        self._lock = threading.Lock()

    def create(
        self,
        filename: str,
        stored_name: str,
        file_path: str,
        mime_type: str,
    ) -> DocumentRecord:
        record = DocumentRecord(
            document_id=str(uuid.uuid4()),
            filename=filename,
            stored_name=stored_name,
            file_path=file_path,
            mime_type=mime_type,
        )
        with self._lock:
            self._records[record.document_id] = record
        return record

    def get(self, document_id: str) -> Optional[DocumentRecord]:
        with self._lock:
            return self._records.get(document_id)

    def update(self, document_id: str, **fields: Any) -> Optional[DocumentRecord]:
        with self._lock:
            record = self._records.get(document_id)
            if record is None:
                return None
            for key, value in fields.items():
                if hasattr(record, key):
                    setattr(record, key, value)
            record.touch()
            return record

    def set_status(self, document_id: str, status: str) -> None:
        with self._lock:
            record = self._records.get(document_id)
            if record is not None:
                record.touch(status)

    def list_all(self) -> List[DocumentRecord]:
        with self._lock:
            return sorted(
                self._records.values(),
                key=lambda item: item.created_at,
                reverse=True,
            )

    def delete(self, document_id: str) -> bool:
        with self._lock:
            if document_id in self._records:
                del self._records[document_id]
                return True
            return False

document_store = DocumentStore()
