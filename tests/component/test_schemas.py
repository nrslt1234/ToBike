"""Тесты правил валидации Pydantic-схем.

Проверяем не «работает ли Pydantic», а наши собственные ограничения:
длины, границы, обязательность полей.
"""

import pytest
from pydantic import ValidationError

from schemas import (
    ForgotCreate,
    LoginCreate,
    NewPassword,
    ProductCreate,
    RegistrationCreate,
    VerifyCode,
)


VALID = {
    "surname": "Иванов",
    "name": "Иван",
    "middle_name": "Иванович",
    "email": "ivan@mail.ru",
    "password": "secret123",
    "phone": "+79990000000",
}


def payload(**overrides):
    """Копия валидных данных с заменой нужных полей."""
    return {**VALID, **overrides}


# ---------- Регистрация ----------

def test_valid_registration_passes():
    user = RegistrationCreate(**VALID)
    assert user.email == "ivan@mail.ru"


def test_bad_email_rejected():
    with pytest.raises(ValidationError):
        RegistrationCreate(**payload(email="не-почта"))


def test_short_password_rejected():
    with pytest.raises(ValidationError):
        RegistrationCreate(**payload(password="1234"))


def test_password_min_length_boundary():
    """Ровно 5 символов — минимум, допустим."""
    user = RegistrationCreate(**payload(password="12345"))
    assert user.password == "12345"


def test_short_phone_rejected():
    """9 символов — меньше минимума в 10."""
    with pytest.raises(ValidationError):
        RegistrationCreate(**payload(phone="123456789"))


def test_phone_min_length_boundary():
    """Ровно 10 символов — допустимо."""
    user = RegistrationCreate(**payload(phone="1234567890"))
    assert user.phone == "1234567890"


def test_missing_middle_name_rejected():
    """middle_name объявлен без значения по умолчанию — значит обязателен."""
    data = payload()
    data.pop("middle_name")

    with pytest.raises(ValidationError):
        RegistrationCreate(**data)


# ---------- Вход ----------

def test_login_bad_email_rejected():
    with pytest.raises(ValidationError):
        LoginCreate(email="не-почта", password="secret123")


def test_login_short_password_rejected():
    with pytest.raises(ValidationError):
        LoginCreate(email="ivan@mail.ru", password="1234")


# ---------- Восстановление пароля ----------

def test_forgot_accepts_any_string():
    """Схема не валидирует email — фиксирует текущее поведение."""
    schema = ForgotCreate(email="привет")
    assert schema.email == "привет"


@pytest.mark.parametrize("code", ["12345", "1234567", ""])
def test_verify_code_wrong_length_rejected(code):
    with pytest.raises(ValidationError):
        VerifyCode(email="ivan@mail.ru", code=code)


def test_verify_code_six_digits_accepted():
    schema = VerifyCode(email="ivan@mail.ru", code="123456")
    assert schema.code == "123456"


@pytest.mark.parametrize("password, should_pass", [
    ("1234567", False),
    ("12345678", True),
    ("a" * 40, True),
    ("a" * 41, False),
])
def test_new_password_length_bounds(password, should_pass):
    try:
        NewPassword(email="ivan@mail.ru", new_password=password)
    except ValidationError:
        assert should_pass is False
    else:
        assert should_pass is True


# ---------- Создание товара ----------

def test_product_negative_price_rejected():
    with pytest.raises(ValidationError):
        ProductCreate(title="Цепь", price=-1, category_id=1)


def test_product_zero_price_accepted():
    """Цена 0 — граница, допустима."""
    product = ProductCreate(title="Цепь", price=0, category_id=1)
    assert product.price == 0


def test_product_stock_default_is_zero():
    product = ProductCreate(title="Цепь", price=100, category_id=1)
    assert product.stock_qty == 0


def test_product_negative_stock_rejected():
    with pytest.raises(ValidationError):
        ProductCreate(title="Цепь", price=100, stock_qty=-5, category_id=1)


def test_product_photo_key_is_optional():
    product = ProductCreate(title="Цепь", price=100, category_id=1)
    assert product.photo_key is None


def test_product_title_too_short_rejected():
    with pytest.raises(ValidationError):
        ProductCreate(title="Ц", price=100, category_id=1)


def test_product_category_id_required():
    with pytest.raises(ValidationError):
        ProductCreate(title="Цепь", price=100)