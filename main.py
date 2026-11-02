
import uvicorn
from fastapi import FastAPI, Query, UploadFile, File
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, insert, or_, and_, update, delete, func
from sqlalchemy.orm import joinedload, selectinload
from starlette.middleware.sessions import SessionMiddleware

app = FastAPI(title="Simple FastAPI App")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.add_middleware(SessionMiddleware, secret_key="super-secret-key")


@app.get("/health")
def health_check():
    return {"status": "ok"}




@app.get("/homepage", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "home_page.html")

@app.get("/registration", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "registration.html")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",  # название файла (main.py) и объекта app
        host="0.0.0.0",
        port=8000,
        reload=True
    )


