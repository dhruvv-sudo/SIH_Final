"""KMS-capable secrets and envelope encryption primitives."""

from __future__ import annotations

import base64
import json
import os
import secrets
import tempfile
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet


class EncryptionConfigurationError(RuntimeError):
    """Raised when production encryption cannot be configured safely."""


class SecretResolver:
    """Resolve secrets from an approved provider, with an explicit local fallback."""

    def __init__(self, project_id: Optional[str] = None):
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")

    def get(self, name: str, required: bool = True) -> Optional[str]:
        provider = os.getenv("SECRET_PROVIDER", "environment").lower()
        if provider == "gcp_secret_manager":
            try:
                from google.cloud import secretmanager
            except ImportError as exc:
                raise EncryptionConfigurationError("Google Secret Manager dependency is unavailable") from exc
            if not self.project_id:
                raise EncryptionConfigurationError("GCP_PROJECT_ID is required for Secret Manager")
            client = secretmanager.SecretManagerServiceClient()
            resource = f"projects/{self.project_id}/secrets/{name}/versions/latest"
            response = client.access_secret_version(request={"name": resource})
            return response.payload.data.decode("utf-8")

        value = os.getenv(name)
        if required and not value:
            raise EncryptionConfigurationError(f"Required secret is not configured: {name}")
        return value


class EnvelopeEncryptor:
    """Encrypt files with Fernet and wrap per-file keys with Google Cloud KMS when configured."""

    MAGIC = b"DOCUMIND-ENC1\n"

    def __init__(self, resolver: Optional[SecretResolver] = None):
        self.resolver = resolver or SecretResolver()
        self.environment = os.getenv("ENVIRONMENT", "dev").lower()
        self.kms_key_name = os.getenv("GCP_KMS_KEY_NAME")
        if self.kms_key_name:
            self._kms = self._load_kms()
            self._local_key = None
        else:
            if self.environment == "production":
                raise EncryptionConfigurationError("GCP_KMS_KEY_NAME is required in production")
            configured_key = self.resolver.get("DOCUMIND_FILE_ENCRYPTION_KEY", required=False)
            self._local_key = configured_key.encode("ascii") if configured_key else Fernet.generate_key()
            self._kms = None

    @staticmethod
    def _load_kms():
        try:
            from google.cloud import kms
        except ImportError as exc:
            raise EncryptionConfigurationError("Google Cloud KMS dependency is unavailable") from exc
        return kms.KeyManagementServiceClient()

    def _new_key(self) -> tuple[bytes, dict]:
        if self._kms is None:
            return self._local_key, {"mode": "local-dev"}
        data_key = Fernet.generate_key()
        encrypted = self._kms.encrypt(request={"name": self.kms_key_name, "plaintext": data_key})
        return data_key, {
            "mode": "gcp-kms",
            "wrapped_key": base64.b64encode(encrypted.ciphertext).decode("ascii"),
            "kms_key_name": self.kms_key_name,
        }

    def _unwrap_key(self, metadata: dict) -> bytes:
        if metadata.get("mode") == "local-dev":
            if self._local_key is None:
                raise EncryptionConfigurationError("Local encryption key is unavailable")
            return self._local_key
        if metadata.get("mode") != "gcp-kms" or self._kms is None:
            raise EncryptionConfigurationError("Unsupported encryption metadata or KMS is unavailable")
        encrypted = base64.b64decode(metadata["wrapped_key"])
        response = self._kms.decrypt(request={"name": metadata["kms_key_name"], "ciphertext": encrypted})
        return response.plaintext

    def encrypt_file_in_place(self, path: Path | str) -> None:
        source = Path(path)
        data_key, metadata = self._new_key()
        encrypted = Fernet(data_key).encrypt(source.read_bytes())
        header = json.dumps(metadata, separators=(",", ":")).encode("utf-8")
        temporary = source.with_name(f".{source.name}.{secrets.token_hex(8)}.tmp")
        temporary.write_bytes(self.MAGIC + header + b"\n" + encrypted)
        temporary.replace(source)

    def decrypt_file_to_temp(self, path: Path | str) -> Path:
        source = Path(path)
        with source.open("rb") as handle:
            if handle.readline() != self.MAGIC:
                raise EncryptionConfigurationError("Stored document is not encrypted")
            metadata_line = handle.readline()
            encrypted = handle.read()
        metadata = json.loads(metadata_line.decode("utf-8"))
        plaintext = Fernet(self._unwrap_key(metadata)).decrypt(encrypted)
        suffix = source.suffix or ".bin"
        with tempfile.NamedTemporaryFile(prefix="documind-", suffix=suffix, delete=False) as handle:
            handle.write(plaintext)
            return Path(handle.name)
