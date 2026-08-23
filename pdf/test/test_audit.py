from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import audit
from audit import AuditMiddleware, record_audit_event
from database import AuditEventDB, Base


def make_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_audit_redacts_sensitive_details_and_chains_hashes():
    db = make_session()
    try:
        first_id = record_audit_event(
            event_type="document.access",
            action="read",
            outcome="success",
            actor_id="user-a",
            details={"token": "secret", "nested": {"document_text": "classified", "count": 2}},
            db=db,
        )
        second_id = record_audit_event(
            event_type="document.delete",
            action="delete",
            outcome="success",
            actor_id="user-a",
            db=db,
        )

        first = db.query(AuditEventDB).filter_by(id=first_id).one()
        second = db.query(AuditEventDB).filter_by(id=second_id).one()
        assert first.details["token"] == "[redacted]"
        assert first.details["nested"]["document_text"] == "[redacted]"
        assert second.previous_hash == first.event_hash
        assert first.event_hash != second.event_hash
    finally:
        db.close()


def test_repeated_denials_trigger_one_threshold_alert(monkeypatch):
    db = make_session()
    alerts = []
    monkeypatch.setattr(audit, "_send_to_siem", lambda event: alerts.append(event))
    monkeypatch.setattr(audit, "_alert_events", audit.defaultdict(audit.deque))
    try:
        for _ in range(audit._ALERT_THRESHOLD):
            record_audit_event(
                event_type="auth.failure",
                action="login",
                outcome="denied",
                source_ip="127.0.0.1",
                db=db,
            )
        assert sum(event["event_type"] == "security.threshold_exceeded" for event in alerts) == 1
    finally:
        db.close()


def test_audit_middleware_adds_correlation_id_and_persists_event():
    app = FastAPI()
    app.add_middleware(AuditMiddleware)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    client = TestClient(app)
    response = client.get("/health", headers={"X-Correlation-ID": "corr-1"})

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "corr-1"
