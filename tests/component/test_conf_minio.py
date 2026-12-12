"""
Юнит-тесты работы с объектным хранилищем MinIO.

Вместо настоящего сервера MinIO используются заглушки.
Поэтому для выполнения тестов не нужны:
    - интернет;
    - запущенный сервер MinIO;
    - настоящие данные авторизации.

Мы проверяем создание клиентов, создание бакетов,
загрузку фотографий и генерацию временных ссылок.
"""

import pytest

# Класс исключения, которое возникает при ошибках S3/MinIO
from minio.error import S3Error

# Импортируем модуль, который будем тестировать
import app.conf_minio as conf_minio


# ============================================================
# ЗАГЛУШКА КЛИЕНТА MINIO
# ============================================================

class FakeMinio:
    """
    Имитирует настоящий класс Minio.

    Не подключается к серверу, а только сохраняет параметры,
    с которыми был создан объект.
    """

    # Общий список всех созданных объектов FakeMinio
    instances = []

    def __init__(
        self,
        endpoint,
        access_key=None,
        secret_key=None,
        secure=True,
        region=None,
    ):
        # Адрес сервера MinIO
        self.endpoint = endpoint

        # Логин для авторизации
        self.access_key = access_key

        # Пароль для авторизации
        self.secret_key = secret_key

        # Использовать ли HTTPS вместо HTTP
        self.secure = secure

        # Регион объектного хранилища
        self.region = region

        # Сохраняем созданный объект в общем списке,
        # чтобы при необходимости получить к нему доступ
        FakeMinio.instances.append(self)


# ============================================================
# ЗАГЛУШКА ОБЪЕКТНОГО ХРАНИЛИЩА
# ============================================================

class FakeStorage:
    """
    Имитирует работу хранилища MinIO.

    Позволяет проверять:
        - существование бакета;
        - создание бакета;
        - обработку ошибок;
        - загрузку объектов.

    Бакет — это контейнер для хранения объектов (файлов).
    """

    def __init__(self, exists=False, make_error=None):

        # Определяет, существует ли бакет.
        # False — бакета нет.
        # True — бакет уже существует.
        self.exists = exists

        # Исключение, которое нужно искусственно вызвать
        # при попытке создания бакета
        self.make_error = make_error

        # Список успешно созданных бакетов
        self.created = []

        # Список всех вызовов метода загрузки объектов
        self.put_calls = []

    def bucket_exists(self, name):
        # Имитируем проверку существования бакета.
        # Возвращаем значение, заданное в конструкторе
        return self.exists

    def make_bucket(self, name):
        # Если при создании заглушки была передана ошибка,
        # искусственно вызываем это исключение
        if self.make_error is not None:
            raise self.make_error

        # Если ошибки нет, записываем имя созданного бакета
        self.created.append(name)

    def put_object(self, bucket, key, data, length, content_type):
        """
        Имитирует загрузку файла в MinIO.

        Вместо настоящей загрузки сохраняет информацию
        о переданном объекте в словарь.
        """

        self.put_calls.append({
            # Имя бакета, куда загружается файл
            "bucket": bucket,

            # Уникальный ключ (имя объекта в хранилище)
            "key": key,

            # Читаем содержимое переданного потока данных
            "content": data.read(),

            # Размер файла в байтах
            "length": length,

            # MIME-тип файла, например image/jpeg
            "content_type": content_type,
        })


# ============================================================
# ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ СОЗДАНИЯ ОШИБОК
# ============================================================

def make_s3_error(code: str) -> S3Error:
    """
    Создаёт искусственную ошибку MinIO.

    Например:
        AccessDenied — недостаточно прав доступа.
        BucketAlreadyOwnedByYou — бакет уже принадлежит нам.

    Остальные аргументы содержат условные тестовые данные.
    """

    return S3Error(
        None,           # HTTP-ответ
        code,           # Код ошибки
        "message",      # Описание ошибки
        "resource",     # Ресурс, связанный с ошибкой
        "request-id",   # Идентификатор запроса
        "host-id",      # Идентификатор хоста
    )


# ============================================================
# ФИКСТУРЫ — ПОДГОТОВКА ТЕСТОВОГО ОКРУЖЕНИЯ
# ============================================================

@pytest.fixture(autouse=True)
def clear_instances():
    """
    Очищает список созданных клиентов перед каждым тестом.

    autouse=True означает, что фикстура запускается
    автоматически, даже если тест явно её не принимает.
    """

    FakeMinio.instances.clear()


