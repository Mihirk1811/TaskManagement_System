import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app import models
from app.database import Base, get_db
from app.main import app
from app.service import service


@pytest.fixture(scope="session")
def postgres_engine():
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "Set TEST_DATABASE_URL to a PostgreSQL test database before running tests."
        )
    if make_url(database_url).get_backend_name() != "postgresql":
        raise RuntimeError("TEST_DATABASE_URL must use PostgreSQL.")

    schema = f"pytest_{uuid4().hex}"
    admin_engine = create_engine(database_url)
    test_engine = None

    try:
        with admin_engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))

        test_engine = create_engine(
            database_url,
            connect_args={"options": f"-csearch_path={schema}"},
        )
        Base.metadata.create_all(bind=test_engine)
        yield test_engine
    finally:
        if test_engine is not None:
            test_engine.dispose()
        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin_engine.dispose()


@pytest.fixture
def db_session(postgres_engine, monkeypatch):
    with postgres_engine.begin() as connection:
        connection.execute(
            text("TRUNCATE TABLE tasks, users RESTART IDENTITY CASCADE")
        )

    session = sessionmaker(bind=postgres_engine)()
    session.add_all(
        [
            models.User(
                id=user_id,
                name=f"User {user_id}",
                email=f"user{user_id}@example.com",
                password="hashed",
                role=(
                    models.ROLE_SUPER_ADMIN
                    if user_id == 1
                    else models.ROLE_MEMBER
                ),
            )
            for user_id in (1, 2, 3)
        ]
    )
    session.commit()
    session.execute(
        text("SELECT setval(pg_get_serial_sequence('users', 'id'), 3, true)")
    )
    session.commit()

    monkeypatch.setattr(service, "delete_cached_task", lambda **_: None)
    monkeypatch.setattr(service, "delete_cached_user", lambda _: None)
    monkeypatch.setattr(service, "get_cached_task", lambda **_: None)
    monkeypatch.setattr(service, "set_cached_task", lambda **_: None)

    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def api_client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        from fastapi.testclient import TestClient

        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)
