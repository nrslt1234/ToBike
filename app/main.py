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

from app.routers import account, auth, pages, password_reset

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY не задан. Добавь в .env строку "
        'SECRET_KEY=<python -c "import secrets; print(secrets.token_urlsafe(48))">'
    )

app = FastAPI(title="ToBike")

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    max_age=60 * 60 * 24 * 7,   # сессия живёт неделю
    same_site="lax",
    # https_only=True,          # включить, когда сайт поедет на HTTPS
)

app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(account.router)
app.include_router(password_reset.router)
