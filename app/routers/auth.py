"""Регистрация, вход и выход."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import insert, or_, select

from DataBase.models import Client
from DataBase.session import SessionLocal
from schemas import LoginCreate, RegistrationCreate
from security import hash_password, verify_password

from app.templating import templates

router = APIRouter(tags=["auth"])


@router.get("/registration", response_class=HTMLResponse)
def registration_page(request: Request):
    return templates.TemplateResponse(request, "registration.html")


@router.post("/registration/person")
def register(request: Request, data: RegistrationCreate):
    with SessionLocal() as session:
        stmt = select(Client).where(
            or_(Client.email == data.email, Client.phone == data.phone)
        )
        user_exist = session.execute(stmt).scalars().one_or_none()
        if user_exist is not None:
            raise HTTPException(409, "Такой email или телефон уже зарегистрирован")

        stmt = insert(Client).values(
            name=data.name,
            middle_name=data.middle_name,
            surname=data.surname,
            email=data.email,
            password_hash=hash_password(data.password),
            phone=data.phone,
        )
        session.execute(stmt)
        session.commit()

    return {"status": True, "message": "Пользователь успешно зарегистрирован"}


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")


@router.post("/login")
def login(request: Request, data: LoginCreate):
    with SessionLocal() as session:
        user = session.execute(
            select(Client).where(Client.email == data.email)
        ).scalars().first()

        if user is None or not verify_password(data.password, user.password_hash):
            raise HTTPException(401, "Неверный email или пароль")

        client_id = user.id

    request.session.clear()                 # защита от подмены сессии
    request.session["client_id"] = client_id

    return {"status": True, "message": "Вы успешно вошли!"}


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)
