
import os

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Query, UploadFile, File, HTTPException
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, insert, or_, and_, update, delete, func
from sqlalchemy.orm import joinedload, selectinload
from starlette.middleware.sessions import SessionMiddleware

from DataBase.models import Client
from DataBase.session import SessionLocal
from schemas import RegistrationCreate, LoginCreate
from security import hash_password, verify_password

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY не задан. Добавь в .env строку "
        'SECRET_KEY=<python -c "import secrets; print(secrets.token_urlsafe(48))">'
    )

app = FastAPI(title="Simple FastAPI App")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    max_age=60 * 60 * 24 * 7,   # сессия живёт неделю
    same_site="lax",
    # https_only=True,          # включить, когда сайт поедет на HTTPS
)


@app.get("/health")
def health_check():
    return {"status": "ok"}




# Ручка по получению страницы home_page.html
@app.get("/homepage", response_class=HTMLResponse)
def home(request: Request):
    client = get_current_user(request)
    return templates.TemplateResponse(request, "home_page.html", {"client": client})



# Ручка по получению страницы registration.html
@app.get("/registration", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "registration.html")




# Ручка пост-запроса по созданию нового пользователя; зарегистрированного
@app.post("/registration/person")
def registration_page(request: Request, data: RegistrationCreate):
    with SessionLocal() as session:
        stmt = select(Client).where(or_(Client.email == data.email, Client.phone == data.phone))
        user_exist = session.execute(stmt).scalars().one_or_none()
        if user_exist is not None:
            raise HTTPException(409, "Такой email или телефон уже зарегистрирован")


        stmt = insert(Client).values(name=data.name, middle_name=data.middle_name, surname=data.surname, email=data.email, password_hash = hash_password(data.password), phone = data.phone)
        session.execute(stmt)
        session.commit()
    return {"status": True, "message": "Пользователь успешно зарегистрирован"}




# Ручка по получению страницы login.html
@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")


@app.post("/login")
def login(request: Request, data: LoginCreate):
    with SessionLocal() as session:
        user = session.execute(select(Client).where(Client.email == data.email)).scalars().first()

        if user is None or not verify_password(data.password, user.password_hash):
            raise HTTPException(401, "Неверный email или пароль")

        client_id = user.id

    request.session.clear()                 # защита от подмены сессии
    request.session["client_id"] = client_id

    return {"status": True, "message": "Вы успешно вошли!"}


# Возвращает клиента из сессии или None, если вход не выполнен.
def get_current_user(request: Request):
    client_id = request.session.get("client_id")
    if client_id is None:
        return None

    with SessionLocal() as session:
        return session.get(Client, client_id)


# Личный кабинет: пускает только авторизованных
@app.get("/personalaccount", response_class=HTMLResponse)
def personal_account(request: Request):
    client = get_current_user(request)

    if client is None:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(request, "personalaccount.html", {"client": client},)

# Пост-запрос для выхода из личного кабинета, когда нажмешь на кнопку ВЫЙТИ
@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)





# Ручка по получению страницы shop_of_parts.html
@app.get("/shop", response_class=HTMLResponse)
def shop_page(request: Request):
    client = get_current_user(request)
    return templates.TemplateResponse(
        request, "shop_of_parts.html", {"client": client}
    )


# Ручка по получению страницы password_forgot.html
@app.get("/password/forgot", response_class=HTMLResponse)
def forgot_his_password(request: Request):
    client = get_current_user(request)
    return templates.TemplateResponse(request, "password_forgot.html", {"client": client})



















if __name__ == "__main__":
    uvicorn.run(
        "main:app",  # название файла (main.py) и объекта app
        host="0.0.0.0",
        port=8000,
        reload=True
    )