@pytest.fixture
def minio_env(monkeypatch):
    """
    Устанавливает тестовые переменные окружения.

    Благодаря этому нам не нужны настоящие настройки
    из файла .env.
    """

    # Тестовый логин MinIO
    monkeypatch.setenv("MINIO_ROOT_USER", "user")

    # Тестовый пароль MinIO
    monkeypatch.setenv("MINIO_ROOT_PASSWORD", "password")

    # Внутренний адрес сервера MinIO
    monkeypatch.setenv("MINIO_ENDPOINT", "minio:9000")

    # После завершения теста pytest автоматически
    # восстановит исходные переменные окружения


# ============================================================
# ТЕСТ №1. ПУБЛИЧНЫЙ КЛИЕНТ БЕЗ ДАННЫХ АВТОРИЗАЦИИ
# ============================================================

def test_public_client_requires_credentials(monkeypatch):
    """
    Проверяем, что публичный клиент не создаётся
    без необходимых данных авторизации.
    """

    # Удаляем логин и пароль из окружения
    monkeypatch.delenv("MINIO_ROOT_USER", raising=False)
    monkeypatch.delenv("MINIO_ROOT_PASSWORD", raising=False)

    # Ожидаем, что функция выбросит RuntimeError.
    # Если исключение не возникнет, тест будет провален
    with pytest.raises(RuntimeError):
        conf_minio.get_public_client()


# ============================================================
# ТЕСТ №2. ВНУТРЕННИЙ КЛИЕНТ БЕЗ ДАННЫХ АВТОРИЗАЦИИ
# ============================================================

def test_get_client_requires_credentials(monkeypatch):
    """
    Проверяем, что внутренний клиент MinIO также
    требует наличия логина и пароля.
    """

    # Удаляем данные авторизации
    monkeypatch.delenv("MINIO_ROOT_USER", raising=False)
    monkeypatch.delenv("MINIO_ROOT_PASSWORD", raising=False)

    # Проверяем возникновение ожидаемого исключения
    with pytest.raises(RuntimeError):
        conf_minio.get_client()


# ============================================================
# ТЕСТ №3. СОЗДАНИЕ КЛИЕНТА ИЗ ПЕРЕМЕННЫХ ОКРУЖЕНИЯ
# ============================================================

def test_get_client_uses_env(minio_env, monkeypatch):
    """
    Проверяем, что get_client() правильно использует
    настройки из переменных окружения.
    """

    # Подменяем настоящий класс Minio нашей заглушкой.
    # Теперь get_client() создаст объект FakeMinio
    monkeypatch.setattr(conf_minio, "Minio", FakeMinio)

    # Создаём клиент
    client = conf_minio.get_client()

    # Проверяем адрес сервера
    assert client.endpoint == "minio:9000"

    # Проверяем логин
    assert client.access_key == "user"

    # Проверяем ожидаемое использование HTTP,
    # то есть отсутствие HTTPS
    assert client.secure is False


# ============================================================
# ТЕСТ №4. СОЗДАНИЕ КЛИЕНТА С HTTPS
# ============================================================

def test_get_client_secure_true(minio_env, monkeypatch):
    """
    Проверяем возможность включения HTTPS
    через переменную окружения MINIO_SECURE.
    """

    # Включаем использование защищённого соединения
    monkeypatch.setenv("MINIO_SECURE", "true")

    # Подменяем настоящий клиент заглушкой
    monkeypatch.setattr(conf_minio, "Minio", FakeMinio)

    # Проверяем, что строка "true" из окружения
    # преобразуется в логическое значение True
    assert conf_minio.get_client().secure is True


# ============================================================
# ТЕСТ №5. ИСПОЛЬЗОВАНИЕ ПУБЛИЧНОГО АДРЕСА MINIO
# ============================================================

def test_public_client_prefers_public_endpoint(
    minio_env, monkeypatch
):
    """
    Проверяем, что публичный клиент использует
    MINIO_PUBLIC_ENDPOINT вместо внутреннего адреса.

    Это необходимо, например, при генерации ссылок
    на фотографии, которые должен открывать браузер.
    """

    # Устанавливаем отдельный публичный адрес
    monkeypatch.setenv(
        "MINIO_PUBLIC_ENDPOINT", "localhost:9000"
    )

    # Подменяем настоящий класс Minio
    monkeypatch.setattr(conf_minio, "Minio", FakeMinio)

    # Создаём публичный клиент
    client = conf_minio.get_public_client()

    # Проверяем, что выбран публичный адрес,
    # а не внутренний адрес minio:9000
    assert client.endpoint == "localhost:9000"

    # Проверяем ожидаемый регион хранилища.
    # Регион используется в том числе при подписании запросов
    assert client.region == "us-east-1"


