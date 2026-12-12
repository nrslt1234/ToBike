"""
Интеграционные тесты системы авторизации.

Проверяем:
    - регистрацию пользователей;
    - вход в аккаунт;
    - доступ к личному кабинету;
    - выход из аккаунта.

Используется настоящая тестовая база PostgreSQL.
Фикстуры для подготовки окружения находятся в conftest.py.
"""

# select — функция SQLAlchemy для построения SELECT-запросов
from sqlalchemy import select

# ORM-модель пользователя
from DataBase.models import Client

# Фабрика сессий для работы с базой данных
from DataBase.session import SessionLocal


# ============================================================
# ТЕСТОВЫЕ ДАННЫЕ
# ============================================================

# Словарь с корректными данными для регистрации.
# Используем его в разных тестах, чтобы не дублировать данные
VALID = {
    "surname": "Петров",
    "name": "Пётр",
    "middle_name": "Петрович",
    "email": "petr@mail.ru",
    "phone": "+79991112233",
    "password": "secret123",
}


# ============================================================
# РЕГИСТРАЦИЯ
# ============================================================


# ТЕСТ №1. Успешная регистрация пользователя

def test_registration_success(client):
    """
    Проверяем, что пользователь успешно регистрируется,
    сохраняется в базе данных и не получает права администратора.
    """

    # Отправляем POST-запрос с данными регистрации.
    # json=VALID автоматически преобразует словарь в JSON
    response = client.post("/registration/person", json=VALID)

    # Проверяем успешный HTTP-статус
    assert response.status_code == 200

    # Проверяем, что приложение сообщило
    # об успешной регистрации
    assert response.json()["status"] is True

    # Открываем сессию для проверки данных в PostgreSQL
    with SessionLocal() as session:

        # Выполняем SELECT-запрос.
        # Ищем пользователя с указанным email
        user = session.execute(
            select(Client).where(Client.email == "petr@mail.ru")
        ).scalars().first()

    # Проверяем, что пользователь действительно появился в БД
    assert user is not None

    # Проверяем, что пароль не сохранён в открытом виде.
    # В базе должно находиться другое значение — хеш пароля
    assert user.password_hash != "secret123"

    # Проверяем, что обычный пользователь
    # не получил права администратора при регистрации
    assert user.is_admin is False


# ТЕСТ №2. Сохранение имени и фамилии

def test_registration_stores_name(client):
    """
    Проверяем, что персональные данные пользователя
    правильно сохраняются в базе данных.
    """

    # **VALID распаковывает все элементы словаря.
    # Поле name указывается явно
    client.post(
        "/registration/person",
        json={**VALID, "name": "Пётр"},
    )

    # Получаем зарегистрированного пользователя из базы
    with SessionLocal() as session:
        user = session.execute(
            select(Client).where(Client.email == "petr@mail.ru")
        ).scalars().first()

    # Проверяем правильность сохранённого имени
    assert user.name == "Пётр"

    # Проверяем правильность сохранённой фамилии
    assert user.surname == "Петров"


# ТЕСТ №3. Регистрация с уже существующим email

def test_registration_duplicate_email(client):
    """
    Проверяем, что нельзя зарегистрировать двух пользователей
    с одинаковой электронной почтой.
    """

    # Регистрируем первого пользователя
    client.post("/registration/person", json=VALID)

    # Пытаемся зарегистрировать второго пользователя.
    # Меняем номер телефона, но оставляем прежний email.
    #
    # Таким образом проверяем именно уникальность email,
    # а не номера телефона
    response = client.post(
        "/registration/person",
        json={**VALID, "phone": "+79995556677"},
    )

    # 409 Conflict — конфликт с существующими данными
    assert response.status_code == 409

    # Проверяем, что сообщение об ошибке содержит
    # ожидаемый текст
    assert "уже зарегистрирован" in response.json()["detail"]


# ТЕСТ №4. Регистрация с уже существующим телефоном

def test_registration_duplicate_phone(client):
    """
    Проверяем, что нельзя зарегистрировать двух пользователей
    с одинаковым номером телефона.
    """

    # Регистрируем первого пользователя
    client.post("/registration/person", json=VALID)

    # Пытаемся зарегистрировать второго пользователя.
    # Меняем email, но оставляем прежний телефон
    response = client.post(
        "/registration/person",
        json={**VALID, "email": "other@mail.ru"},
    )

    # Ожидаем конфликт из-за повторяющегося телефона
    assert response.status_code == 409


# ТЕСТ №5. Регистрация с некорректным email

def test_registration_invalid_email(client):
    """
    Проверяем валидацию входных данных.
    Некорректный email не должен приниматься приложением.
    """

    # Передаём корректные данные регистрации,
    # но заменяем email на неправильное значение
    response = client.post(
        "/registration/person",
        json={**VALID, "email": "не-почта"},
    )

    # 422 Unprocessable Content — данные запроса
    # не прошли проверку
    assert response.status_code == 422


# ============================================================
# ВХОД В АККАУНТ
# ============================================================


