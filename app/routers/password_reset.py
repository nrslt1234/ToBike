"""Восстановление пароля: страница и (позже) отправка кода."""
import random
import secrets
from datetime import datetime, timedelta, timezone
import hmac, time


from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import insert, select, update, delete

from DataBase.models import Passwordcode, Client
from DataBase.session import SessionLocal
from app.deps import get_current_user
from app.emailing import send_verification_code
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





# /password/forgot — отправить пользователю код на почту.
#
# /password/forgot/code/verify — проверить введённый код и выдать временное разрешение.
#
# /password/forgot/code/new — проверить разрешение и установить новый пароль.


# Эта ручка проверяет правильно ли пользователь его ввёл.
# После успешной проверки сервер создаёт специальное разрешение, которое позволяет пользователю перейти к следующему этапу — изменению пароля.
@router.post("/password/forgot/code/verify")
def verify_code(request: Request, data: VerifyCode):
    with SessionLocal() as session:
        record = session.execute(select(Passwordcode).where(Passwordcode.email == data.email).order_by(Passwordcode.id.desc())).scalars().first()

        if record is None:
            raise HTTPException(400, "Код не найден, запросите новый")

        if record.expires_at < datetime.now(timezone.utc) :
            raise HTTPException(400, "Код истёк, запросите новый")

        if record.attempts >= 5:
            raise HTTPException(429, "Слишком много попыток, запросите новый код")

        if not hmac.compare_digest(record.code, data.code):
            record.attempts += 1
            session.commit()
            raise HTTPException(400, "Неверный код")

        client = session.execute(select(Client).where(Client.email == data.email)).scalars().first()

        if client is None:
            raise HTTPException(400, "Неверный код")

        client_id, code_id = client.id, record.id




    # request.session.
    # Это механизм хранения данных о пользователе между HTTP-запросами.

    request.session["reset_ok"] = {
        "client_id": client_id,
        "code_id": code_id,
        "until": time.time() + 600,      # пропуск на 10 минут
    }

    return {"status": True, "message": "Код совпадает"}





# Это заключительная ручка восстановления пароля. Она меняет пароль пользователя, но только если пользователь перед этим успешно подтвердил код из электронной почты.
@router.post("/password/forgot/code/new")
def set_new_password(request: Request, data: NewPassword):
    pass_ = request.session.get("reset_ok")

    if not pass_ or time.time() > pass_["until"]:
        request.session.pop("reset_ok", None)
        raise HTTPException(403, "Сначала подтвердите код")

    with SessionLocal() as session:
        session.execute(
            update(Client)
            .where(Client.id == pass_["client_id"])
            .values(password_hash=hash_password(data.new_password))
        )
        session.execute(
            delete(Passwordcode).where(Passwordcode.id == pass_["code_id"])
        )
        session.commit()

    request.session.pop("reset_ok", None)     # пропуск одноразовый

    return {"status": True, "message": "Пароль изменён"}