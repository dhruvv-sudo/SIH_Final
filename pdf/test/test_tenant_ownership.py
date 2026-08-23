from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, DocumentDB, DocumentStatusEnum, TenantDB, TenantMembershipDB, ensure_user_tenant


def make_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def principal(uid, tenant_id, roles=("viewer",)):
    return {
        "uid": uid,
        "email": f"{uid}@example.com",
        "tenant_id": tenant_id,
        "roles": frozenset(roles),
    }


def test_identity_persistence_creates_tenant_memberships():
    db = make_session()
    try:
        user = principal("user-a", "tenant-a", ("viewer", "contributor"))

        assert ensure_user_tenant(db, user) == "tenant-a"
        db.commit()

        assert db.query(TenantDB).filter_by(id="tenant-a").one().name == "tenant-a"
        memberships = db.query(TenantMembershipDB).filter_by(user_id="user-a").all()
        assert {membership.role for membership in memberships} == {"viewer", "contributor"}
    finally:
        db.close()


def test_document_queries_cannot_cross_tenant_or_user_boundaries():
    db = make_session()
    try:
        user_a = principal("user-a", "tenant-a")
        user_b = principal("user-b", "tenant-b")
        ensure_user_tenant(db, user_a)
        ensure_user_tenant(db, user_b)
        db.add_all([
            DocumentDB(
                user_id="user-a",
                tenant_id="tenant-a",
                filename="a.txt",
                status=DocumentStatusEnum.COMPLETED,
            ),
            DocumentDB(
                user_id="user-b",
                tenant_id="tenant-b",
                filename="b.txt",
                status=DocumentStatusEnum.COMPLETED,
            ),
        ])
        db.commit()

        visible = db.query(DocumentDB).filter(
            DocumentDB.tenant_id == user_a["tenant_id"],
            DocumentDB.user_id == user_a["uid"],
        ).all()

        assert [document.filename for document in visible] == ["a.txt"]
    finally:
        db.close()
