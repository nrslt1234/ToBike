"""Публичные страницы: главная, магазин, служебные адреса."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.deps import get_current_user
from app.templating import templates



from sqlalchemy import select

from DataBase.models import Part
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
    """Отображает магазин с товарами из базы данных."""

    # Получаем данные текущего пользователя.
    client = get_current_user(request)

    # Открываем сессию для работы с PostgreSQL.
    with SessionLocal() as session:

        # Получаем только активные товары.
        # Сортируем их по ID от новых к старым.
        parts = session.execute(
            select(Part)
            .where(Part.is_active.is_(True))
            .order_by(Part.id.desc())
        ).scalars().all()

    # Преобразуем ORM-объекты товаров в обычные словари.
    # Создаём временную ссылку на фотографию, если она есть.
    items = [
        {
            "id": part.id,
            "title": part.title,
            "price": part.price,
            "description": part.description,
            "stock_qty": part.stock_qty,
            "category_id": part.category_id,
            "photo_url": photo_url(part.photo_key) if part.photo_key else None,
        }
        for part in parts
    ]

    # Передаём пользователя и список товаров в HTML-шаблон.
    return templates.TemplateResponse(request, "shop_of_parts.html", {"client": client, "parts": items})