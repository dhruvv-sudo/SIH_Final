"""Security gate for untrusted document uploads."""

from __future__ import annotations

import hashlib
import logging
import os
import re
import subprocess
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = int(os.getenv("MAX_ARCHIVE_ENTRIES", "1000"))
MAX_ARCHIVE_UNCOMPRESSED_BYTES = int(os.getenv("MAX_ARCHIVE_UNCOMPRESSED_BYTES", str(100 * 1024 * 1024)))
MAX_ARCHIVE_RATIO = float(os.getenv("MAX_ARCHIVE_RATIO", "100"))
MAX_PROCESSING_BYTES = int(os.getenv("MAX_PROCESSING_BYTES", str(25 * 1024 * 1024)))
SCAN_TIMEOUT_SECONDS = int(os.getenv("MALWARE_SCAN_TIMEOUT_SECONDS", "30"))

MIME_EXTENSIONS = {
    "application/pdf": {".pdf"},
    "text/plain": {".txt"},
    "text/markdown": {".md"},
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {".docx"},
    "application/vnd.ms-excel": {".xls"},
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {".xlsx"},
}


class FileSecurityError(ValueError):
    """Raised when an upload fails a security policy."""


@dataclass(frozen=True)
class QuarantinedUpload:
    path: Path
    filename: str
    content_type: str
    sha256: str
    size: int
    scan_status: str


def _safe_filename(filename: str) -> str:
    normalized = Path(filename or "").name
    if not normalized or normalized in {".", ".."} or ".." in normalized:
        raise FileSecurityError("Invalid filename")
    normalized = re.sub(r"[^A-Za-z0-9._-]", "_", normalized)
    if not normalized or len(normalized) > 255:
        raise FileSecurityError("Invalid filename")
    return normalized


def _validate_magic(content: bytes, extension: str, content_type: str) -> None:
    if content_type == "application/pdf" and not content.startswith(b"%PDF-"):
        raise FileSecurityError("File content does not match its declared type")
    if extension in {".docx", ".xlsx"} and not content.startswith(b"PK\x03\x04"):
        raise FileSecurityError("File content does not match its declared type")
    if extension == ".xls" and not content.startswith(b"\xd0\xcf\x11\xe0"):
        raise FileSecurityError("File content does not match its declared type")
    if extension in {".txt", ".md"}:
        try:
            content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise FileSecurityError("Text file encoding is invalid") from exc


def _validate_archive(path: Path, size: int) -> None:
    if not zipfile.is_zipfile(path):
        raise FileSecurityError("Archive structure is invalid")
    try:
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            if len(members) > MAX_ARCHIVE_ENTRIES:
                raise FileSecurityError("Archive contains too many entries")
            total_uncompressed = 0
            for member in members:
                member_path = Path(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    raise FileSecurityError("Archive contains an unsafe path")
                if member.is_dir():
                    continue
                if member.external_attr & 0o170000 == 0o120000:
                    raise FileSecurityError("Archive contains a symbolic link")
                total_uncompressed += member.file_size
                if total_uncompressed > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                    raise FileSecurityError("Archive expands beyond the allowed size")
            if size and total_uncompressed / size > MAX_ARCHIVE_RATIO:
                raise FileSecurityError("Archive compression ratio is unsafe")
    except zipfile.BadZipFile as exc:
        raise FileSecurityError("Archive structure is invalid") from exc


def _scan_with_clamav(path: Path) -> str:
    scanner = os.getenv("CLAMSCAN_PATH", "clamscan")
    try:
        result = subprocess.run(
            [scanner, "--no-summary", str(path)],
            capture_output=True,
            text=True,
            timeout=SCAN_TIMEOUT_SECONDS,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        logger.warning("Malware scanner unavailable: %s", exc)
        return "unavailable"

    if result.returncode == 0:
        return "clean"
    if result.returncode == 1:
        return "infected"
    logger.warning("Malware scanner failed with exit code %s", result.returncode)
    return "unavailable"


def _malware_scan_status(path: Path) -> str:
    status = _scan_with_clamav(path)
    if status == "unavailable":
        environment = os.getenv("ENVIRONMENT", "dev").lower()
        require_scan = os.getenv("REQUIRE_MALWARE_SCAN", "true" if environment == "production" else "false").lower() in {"1", "true", "yes"}
        if require_scan:
            raise FileSecurityError("Malware scanning is unavailable")
        return "not_scanned_nonproduction"
    if status == "infected":
        raise FileSecurityError("Malware detected")
    return status


def quarantine_upload(content: bytes, filename: str, content_type: str, quarantine_dir: Path | str, max_bytes: int = DEFAULT_MAX_UPLOAD_BYTES) -> QuarantinedUpload:
    """Validate, quarantine, and scan bytes before any parser sees them."""
    safe_name = _safe_filename(filename)
    if not content:
        raise FileSecurityError("Empty file is not allowed")
    if len(content) > max_bytes:
        raise FileSecurityError("File too large")
    allowed_extensions = MIME_EXTENSIONS.get(content_type)
    extension = Path(safe_name).suffix.lower()
    if not allowed_extensions or extension not in allowed_extensions:
        raise FileSecurityError("File type is not allowed")
    _validate_magic(content, extension, content_type)

    root = Path(quarantine_dir)
    root.mkdir(parents=True, exist_ok=True)
    quarantine_path = root / f"{uuid.uuid4().hex}{extension}"
    quarantine_path.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    try:
        if extension in {".docx", ".xlsx"}:
            _validate_archive(quarantine_path, len(content))
        scan_status = _malware_scan_status(quarantine_path)
    except Exception:
        quarantine_path.unlink(missing_ok=True)
        raise
    return QuarantinedUpload(quarantine_path, safe_name, content_type, digest, len(content), scan_status)


def release_upload(upload: QuarantinedUpload, destination_dir: Path | str) -> Path:
    """Move a clean quarantined file into private non-public processing storage."""
    destination_root = Path(destination_dir)
    destination_root.mkdir(parents=True, exist_ok=True)
    extension = Path(upload.filename).suffix.lower()
    destination = destination_root / f"{Path(upload.filename).stem[:80]}_{uuid.uuid4().hex[:12]}{extension}"
    destination = destination_root / re.sub(r"[^A-Za-z0-9_.-]", "_", destination.name)
    upload.path.replace(destination)
    return destination


def validate_processing_path(file_path: str | Path, allowed_root: Path | str, max_bytes: int = MAX_PROCESSING_BYTES) -> Path:
    """Ensure workers process only regular files inside private storage."""
    root = Path(allowed_root).resolve()
    candidate = Path(file_path)
    if candidate.is_symlink():
        raise FileSecurityError("Processing path cannot be a symbolic link")
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise FileSecurityError("Processing path is outside private storage") from exc
    if not resolved.is_file():
        raise FileSecurityError("Processing file is unavailable")
    if resolved.stat().st_size > max_bytes:
        raise FileSecurityError("Processing file is too large")
    return resolved


def discard_upload(upload: QuarantinedUpload | None) -> None:
    if upload is not None:
        upload.path.unlink(missing_ok=True)
