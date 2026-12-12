"""Общие фикстуры для тестов.

Важно: переменные окружения подменяются ДО импорта приложения,
иначе DataBase/session.py создаст движок на боевую базу.
"""

import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

BASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:03092006@localhost:5432/Tobike",
)
SERVER_URL, _ = BASE_URL.rsplit("/", 1)
TEST_DB_NAME = "tobike_test"

os.environ["DATABASE_URL"] = f"{SERVER_URL}/{TEST_DB_NAME}"
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("MINIO_ENDPOINT", "localhost:9000")
os.environ.setdefault("MINIO_PUBLIC_ENDPOINT", "localhost:9000")

from sqlalchemy import create_engine, text  # noqa: E402
from fastapi.testclient import TestClient   # noqa: E402

from DataBase.models import Base, Category, Client  # noqa: E402
from DataBase.session import SessionLocal, engine   # noqa: E402
from app.main import app                            # noqa: E402
from security import hash_password                  # noqa: E402


def _create_test_database() -> None:
    """Создаёт базу tobike_test, если её ещё нет."""
    admin_engine = create_engine(
        f"{SERVER_URL}/postgres", isolation_level="AUTOCOMMIT"
    )
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": TEST_DB_NAME},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session")
def database():
    """Один раз на прогон: чистая схема в тестовой базе."""
    _create_test_database()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db(database):
    """Каждый тест начинается с пустых таблиц."""
    yield
    with engine.begin() as conn:
        conn.execute(text(
            "TRUNCATE clients, parts, categories, password_codes, list_services "
            "RESTART IDENTITY CASCADE"
        ))


@pytest.fixture
def client(db):
    """HTTP-клиент. Без `with` — lifespan не запускается, MinIO не нужен."""
    return TestClient(app)


@pytest.fixture
def make_client(db):
    """Создаёт пользователя напрямую в базе, возвращает его id."""

    def _make(
        email: str = "ivan@mail.ru",
        password: str = "secret123",
        phone: str = "+79990000000",
        name: str = "Иван",
        is_admin: bool = False,
    ) -> int:
        with SessionLocal() as session:
            user = Client(
                surname="Иванов",
                name=name,
                middle_name=None,
                email=email,
                phone=phone,
                password_hash=hash_password(password),
                is_admin=is_admin,
            )
            session.add(user)
            session.commit()
            user_id = user.id
        return user_id

    return _make


@pytest.fixture
def make_category(db):
    """Создаёт категорию, возвращает id."""

    def _make(name: str = "Трансмиссия") -> int:
        with SessionLocal() as session:
            category = Category(name=name)
            session.add(category)
            session.commit()
            category_id = category.id
        return category_id

    return _make


@pytest.fixture
def auth_client(client, make_client):
    """Клиент, вошедший под пользователем."""

    def _login(
        email: str = "ivan@mail.ru",
        password: str = "secret123",
        is_admin: bool = False,
    ):
        make_client(email=email, password=password, is_admin=is_admin)
        response = client.post("/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return client

    return _login