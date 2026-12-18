import bcrypt
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine, select

import router.admin_router as admin_router
from main import app
from models.model_events import User


def test_admin_session_allows_upload_and_rejects_missing_or_revoked_admin(
    monkeypatch, tmp_path
):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    password = "senha-de-teste-nao-real"
    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    with Session(engine) as session:
        session.add(
            User(
                name="Admin de teste",
                email="admin@example.com",
                password_hash=password_hash,
                role="ADMIN",
            )
        )
        session.commit()

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(admin_router, "engine", engine)
    monkeypatch.setattr(admin_router, "UPLOAD_DIR", upload_dir)

    try:
        with TestClient(app) as client:
            denied = client.post(
                "/admin/api/upload",
                files={"file": ("logo.png", b"\x89PNG\r\n\x1a\n", "image/png")},
            )
            assert denied.status_code == 401

            login = client.post(
                "/admin/login",
                json={
                    "email": "admin@example.com",
                    "password": password,
                },
            )
            assert login.status_code == 200
            assert "fg_admin_session" in client.cookies

            panel = client.get("/admin")
            assert panel.status_code == 200

            uploaded = client.post(
                "/admin/api/upload",
                files={"file": ("logo.png", b"\x89PNG\r\n\x1a\n", "image/png")},
            )
            assert uploaded.status_code == 200
            assert uploaded.json()["url"].startswith("/static/uploads/")
            assert len(list(upload_dir.iterdir())) == 1

            with Session(engine) as session:
                admin = session.exec(
                    select(User).where(User.email == "admin@example.com")
                ).one()
                admin.role = "CUSTOMER"
                session.add(admin)
                session.commit()

            revoked = client.post(
                "/admin/api/upload",
                files={"file": ("logo.png", b"\x89PNG\r\n\x1a\n", "image/png")},
            )
            assert revoked.status_code == 403
    finally:
        SQLModel.metadata.drop_all(engine)
        engine.dispose()
