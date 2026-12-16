"""Сборка приложения ToBike.

Здесь только инфраструктура: настройки, middleware, статика и подключение
роутеров. Сами ручки живут в app/routers/*.py.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.routers import account, admin_parts, auth, pages, password_reset

# Для @asynccontextmanager
from contextlib import asynccontextmanager
from app.conf_minio import ensure_bucket
# Для @asynccontextmanager

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY не задан. Добавь в .env строку "
        'SECRET_KEY=<python -c "import secrets; print(secrets.token_urlsafe(48))">'
    )




"""
Lifespan — управление жизненным циклом приложения FastAPI.

При запуске приложения вызывается функция ensure_bucket(),
которая проверяет наличие бакета для фотографий в MinIO
и создаёт его, если он отсутствует.

Блок try/except перехватывает ошибки подключения к MinIO,
чтобы недоступность хранилища не препятствовала запуску
основного приложения.

yield обозначает переход от этапа запуска к этапу работы
приложения. После yield приложение обрабатывает запросы,
а при завершении работы выполняется код после yield,
если он предусмотрен.

Функция lifespan подключается к FastAPI через параметр
lifespan=lifespan.
"""
@asynccontextmanager
async def lifespan(app: FastAPI):        # ← функция ДО создания app
    try:
        ensure_bucket()
    except Exception as error:
        print(f"⚠️ MinIO недоступен: {error}")
    yield
# Конец работы с miniO


app = FastAPI(title="ToBike", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    max_age=60 * 60 * 24 * 7,   # сессия живёт неделю
    same_site="lax",
    https_only=os.getenv("SESSION_HTTPS_ONLY", "false").lower() == "true",
)

app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(account.router)
app.include_router(password_reset.router)
app.include_router(admin_parts.router)
