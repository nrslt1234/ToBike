"""Восстановление пароля: страница и (позже) отправка кода."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import get_current_user
from app.templating import templates

router = APIRouter(tags=["password"])


@router.get("/password/forgot", response_class=HTMLResponse)
def forgot_password_page(request: Request):
    client = get_current_user(request)
    return templates.TemplateResponse(
        request, "password_forgot.html", {"client": client}
    )
