"""
Общие фикстуры для тестов.

Для тестирования используется отдельная переменная TEST_DATABASE_URL.

Важно: переменные окружения подменяются ДО импорта приложения,
иначе DataBase/session.py может создать движок на рабочую базу данных.
"""

import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url


# Определяем корневую директорию проекта
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Загружаем локальные переменные окружения
load_dotenv(ROOT / ".env")


# ============================================================
# Настройка тестового окружения
# ============================================================

TEST_DB_NAME = "tobike_test"

# Получаем адрес тестовой базы данных
test_database_url = os.getenv("TEST_DATABASE_URL")

if not test_database_url:
    raise RuntimeError("TEST_DATABASE_URL не задан")


# Разбираем адрес подключения
TEST_URL = make_url(test_database_url)


# Проверяем тип базы данных
if TEST_URL.get_backend_name() != "postgresql":
    raise RuntimeError("Для тестирования требуется PostgreSQL")


# Проверяем название базы данных
if TEST_URL.database != TEST_DB_NAME:
    raise RuntimeError(
        f"Для тестирования разрешена только база {TEST_DB_NAME}"
    )


# Проверяем, что подключаемся к локальному серверу
if TEST_URL.host not in ("localhost", "127.0.0.1"):
    raise RuntimeError("Ожидается локальный тестовый сервер")


# Не допускаем дополнительных параметров подключения,
# которые могут переопределить адрес сервера
if TEST_URL.query:
    raise RuntimeError("Дополнительные параметры подключения запрещены")


# Подменяем адрес рабочей базы адресом тестовой
os.environ["DATABASE_URL"] = test_database_url

os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("MINIO_ENDPOINT", "localhost:9000")
os.environ.setdefault("MINIO_PUBLIC_ENDPOINT", "localhost:9000")


# ============================================================
# Импорты приложения после настройки окружения
# ============================================================

from sqlalchemy import create_engine, text  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from DataBase.models import Base, Category, Client  # noqa: E402
from DataBase.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from security import hash_password  # noqa: E402


# ============================================================
# Создание тестовой базы данных
# ============================================================

def _create_test_database() -> None:
    """Создаёт базу tobike_test, если её ещё нет."""

    admin_engine = create_engine(
        TEST_URL.set(database="postgres"),
        isolation_level="AUTOCOMMIT"
    )

    try:
        with admin_engine.connect() as conn:

            # Проверяем существование тестовой базы
            exists = conn.execute(
                text(
                    "SELECT 1 FROM pg_database "
                    "WHERE datname = :name"
                ),
                {"name": TEST_DB_NAME}
            ).scalar()

            # Создаём базу, если она отсутствует
            if not exists:
                conn.execute(
                    text(f'CREATE DATABASE "{TEST_DB_NAME}"')
                )

    finally:
        admin_engine.dispose()


# ============================================================
# Фикстуры базы данных
# ============================================================

@pytest.fixture(scope="session")
def database():
    """Один раз на прогон: чистая схема в тестовой базе."""

    # Дополнительная проверка перед удалением таблиц
    if engine.url != TEST_URL:
        raise RuntimeError(
            "Движок подключён не к тестовой базе данных"
        )

    _create_test_database()

    # Удаляем старые таблицы
    Base.metadata.drop_all(bind=engine)

    # Создаём чистые таблицы
    Base.metadata.create_all(bind=engine)

    yield

    # После завершения тестирования удаляем таблицы
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db(database):
    """Каждый тест начинается с пустых таблиц."""

    yield

    # После каждого теста очищаем таблицы
    # и сбрасываем счётчики идентификаторов
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE clients, parts, categories, "
                "password_codes, list_services "
                "RESTART IDENTITY CASCADE"
            )
        )


# ============================================================
# HTTP-клиент
# ============================================================

@pytest.fixture
def client(db):
    """
    Создаёт HTTP-клиент для тестирования FastAPI.

    Без контекстного менеджера with lifespan не запускается,
    поэтому для этих тестов настоящий MinIO не требуется.
    """

    return TestClient(app)


# ============================================================
# Создание тестового пользователя
# ============================================================

@pytest.fixture
def make_client(db):
    """Создаёт пользователя в базе и возвращает его ID."""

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


# ============================================================
# Создание тестовой категории
# ============================================================

@pytest.fixture
def make_category(db):
    """Создаёт категорию и возвращает её ID."""

    def _make(name: str = "Трансмиссия") -> int:

        with SessionLocal() as session:

            category = Category(name=name)

            session.add(category)
            session.commit()

            category_id = category.id

        return category_id

    return _make


# ============================================================
# Авторизованный HTTP-клиент
# ============================================================

@pytest.fixture
def auth_client(client, make_client):
    """Создаёт клиента, авторизованного под пользователем."""

    def _login(
        email: str = "ivan@mail.ru",
        password: str = "secret123",
        is_admin: bool = False,
    ):

        # Создаём тестового пользователя
        make_client(
            email=email,
            password=password,
            is_admin=is_admin
        )

        # Выполняем авторизацию
        response = client.post(
            "/login",
            json={
                "email": email,
                "password": password
            }
        )

        # Проверяем успешность авторизации
        assert response.status_code == 200, response.text

        return client

    return _login