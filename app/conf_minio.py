"""Клиент MinIO и работа с бакетом фотографий."""





"""
Клиент MinIO и работа с бакетом фотографий.

load_dotenv() загружает настройки из файла .env.
BUCKET хранит название бакета, в котором будут находиться фотографии.

get_client() создаёт клиент MinIO, используя адрес сервера,
логин, пароль и настройку HTTPS. Если логин или пароль
не указаны, возникает ошибка RuntimeError.

ensure_bucket() проверяет, существует ли нужный бакет.
Если существует — ничего не делает. Если отсутствует —
создаёт его. Ошибки MinIO обрабатываются через S3Error:
если бакет уже принадлежит пользователю, ошибка игнорируется,
остальные ошибки передаются дальше.

Функцию ensure_bucket() необходимо вызывать при запуске приложения.
"""


import os
import io
from dotenv import load_dotenv
from minio import Minio
from minio.error import S3Error

load_dotenv()

BUCKET = os.getenv("MINIO_BUCKET", "photos")


def get_client() -> Minio:
    endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
    user = os.getenv("MINIO_ROOT_USER")
    password = os.getenv("MINIO_ROOT_PASSWORD")
    secure = os.getenv("MINIO_SECURE", "false").lower() == "true"

    if not user or not password:
        raise RuntimeError("MINIO_ROOT_USER и MINIO_ROOT_PASSWORD не заданы в .env")

    return Minio(endpoint, access_key=user, secret_key=password, secure=secure)


def ensure_bucket() -> None:
    """Создать бакет, если его нет. Вызывать при старте приложения."""
    client = get_client()
    if client.bucket_exists(BUCKET):
        return
    try:
        client.make_bucket(BUCKET)
        print(f"✅ Бакет {BUCKET} создан")
    except S3Error as error:
        if error.code != "BucketAlreadyOwnedByYou":
            raise






def upload_photo(data: bytes, key: str, content_type: str) -> str:
    """Кладёт файл в бакет и возвращает ключ объекта."""
    get_client().put_object(BUCKET, key, io.BytesIO(data), length=len(data), content_type=content_type)
    return key