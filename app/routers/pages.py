"""Публичные страницы: главная, магазин, служебные адреса."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.deps import get_current_user
from app.templating import templates

router = APIRouter(tags=["pages"])


@router.get("/health")
def health_check():
    """Проверка живости — для деплоя и мониторинга."""
    return {"status": "ok"}


@router.get("/", include_in_schema=False)
def root():
    """Корень сайта ведёт на главную."""
    return RedirectResponse("/homepage", status_code=303)


@router.get("/homepage", response_class=HTMLResponse)
def home_page(request: Request):
    client = get_current_user(request)
    return templates.TemplateResponse(
        request, "home_page.html", {"client": client}
    )


@router.get("/shop", response_class=HTMLResponse)
def shop_page(request: Request):
    client = get_current_user(request)
    return templates.TemplateResponse(
        request, "shop_of_parts.html", {"client": client}
    )
