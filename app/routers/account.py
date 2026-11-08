"""Личный кабинет."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.deps import get_current_user
from app.templating import templates

router = APIRouter(tags=["account"])


@router.get("/personalaccount", response_class=HTMLResponse)
def personal_account(request: Request):
    client = get_current_user(request)

    if client is None:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request, "personalaccount.html", {"client": client}
    )
