"""Зависимости, общие для роутеров."""

from fastapi import Request

from DataBase.models import Client
from DataBase.session import SessionLocal


def get_current_user(request: Request):
    """Возвращает клиента из сессии или None, если вход не выполнен."""
    client_id = request.session.get("client_id")
    if client_id is None:
        return None

    with SessionLocal() as session:
        return session.get(Client, client_id)
