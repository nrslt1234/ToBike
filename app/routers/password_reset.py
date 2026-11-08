"""Восстановление пароля: страница и (позже) отправка кода."""
import random
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import insert, select, update, delete

from DataBase.models import Passwordcode, Client
from DataBase.session import SessionLocal
from app.deps import get_current_user, send_verification_code
from app.templating import templates
from schemas import ForgotCreate, VerifyCode, NewPassword
from security import hash_password

router = APIRouter(tags=["password"])


@router.get("/password/forgot", response_class=HTMLResponse)
def forgot_password_page(request: Request):
    client = get_current_user(request)
    return templates.TemplateResponse(request, "password_forgot.html", {"client": client})





# Реализует первый этап восстановления пароля: пользователь вводит свою электронную почту,
# сервер проверяет, существует ли такой пользователь, генерирует шестизначный код и отправляет его на почту.
@router.post("/password/forgot")
def forgot_password_code(request: Request, data: ForgotCreate):
    code_to_send = None

    with SessionLocal() as session:
        client = session.execute(
            select(Client).where(Client.email == data.email)
        ).scalars().first()

        if client is not None:
            # старые коды этого адреса больше не нужны
            session.execute(delete(Passwordcode).where(Passwordcode.email == data.email))

            code = f"{secrets.randbelow(1_000_000):06d}"
            session.add(Passwordcode(
                email=data.email,
                code=code,
                expires_at = datetime.now(timezone.utc) + timedelta(minutes=15),
                attempts=0,
            ))
            session.commit()
            code_to_send = code

    if code_to_send:
        send_verification_code(data.email, code_to_send)

    return {"status": True, "message": "Если адрес зарегистрирован, код отправлен"}


@router.post("/password/forgot/code/verify")
def homes(request: Request, data: VerifyCode):
    with SessionLocal() as session:
        stmt = select(Passwordcode).where(data.email == Passwordcode.email).order_by(Passwordcode.id.desc())
        checking = session.execute(stmt).scalars().first()
        if checking.code == data.code:
            return {"status": True, "message": "Код совпадает"}
        else:
            return {"status": False, "message": "Неверный код"}


@router.post("/password/forgot/code/new")
def homes(request: Request, data: NewPassword):
    with SessionLocal() as session:
        stmt = update(Client).where(Client.email == data.email).values(password=hash_password(data.new_password))
        session.execute(stmt)
        session.commit()
        return {"message": "Пароль успешно изменен"}