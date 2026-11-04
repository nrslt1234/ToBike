
import uvicorn
from fastapi import FastAPI, Query, UploadFile, File, HTTPException
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, insert, or_, and_, update, delete, func
from sqlalchemy.orm import joinedload, selectinload
from starlette.middleware.sessions import SessionMiddleware

from DataBase.models import Client
from DataBase.session import SessionLocal
from schemas import RegistrationCreate, LoginCreate
from security import hash_password, verify_password

app = FastAPI(title="Simple FastAPI App")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.add_middleware(SessionMiddleware, secret_key="super-secret-key")


@app.get("/health")
def health_check():
    return {"status": "ok"}



# Ручка по получению страницы home_page.html
@app.get("/homepage", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "home_page.html")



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
def get_current_user(client_id):
    with SessionLocal() as session:
        stmt = select(Client).where(Client.id == client_id)
        client = session.execute(stmt).scalars().first()
        if not client:
            return {"status": False, "message": "Пользователь не найден"}

        return {
            "status": True,
            "name": client.name,
            "surname": client.surname,
            "email": client.email,
            "is_admin": client.is_admin
        }














if __name__ == "__main__":
    uvicorn.run(
        "main:app",  # название файла (main.py) и объекта app
        host="0.0.0.0",
        port=8000,
        reload=True
    )