# ============================================================
# ТЕСТ №6. ПУБЛИЧНЫЙ АДРЕС НЕ УКАЗАН
# ============================================================

def test_public_client_falls_back_to_internal(
    minio_env, monkeypatch
):
    """
    Проверяем запасной вариант (fallback).

    Если публичный адрес не указан, функция
    должна использовать внутренний адрес MinIO.
    """

    # Удаляем переменную с публичным адресом
    monkeypatch.delenv(
        "MINIO_PUBLIC_ENDPOINT", raising=False
    )

    # Подменяем настоящий клиент
    monkeypatch.setattr(conf_minio, "Minio", FakeMinio)

    # Проверяем использование внутреннего адреса
    assert conf_minio.get_public_client().endpoint == "minio:9000"


# ============================================================
# ТЕСТ №7. СОЗДАНИЕ ОТСУТСТВУЮЩЕГО БАКЕТА
# ============================================================

def test_ensure_bucket_creates_missing(minio_env, monkeypatch):
    """
    Проверяем, что ensure_bucket() создаёт бакет,
    если он ещё не существует.
    """

    # Создаём заглушку, в которой бакет отсутствует
    storage = FakeStorage(exists=False)

    # Подменяем функцию get_client().
    # Теперь вместо настоящего клиента она возвращает
    # заранее созданный объект FakeStorage.
    #
    # lambda: storage — функция без аргументов,
    # которая возвращает объект storage
    monkeypatch.setattr(
        conf_minio, "get_client", lambda: storage
    )

    # Вызываем тестируемую функцию
    conf_minio.ensure_bucket()

    # Проверяем, что был создан ровно один бакет
    # с именем, указанным в конфигурации приложения
    assert storage.created == [conf_minio.BUCKET]


# ============================================================
# ТЕСТ №8. БАКЕТ УЖЕ СУЩЕСТВУЕТ
# ============================================================

def test_ensure_bucket_skips_existing(minio_env, monkeypatch):
    """
    Проверяем, что существующий бакет
    не создаётся повторно.
    """

    # Имитируем уже существующий бакет
    storage = FakeStorage(exists=True)

    # Подменяем функцию получения клиента
    monkeypatch.setattr(
        conf_minio, "get_client", lambda: storage
    )

    # Вызываем функцию проверки бакета
    conf_minio.ensure_bucket()

    # Список созданных бакетов должен остаться пустым,
    # поскольку создавать ничего не требовалось
    assert storage.created == []


# ============================================================
# ТЕСТ №9. БАКЕТ УЖЕ ПРИНАДЛЕЖИТ НАМ
# ============================================================

def test_ensure_bucket_ignores_already_owned(
    minio_env, monkeypatch
):
    """
    Проверяем обработку ошибки BucketAlreadyOwnedByYou.

    Такая ситуация может возникнуть, если два процесса
    одновременно пытаются создать один и тот же бакет.
    """

    # Создаём заглушку, которая при попытке создания
    # бакета выбросит указанное исключение
    storage = FakeStorage(
        make_error=make_s3_error("BucketAlreadyOwnedByYou")
    )

    # Подменяем получение клиента
    monkeypatch.setattr(
        conf_minio, "get_client", lambda: storage
    )

    # Функция должна проигнорировать эту конкретную ошибку.
    # Если исключение выйдет наружу, тест будет провален.
    # Поэтому дополнительный assert здесь не требуется
    conf_minio.ensure_bucket()


# ============================================================
# ТЕСТ №10. ОБРАБОТКА ДРУГИХ ОШИБОК MINIO
# ============================================================

def test_ensure_bucket_reraises_other_errors(
    minio_env, monkeypatch
):
    """
    Проверяем, что серьёзные ошибки не игнорируются.

    Например, AccessDenied означает,
    что у клиента недостаточно прав доступа.
    """

    # Имитируем ошибку недостаточных прав
    storage = FakeStorage(
        make_error=make_s3_error("AccessDenied")
    )

    # Подменяем функцию получения клиента
    monkeypatch.setattr(
        conf_minio, "get_client", lambda: storage
    )

    # Ожидаем, что ensure_bucket() не подавит эту ошибку,
    # а передаст исключение вызывающему коду
    with pytest.raises(S3Error):
        conf_minio.ensure_bucket()


