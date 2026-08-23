"""Structured, redacted audit events and optional SIEM delivery."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import urllib.error
import urllib.request
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Mapping, Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)

SENSITIVE_KEYS = {
    "authorization",
    "password",
    "passwd",
    "secret",
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "apikey",
    "private_key",
    "prompt",
    "context",
    "document_text",
    "ocr_text",
}
MAX_DETAIL_LENGTH = int(os.getenv("AUDIT_MAX_DETAIL_LENGTH", "500"))
_ALERT_WINDOW_SECONDS = int(os.getenv("AUDIT_ALERT_WINDOW_SECONDS", "300"))
_ALERT_THRESHOLD = int(os.getenv("AUDIT_ALERT_THRESHOLD", "5"))
_alert_events: dict[str, deque[float]] = defaultdict(deque)
_alert_lock = threading.Lock()


def _redact(value: Any, depth: int = 0) -> Any:
    if depth > 4:
        return "[truncated]"
    if isinstance(value, Mapping):
        return {
            str(key): "[redacted]" if str(key).lower() in SENSITIVE_KEYS else _redact(item, depth + 1)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple, set)):
        return [_redact(item, depth + 1) for item in list(value)[:20]]
    if isinstance(value, str):
        return value[:MAX_DETAIL_LENGTH]
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return str(value)[:MAX_DETAIL_LENGTH]


def _event_hash(event: Mapping[str, Any], previous_hash: Optional[str]) -> str:
    payload = json.dumps({"previous_hash": previous_hash, **event}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _send_to_siem(event: Mapping[str, Any]) -> None:
    endpoint = os.getenv("SIEM_WEBHOOK_URL")
    if not endpoint:
        return
    body = json.dumps(event, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            if response.status >= 300:
                logger.warning("SIEM webhook returned status %s", response.status)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("SIEM delivery failed: %s", exc)


def _maybe_alert(event: Mapping[str, Any]) -> None:
    if event.get("outcome") not in {"denied", "failed", "blocked"}:
        return
    key = f"{event.get('event_type')}:{event.get('actor_id') or event.get('source_ip') or 'unknown'}"
    now = datetime.now(timezone.utc).timestamp()
    with _alert_lock:
        timestamps = _alert_events[key]
        while timestamps and now - timestamps[0] > _ALERT_WINDOW_SECONDS:
            timestamps.popleft()
        timestamps.append(now)
        triggered = len(timestamps) == _ALERT_THRESHOLD
    if triggered:
        alert = {
            **event,
            "event_type": "security.threshold_exceeded",
            "action": "alert",
            "outcome": "alerted",
            "reason": "repeated security failures",
            "details": {"source_event": event.get("event_type"), "threshold": _ALERT_THRESHOLD},
        }
        _send_to_siem(alert)
        logger.warning("Security threshold exceeded for %s", key)


def record_audit_event(
    *,
    event_type: str,
    action: str,
    outcome: str,
    actor_id: Optional[str] = None,
    tenant_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    reason: Optional[str] = None,
    correlation_id: Optional[str] = None,
    source_ip: Optional[str] = None,
    details: Optional[Mapping[str, Any]] = None,
    db=None,
) -> Optional[str]:
    """Persist and optionally forward one redacted audit event."""
    from database import AuditEventDB, SessionLocal

    timestamp = datetime.now(timezone.utc).isoformat()
    safe_event = {
        "event_type": event_type[:100],
        "action": action[:100],
        "outcome": outcome[:50],
        "actor_id": actor_id[:255] if actor_id else None,
        "tenant_id": tenant_id[:255] if tenant_id else None,
        "resource_type": resource_type[:100] if resource_type else None,
        "resource_id": resource_id[:255] if resource_id else None,
        "reason": reason[:255] if reason else None,
        "correlation_id": correlation_id[:255] if correlation_id else None,
        "source_ip": source_ip[:64] if source_ip else None,
        "details": _redact(details or {}),
        "timestamp": timestamp,
    }
    session = db or SessionLocal()
    owns_session = db is None
    try:
        previous = session.query(AuditEventDB).order_by(AuditEventDB.created_at.desc(), AuditEventDB.id.desc()).first()
        previous_hash = previous.event_hash if previous else None
        event_hash = _event_hash(safe_event, previous_hash)
        record = AuditEventDB(
            event_type=safe_event["event_type"],
            actor_id=safe_event["actor_id"],
            tenant_id=safe_event["tenant_id"],
            action=safe_event["action"],
            resource_type=safe_event["resource_type"],
            resource_id=safe_event["resource_id"],
            outcome=safe_event["outcome"],
            reason=safe_event["reason"],
            correlation_id=safe_event["correlation_id"],
            source_ip=safe_event["source_ip"],
            details=safe_event["details"],
            previous_hash=previous_hash,
            event_hash=event_hash,
        )
        session.add(record)
        session.commit()
        safe_event["event_id"] = record.id
        safe_event["event_hash"] = event_hash
        _maybe_alert(safe_event)
        _send_to_siem(safe_event)
        return record.id
    except Exception:
        session.rollback()
        logger.exception("Unable to persist audit event")
        return None
    finally:
        if owns_session:
            session.close()


class AuditMiddleware(BaseHTTPMiddleware):
    """Record request outcomes without reading or logging request bodies."""

    async def dispatch(self, request: Request, call_next) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        try:
            response = await call_next(request)
            outcome = "success" if response.status_code < 400 else "denied" if response.status_code in {401, 403, 404, 429} else "failed"
            actor = getattr(getattr(request, "state", None), "identity", {}) or {}
            response.headers["X-Correlation-ID"] = correlation_id
            record_audit_event(
                event_type="api.request",
                action=f"{request.method} {request.url.path}",
                outcome=outcome,
                actor_id=actor.get("uid"),
                tenant_id=actor.get("tenant_id"),
                correlation_id=correlation_id,
                source_ip=request.client.host if request.client else None,
                details={"status_code": response.status_code},
            )
            return response
        except Exception:
            record_audit_event(
                event_type="api.request",
                action=f"{request.method} {request.url.path}",
                outcome="failed",
                correlation_id=correlation_id,
                source_ip=request.client.host if request.client else None,
            )
            raise
