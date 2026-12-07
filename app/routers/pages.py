"""Публичные страницы: главная, магазин, служебные адреса."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.deps import get_current_user
from app.templating import templates



from sqlalchemy import select

from DataBase.models import Part, Category
from DataBase.session import SessionLocal
from app.conf_minio import photo_url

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
    return templates.TemplateResponse(request, "home_page.html", {"client": client})


# Мы делаем три вещи:
# 1. Фильтруем товары по is_active.
# 2. Преобразуем объекты SQLAlchemy в обычные словари.
# 3. Добавляем к каждому товару ссылку на фотографию из MinIO.
@router.get("/shop", response_class=HTMLResponse)
def shop_page(request: Request):
    client = get_current_user(request)

    with SessionLocal() as session:
        categories = session.execute(select(Category).order_by(Category.id)).scalars().all()

        parts = session.execute(select(Part).where(Part.is_active.is_(True)).order_by(Part.id.desc())).scalars().all()

    category_names = {c.id: c.name for c in categories}

    items = [
        {
            "id": part.id,
            "title": part.title,
            "price": part.price,
            "description": part.description or "",
            "in_stock": part.stock_qty > 0,
            "category_id": part.category_id,
            "category_name": category_names.get(part.category_id, "Без категории"),
            "photo_url": photo_url(part.photo_key) if part.photo_key else None,
        }
        for part in parts
    ]

    return templates.TemplateResponse(
        request,
        "shop_of_parts.html",
        {"client": client, "parts": items, "categories": categories},
    )