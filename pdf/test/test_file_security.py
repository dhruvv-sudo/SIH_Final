import zipfile

import pytest

from file_security import FileSecurityError, quarantine_upload, release_upload, validate_processing_path


def test_clean_text_upload_is_quarantined_and_released(tmp_path, monkeypatch):
    monkeypatch.setattr("file_security._scan_with_clamav", lambda path: "clean")
    content = b"confidential document text"

    upload = quarantine_upload(content, "report.txt", "text/plain", tmp_path / "quarantine")
    released = release_upload(upload, tmp_path / "released")

    assert upload.sha256
    assert upload.scan_status == "clean"
    assert not upload.path.exists()
    assert released.read_bytes() == content


def test_mime_spoofing_is_rejected(tmp_path):
    with pytest.raises(FileSecurityError, match="does not match"):
        quarantine_upload(b"plain text", "report.pdf", "application/pdf", tmp_path)


def test_pdf_signature_is_required(tmp_path):
    with pytest.raises(FileSecurityError, match="does not match"):
        quarantine_upload(b"not a pdf", "report.pdf", "application/pdf", tmp_path)


def test_archive_path_traversal_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr("file_security._scan_with_clamav", lambda path: "clean")
    archive_path = tmp_path / "unsafe.docx"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../../escape.txt", "unsafe")

    with pytest.raises(FileSecurityError, match="unsafe path"):
        quarantine_upload(archive_path.read_bytes(), "unsafe.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", tmp_path / "quarantine")


def test_malware_detection_rejects_and_removes_quarantine_file(tmp_path, monkeypatch):
    monkeypatch.setattr("file_security._scan_with_clamav", lambda path: "infected")

    with pytest.raises(FileSecurityError, match="Malware detected"):
        quarantine_upload(b"safe-looking content", "report.txt", "text/plain", tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_production_requires_scanner_availability(tmp_path, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("REQUIRE_MALWARE_SCAN", raising=False)
    monkeypatch.setattr("file_security._scan_with_clamav", lambda path: "unavailable")

    with pytest.raises(FileSecurityError, match="unavailable"):
        quarantine_upload(b"safe-looking content", "report.txt", "text/plain", tmp_path)


def test_processing_path_must_remain_inside_private_storage(tmp_path):
    private_file = tmp_path / "private" / "document.txt"
    private_file.parent.mkdir()
    private_file.write_text("content", encoding="utf-8")

    assert validate_processing_path(private_file, private_file.parent) == private_file.resolve()
    with pytest.raises(FileSecurityError, match="outside private storage"):
        validate_processing_path(tmp_path / "outside.txt", private_file.parent)