# ============================================================
# ТЕСТ №11. ЗАГРУЗКА ФОТОГРАФИИ В MINIO
# ============================================================

def test_upload_photo_puts_object(minio_env, monkeypatch):
    """
    Проверяем, что upload_photo() правильно передаёт
    фотографию в объектное хранилище.
    """

    # Создаём тестовое хранилище
    storage = FakeStorage()

    # Вместо настоящего клиента возвращаем заглушку
    monkeypatch.setattr(
        conf_minio, "get_client", lambda: storage
    )

    # Вызываем функцию загрузки фотографии.
    #
    # b"image-bytes" — тестовое содержимое файла в байтах.
    # products/abc.jpg — ключ объекта в хранилище.
    # image/jpeg — MIME-тип фотографии
    key = conf_minio.upload_photo(
        b"image-bytes",
        "products/abc.jpg",
        "image/jpeg",
    )

    # Проверяем, что функция возвращает ключ
    # загруженного объекта
    assert key == "products/abc.jpg"

    # Проверяем, какие данные были переданы
    # методу put_object()
    assert storage.put_calls == [{
        # Правильный бакет
        "bucket": conf_minio.BUCKET,

        # Правильное имя объекта
        "key": "products/abc.jpg",

        # Содержимое файла не изменилось
        "content": b"image-bytes",

        # Размер содержимого составляет 11 байт
        "length": 11,

        # Правильный MIME-тип файла
        "content_type": "image/jpeg",
    }]


# ============================================================
# ТЕСТ №12. ГЕНЕРАЦИЯ ССЫЛКИ С ПУСТЫМ КЛЮЧОМ
# ============================================================

def test_photo_url_empty_key(monkeypatch):
    """
    Проверяем поведение photo_url(),
    если фотография отсутствует.

    В таком случае нет смысла создавать клиент MinIO
    и пытаться генерировать ссылку.
    """

    # Создаём функцию, которая всегда вызывает ошибку.
    # Она нужна, чтобы обнаружить нежелательный вызов
    # функции get_public_client()
    def fail():
        raise AssertionError(
            "get_public_client не должен вызываться"
        )

    # Подменяем функцию получения публичного клиента.
    # Если тестируемая функция попытается вызвать её,
    # возникнет AssertionError и тест не пройдёт
    monkeypatch.setattr(
        conf_minio, "get_public_client", fail
    )

    # Передаём пустой ключ фотографии.
    # Ожидаем пустую строку без создания клиента
    assert conf_minio.photo_url("") == ""


# ============================================================
# ТЕСТ №13. ГЕНЕРАЦИЯ ВРЕМЕННОЙ ССЫЛКИ
# ============================================================

def test_photo_url_passes_expiration(minio_env, monkeypatch):
    """
    Проверяем генерацию временной подписанной ссылки
    на фотографию (Presigned URL).

    Такая ссылка позволяет получить доступ к объекту
    в течение ограниченного времени.
    """

    # Словарь, в который будем записывать параметры,
    # переданные при генерации ссылки
    captured = {}

    # Создаём заглушку публичного клиента MinIO
    class FakePublic:

        def presigned_get_object(self, bucket, key, expires):
            # Сохраняем имя бакета
            captured["bucket"] = bucket

            # Сохраняем ключ фотографии
            captured["key"] = key

            # Сохраняем время действия ссылки
            captured["expires"] = expires

            # Возвращаем искусственную ссылку.
            # Настоящий URL не генерируется
            return "http://example/url"

    # Подменяем получение публичного клиента.
    # Теперь функция будет работать с FakePublic
    monkeypatch.setattr(
        conf_minio,
        "get_public_client",
        lambda: FakePublic(),
    )

    # Генерируем ссылку на фотографию,
    # которая должна действовать 15 минут
    url = conf_minio.photo_url(
        "products/abc.jpg",
        expires_minutes=15,
    )

    # Проверяем возвращённую ссылку
    assert url == "http://example/url"

    # Проверяем имя бакета
    assert captured["bucket"] == conf_minio.BUCKET

    # Проверяем ключ фотографии
    assert captured["key"] == "products/abc.jpg"

    # Проверяем время действия ссылки в секундах.
    # 15 минут * 60 секунд = 900 секунд.
    #
    # total_seconds() — метод объекта timedelta
    assert captured["expires"].total_seconds() == 15 * 60