# ТЕСТ №6. Успешный вход

def test_login_success(client, make_client):
    """
    Проверяем, что зарегистрированный пользователь
    может войти в свой аккаунт.
    """

    # make_client — фикстура из conftest.py.
    # Создаём пользователя напрямую в базе данных,
    # чтобы не зависеть от эндпоинта регистрации
    make_client(
        email="ivan@mail.ru",
        password="secret123",
    )

    # Отправляем запрос на авторизацию
    # с правильным email и паролем
    response = client.post(
        "/login",
        json={
            "email": "ivan@mail.ru",
            "password": "secret123",
        },
    )

    # Проверяем успешный HTTP-статус
    assert response.status_code == 200

    # Проверяем успешный результат авторизации
    assert response.json()["status"] is True

    # Проверяем, что после входа клиент получил
    # cookie с именем session.
    #
    # Эта cookie будет использоваться в следующих запросах
    # для распознавания авторизованного пользователя
    assert client.cookies.get("session") is not None


# ТЕСТ №7. Вход с неправильным паролем

def test_login_wrong_password(client, make_client):
    """
    Проверяем, что пользователь не может войти
    с неправильным паролем.
    """

    # Создаём пользователя с известным паролем
    make_client(
        email="ivan@mail.ru",
        password="secret123",
    )

    # Отправляем правильный email,
    # но неправильный пароль
    response = client.post(
        "/login",
        json={
            "email": "ivan@mail.ru",
            "password": "wrong123",
        },
    )

    # 401 Unauthorized — аутентификация не пройдена
    assert response.status_code == 401


# ТЕСТ №8. Вход с несуществующим email

def test_login_unknown_email(client):
    """
    Проверяем, что незарегистрированный пользователь
    не может войти в аккаунт.
    """

    # Не создаём пользователя в базе данных.
    # Сразу пытаемся войти с несуществующим email
    response = client.post(
        "/login",
        json={
            "email": "nobody@mail.ru",
            "password": "secret123",
        },
    )

    # Приложение должно отказать во входе
    assert response.status_code == 401


# ============================================================
# ЛИЧНЫЙ КАБИНЕТ
# ============================================================


# ТЕСТ №9. Доступ без авторизации

def test_cabinet_requires_login(client):
    """
    Проверяем, что неавторизованный пользователь
    не может открыть личный кабинет.
    """

    # Пытаемся открыть личный кабинет без входа.
    #
    # follow_redirects=False запрещает автоматически
    # переходить по адресу перенаправления
    response = client.get(
        "/personalaccount",
        follow_redirects=False,
    )

    # 303 See Other — перенаправление на другой адрес
    assert response.status_code == 303

    # Проверяем, что пользователя перенаправляют
    # именно на страницу входа
    assert response.headers["location"] == "/login"


# ТЕСТ №10. Отображение данных пользователя

def test_cabinet_shows_user(client, make_client):
    """
    Проверяем, что авторизованный пользователь
    может открыть личный кабинет и увидеть свои данные.
    """

    # Создаём пользователя в базе данных
    make_client(
        email="ivan@mail.ru",
        password="secret123",
        name="Иван",
    )

    # Выполняем вход в аккаунт.
    # TestClient автоматически сохраняет полученные cookies
    client.post(
        "/login",
        json={
            "email": "ivan@mail.ru",
            "password": "secret123",
        },
    )

    # После авторизации открываем личный кабинет.
    # Cookie сессии будет передана автоматически
    response = client.get("/personalaccount")

    # Проверяем, что страница успешно загрузилась
    assert response.status_code == 200

    # response.text содержит текст HTTP-ответа.
    # В данном случае ожидаем HTML личного кабинета.
    #
    # Проверяем, что в ответе присутствует имя пользователя
    assert "Иван" in response.text


# ============================================================
# ВЫХОД ИЗ АККАУНТА
# ============================================================


# ТЕСТ №11. Выход и прекращение доступа к кабинету

def test_logout_redirects_and_clears_session(client, auth_client):
    """
    Проверяем, что после выхода из аккаунта
    пользователь теряет доступ к личному кабинету.
    """

    # auth_client — фикстура из conftest.py.
    # Создаёт пользователя и выполняет вход в аккаунт.
    #
    # Используется тот же объект TestClient,
    # который передан в аргументе client
    auth_client()

    # Отправляем POST-запрос на выход из аккаунта
    response = client.post(
        "/logout",
        follow_redirects=False,
    )

    # Проверяем, что приложение возвращает перенаправление
    assert response.status_code == 303

    # После выхода пользователь должен быть
    # перенаправлен на страницу входа
    assert response.headers["location"] == "/login"

    # Повторно пытаемся открыть личный кабинет.
    #
    # Если выход сработал правильно, приложение больше
    # не должно считать пользователя авторизованным.
    # Ожидаем перенаправление вместо доступа к кабинету
    assert client.get(
        "/personalaccount",
        follow_redirects=False,
    ).status_code == 303