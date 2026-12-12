"""Восстановление пароля: код на почту, проверка, смена пароля."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

import app.routers.password_reset as password_reset
from DataBase.models import Passwordcode
from DataBase.session import SessionLocal


def make_code(email: str, code: str = "123456", minutes: int = 15, attempts: int = 0) -> int:
    """Кладёт код в базу напрямую — так тесты не зависят от генерации."""
    with SessionLocal() as session:
        record = Passwordcode(
            email=email,
            code=code,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=minutes),
            attempts=attempts,
        )
        session.add(record)
        session.commit()
        return record.id


@pytest.fixture
def sent_codes(monkeypatch):
    """Перехватывает письма вместо реальной отправки."""
    captured = []

    def fake_send(email: str, code: str) -> bool:
        captured.append((email, code))
        return True

    monkeypatch.setattr(password_reset, "send_verification_code", fake_send)
    return captured


# ---------- Отправка кода ----------

def test_forgot_unknown_email_same_response(client, sent_codes):
    response = client.post("/password/forgot", json={"email": "nobody@mail.ru"})

    assert response.status_code == 200
    assert response.json()["status"] is True
    assert sent_codes == []

    with SessionLocal() as session:
        assert session.execute(select(Passwordcode)).scalars().first() is None


def test_forgot_known_email_creates_code(client, make_client, sent_codes):
    make_client(email="ivan@mail.ru")

    response = client.post("/password/forgot", json={"email": "ivan@mail.ru"})

    assert response.status_code == 200
    assert len(sent_codes) == 1
    email, code = sent_codes[0]
    assert email == "ivan@mail.ru"
    assert len(code) == 6
    assert code.isdigit()

    with SessionLocal() as session:
        record = session.execute(select(Passwordcode)).scalars().first()

    assert record.code == code
    assert record.attempts == 0
    assert record.expires_at > datetime.now(timezone.utc)


def test_forgot_response_is_identical_for_both(client, make_client, sent_codes):
    make_client(email="ivan@mail.ru")

    known = client.post("/password/forgot", json={"email": "ivan@mail.ru"})
    unknown = client.post("/password/forgot", json={"email": "nobody@mail.ru"})

    assert known.json() == unknown.json()


def test_forgot_replaces_previous_code(client, make_client, sent_codes):
    make_client(email="ivan@mail.ru")

    client.post("/password/forgot", json={"email": "ivan@mail.ru"})
    client.post("/password/forgot", json={"email": "ivan@mail.ru"})

    with SessionLocal() as session:
        codes = session.execute(select(Passwordcode)).scalars().all()

    assert len(codes) == 1
    assert codes[0].code == sent_codes[-1][1]


# ---------- Проверка кода ----------

def test_verify_without_code_returns_400(client):
    response = client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": "123456"},
    )

    assert response.status_code == 400


def test_verify_wrong_code_increments_attempts(client, make_client):
    make_client(email="ivan@mail.ru")
    make_code("ivan@mail.ru", code="123456")

    response = client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": "000000"},
    )

    assert response.status_code == 400

    with SessionLocal() as session:
        record = session.execute(select(Passwordcode)).scalars().first()

    assert record.attempts == 1


def test_verify_expired_code(client, make_client):
    make_client(email="ivan@mail.ru")
    make_code("ivan@mail.ru", minutes=-1)

    response = client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": "123456"},
    )

    assert response.status_code == 400
    assert "истёк" in response.json()["detail"]


def test_verify_after_five_attempts_blocked(client, make_client):
    make_client(email="ivan@mail.ru")
    make_code("ivan@mail.ru", attempts=5)

    response = client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": "123456"},
    )

    assert response.status_code == 429


def test_verify_correct_code(client, make_client):
    make_client(email="ivan@mail.ru")
    make_code("ivan@mail.ru", code="123456")

    response = client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": "123456"},
    )

    assert response.status_code == 200
    assert response.json()["status"] is True


# ---------- Смена пароля ----------

def test_new_password_without_pass_forbidden(client):
    response = client.post(
        "/password/forgot/code/new",
        json={"email": "ivan@mail.ru", "new_password": "newsecret1"},
    )

    assert response.status_code == 403


def test_expired_pass_forbidden(client, make_client, monkeypatch):
    make_client(email="ivan@mail.ru")
    make_code("ivan@mail.ru", code="123456")

    client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": "123456"},
    )

    # пропуск живёт 10 минут — сдвигаем время вперёд
    monkeypatch.setattr(password_reset.time, "time", lambda: 10_000_000_000)

    response = client.post(
        "/password/forgot/code/new",
        json={"email": "ivan@mail.ru", "new_password": "newsecret1"},
    )

    assert response.status_code == 403


def test_full_flow_changes_password(client, make_client, sent_codes):
    make_client(email="ivan@mail.ru", password="oldsecret")

    client.post("/password/forgot", json={"email": "ivan@mail.ru"})
    code = sent_codes[0][1]

    assert client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": code},
    ).status_code == 200

    assert client.post(
        "/password/forgot/code/new",
        json={"email": "ivan@mail.ru", "new_password": "newsecret1"},
    ).status_code == 200

    # старая сессия не влияет: проверяем именно пароль
    assert client.post(
        "/login",
        json={"email": "ivan@mail.ru", "password": "newsecret1"},
    ).status_code == 200

    assert client.post(
        "/login",
        json={"email": "ivan@mail.ru", "password": "oldsecret"},
    ).status_code == 401

    with SessionLocal() as session:
        assert session.execute(select(Passwordcode)).scalars().first() is None


def test_pass_is_single_use(client, make_client):
    make_client(email="ivan@mail.ru")
    make_code("ivan@mail.ru", code="123456")

    client.post(
        "/password/forgot/code/verify",
        json={"email": "ivan@mail.ru", "code": "123456"},
    )

    first = client.post(
        "/password/forgot/code/new",
        json={"email": "ivan@mail.ru", "new_password": "newsecret1"},
    )
    second = client.post(
        "/password/forgot/code/new",
        json={"email": "ivan@mail.ru", "new_password": "another123"},
    )

    assert first.status_code == 200
    assert second.status_code == 403