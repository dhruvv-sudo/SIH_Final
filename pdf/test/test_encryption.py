import pytest

from encryption import EncryptionConfigurationError, EnvelopeEncryptor


def test_local_envelope_encryption_round_trip(tmp_path, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "dev")
    monkeypatch.delenv("GCP_KMS_KEY_NAME", raising=False)
    monkeypatch.delenv("DOCUMIND_FILE_ENCRYPTION_KEY", raising=False)
    source = tmp_path / "document.txt"
    source.write_bytes(b"confidential content")
    encryptor = EnvelopeEncryptor()

    encryptor.encrypt_file_in_place(source)
    assert source.read_bytes().startswith(EnvelopeEncryptor.MAGIC)

    plaintext = encryptor.decrypt_file_to_temp(source)
    try:
        assert plaintext.read_bytes() == b"confidential content"
    finally:
        plaintext.unlink(missing_ok=True)


def test_production_requires_kms_key(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("GCP_KMS_KEY_NAME", raising=False)

    with pytest.raises(EncryptionConfigurationError, match="GCP_KMS_KEY_NAME"):
        EnvelopeEncryptor()


def test_configured_local_key_is_reusable(monkeypatch):
    key = "x" * 44
    monkeypatch.setenv("ENVIRONMENT", "dev")
    monkeypatch.delenv("GCP_KMS_KEY_NAME", raising=False)
    monkeypatch.setenv("DOCUMIND_FILE_ENCRYPTION_KEY", key)

    first = EnvelopeEncryptor()
    second = EnvelopeEncryptor()
    assert first._local_key == second._local_key == key.encode("ascii")
