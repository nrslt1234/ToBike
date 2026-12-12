"""Админка: права доступа, загрузка фото, создание запчасти."""

import app.routers.admin_parts as admin_parts
from DataBase.models import Part
from DataBase.session import SessionLocal


# ---------- Страница формы ----------

def test_page_requires_login(client):
    response = client.get("/admin/parts/new", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_page_forbidden_for_user(client, auth_client):
    auth_client(email="user@mail.ru", is_admin=False)

    response = client.get("/admin/parts/new", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/personalaccount"


def test_page_opens_for_admin(client, auth_client, make_category):
    make_category(name="Трансмиссия")
    auth_client(email="admin@mail.ru", is_admin=True)

    response = client.get("/admin/parts/new")

    assert response.status_code == 200
    assert "Трансмиссия" in response.text


# ---------- Загрузка фото ----------

def test_upload_requires_admin(client, auth_client):
    auth_client(email="user@mail.ru", is_admin=False)

    response = client.post(
        "/admin/parts/photo",
        files={"file": ("chain.jpg", b"data", "image/jpeg")},
    )

    assert response.status_code == 403


def test_upload_rejects_wrong_type(client, auth_client):
    auth_client(email="admin@mail.ru", is_admin=True)

    response = client.post(
        "/admin/parts/photo",
        files={"file": ("notes.txt", b"data", "text/plain")},
    )

    assert response.status_code == 400


def test_upload_rejects_big_file(client, auth_client, monkeypatch):
    monkeypatch.setattr(admin_parts, "MAX_SIZE", 10)
    auth_client(email="admin@mail.ru", is_admin=True)

    response = client.post(
        "/admin/parts/photo",
        files={"file": ("chain.jpg", b"x" * 100, "image/jpeg")},
    )

    assert response.status_code == 400


def test_upload_returns_key(client, auth_client, monkeypatch):
    captured = {}

    def fake_upload(data, key, content_type):
        captured["data"] = data
        captured["key"] = key
        captured["content_type"] = content_type
        return key

    monkeypatch.setattr(admin_parts, "upload_photo", fake_upload)
    auth_client(email="admin@mail.ru", is_admin=True)

    response = client.post(
        "/admin/parts/photo",
        files={"file": ("chain.webp", b"image-bytes", "image/webp")},
    )

    assert response.status_code == 200

    key = response.json()["photo_key"]
    assert key.startswith("products/")
    assert key.endswith(".webp")
    assert captured["key"] == key
    assert captured["data"] == b"image-bytes"
    assert captured["content_type"] == "image/webp"


# ---------- Создание запчасти ----------

def test_create_requires_admin(client, auth_client, make_category):
    category_id = make_category()
    auth_client(email="user@mail.ru", is_admin=False)

    response = client.post(
        "/admin/parts",
        json={"title": "Цепь", "price": 100, "category_id": category_id},
    )

    assert response.status_code == 403


def test_create_rejects_unknown_category(client, auth_client):
    auth_client(email="admin@mail.ru", is_admin=True)

    response = client.post(
        "/admin/parts",
        json={"title": "Цепь", "price": 100, "category_id": 999},
    )

    assert response.status_code == 400


def test_create_part_success(client, auth_client, make_category):
    category_id = make_category()
    auth_client(email="admin@mail.ru", is_admin=True)

    response = client.post(
        "/admin/parts",
        json={
            "title": "Цепь HG40",
            "price": 2300,
            "stock_qty": 3,
            "description": "6/7/8 скорость",
            "photo_key": "products/abc.webp",
            "category_id": category_id,
        },
    )

    assert response.status_code == 200

    part_id = response.json()["id"]

    with SessionLocal() as session:
        part = session.get(Part, part_id)

    assert part.title == "Цепь HG40"
    assert int(part.price) == 2300
    assert part.stock_qty == 3
    assert part.photo_key == "products/abc.webp"
    assert part.category_id == category_id


def test_create_part_without_photo(client, auth_client, make_category):
    category_id = make_category()
    auth_client(email="admin@mail.ru", is_admin=True)

    response = client.post(
        "/admin/parts",
        json={"title": "Камера", "price": 600, "category_id": category_id},
    )

    assert response.status_code == 200

    with SessionLocal() as session:
        part = session.get(Part, response.json()["id"])

    assert part.photo_key is None




def test_upload_returns_503_when_storage_fails(client, auth_client, monkeypatch):
    auth_client(email="admin@mail.ru", is_admin=True)

    def broken_upload(data, key, content_type):
        raise RuntimeError("minio is down")

    monkeypatch.setattr(admin_parts, "upload_photo", broken_upload)

    response = client.post(
        "/admin/parts/photo",
        files={"file": ("chain.jpg", b"data", "image/jpeg")},
    )

    assert response.status_code == 503