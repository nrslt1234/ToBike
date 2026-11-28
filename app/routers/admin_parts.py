import uuid

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select

from app.conf_minio import upload_photo
from app.deps import get_current_user
from app.templating import templates
from DataBase.models import Category, Part
from DataBase.session import SessionLocal
from schemas import ProductCreate

router = APIRouter(prefix="/admin", tags=["admin"])

ALLOWED = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MAX_SIZE = 5 * 1024 * 1024          # 5 МБ


# 1) Показывает администратору страницу добавления товара.
#
# 2) Загружает фотографию товара в MinIO.
#
# 3) Создаёт товар в базе данных PostgreSQL.







# Отображает страницу добавления нового товара.
# Проверяет, авторизован ли пользователь и является ли он администратором.
# Получает список категорий из PostgreSQL и передаёт их в HTML-шаблон.
@router.get("/parts/new", response_class=HTMLResponse)
def new_part_page(request: Request):
    user = get_current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    if not user.is_admin:
        return RedirectResponse("/personalaccount", status_code=303)

    with SessionLocal() as session:
        categories = session.execute(select(Category)).scalars().all()

    return templates.TemplateResponse(request, "add_product.html", {"client": user, "categories": categories})





# Принимает фотографию товара от администратора.
# Проверяет права доступа, формат и размер загружаемого файла (максимум 5 МБ).
# Генерирует уникальное имя файла и загружает фотографию в MinIO.
# Возвращает ключ (photo_key), по которому фотографию можно найти в хранилище.
@router.post("/parts/photo")
async def upload_part_photo(request: Request, file: UploadFile = File(...)):
    user = get_current_user(request)
    if user is None or not user.is_admin:
        raise HTTPException(403, "Недостаточно прав")

    ext = ALLOWED.get(file.content_type)
    if ext is None:
        raise HTTPException(400, "Разрешены только JPEG, PNG и WebP")

    data = await file.read()
    if len(data) > MAX_SIZE:
        raise HTTPException(400, "Файл больше 5 МБ")

    key = f"products/{uuid.uuid4().hex}.{ext}"

    try:
        upload_photo(data, key, file.content_type)
    except Exception as error:
        print(f"❌ MinIO: {error}")
        raise HTTPException(503, "Хранилище недоступно, попробуйте позже")

    return {"photo_key": key}





# Создаёт новую запись о товаре в PostgreSQL.
# Проверяет права администратора и существование указанной категории.
# Получает данные товара из Pydantic-схемы ProductCreate.
# Сохраняет название, цену, количество, описание, категорию и ключ фотографии.
# Возвращает статус создания товара и его идентификатор (ID).
@router.post("/parts")
def create_part(request: Request, data: ProductCreate):
    user = get_current_user(request)
    if user is None or not user.is_admin:
        raise HTTPException(403, "Недостаточно прав")

    with SessionLocal() as session:
        if session.get(Category, data.category_id) is None:
            raise HTTPException(400, "Категория не найдена")

        part = Part(
            title=data.title,
            price=data.price,
            stock_qty=data.stock_qty,
            description=data.description or None,
            photo_key=data.photo_key,
            category_id=data.category_id,
        )
        session.add(part)
        session.commit()
        session.refresh(part)
        part_id = part.id

    return {"status": True, "id": part_id}