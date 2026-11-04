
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
from schemas import RegistrationCreate
from security import hash_password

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
def homes(request: Request, data: RegistrationCreate):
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
def home(request: Request):
    return templates.TemplateResponse(request, "login.html")














if __name__ == "__main__":
    uvicorn.run(
        "main:app",  # название файла (main.py) и объекта app
        host="0.0.0.0",
        port=8000,
        reload=True
    )


