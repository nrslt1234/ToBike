import pytest
from pydantic import ValidationError

from schemas import RegistrationCreate, LoginCreate, ForgotCreate, VerifyCode

VALID = {
    "surname": "Иванов",
    "name": "Иван",
    "middle_name": "Иванович",
    "email": "ivan@mail.ru",
    "password": "secret123",
    "phone": "+79990000000",
}



# Главная задача данных тестов — убедиться, что Pydantic правильно проверяет данные, которые пользователь отправляет на сервер.

def payload(**overrides):
    return {**VALID, **overrides}




# Проверяем, что регистрация с корректными данными успешно проходит валидацию.
def test_valid_registration_passes():
    user = RegistrationCreate(**VALID)
    assert user.email == "ivan@mail.ru"





# Проверяем, что Pydantic отклоняет регистрацию с некорректным email.
def test_bad_email_rejected():
    with pytest.raises(ValidationError):
        RegistrationCreate(**payload(email="не-почта"))



# Проверяем, что пароль короче минимально допустимой длины отклоняется.
def test_short_password_rejected():
    with pytest.raises(ValidationError):
        RegistrationCreate(**payload(password="1234"))


# Проверяем граничное значение: пароль минимально допустимой длины должен приниматься.
def test_password_min_length_boundary():
    """Ровно 5 символов — минимум, допустим."""
    user = RegistrationCreate(**payload(password="12345"))
    assert user.password == "12345"


# Проверяем, что номер телефона короче минимально допустимой длины отклоняется.
def test_short_phone_rejected():
    with pytest.raises(ValidationError):
        RegistrationCreate(**payload(phone="123456789"))


def test_phone_min_length_boundary():
    """Ровно 10 символов — допустимо."""
    user = RegistrationCreate(**payload(phone="1234567890"))
    assert user.phone == "1234567890"



# Проверяем, что регистрация без обязательного поля middle_name отклоняется.
def test_missing_middle_name_rejected():
    """middle_name объявлен без значения по умолчанию — значит обязателен."""
    data = payload()
    data.pop("middle_name")

    with pytest.raises(ValidationError):
        RegistrationCreate(**data)



# Проверяем, что схема авторизации отклоняет некорректный email.
def test_login_bad_email_rejected():
    with pytest.raises(ValidationError):
        LoginCreate(email="не-почта", password="secret123")



# Проверяем, что схема авторизации отклоняет пароль короче установленного минимума.
def test_login_short_password_rejected():
    with pytest.raises(ValidationError):
        LoginCreate(email="ivan@mail.ru", password="1234")






def test_forgot_accepts_any_string():
    """Схема не валидирует email — так сейчас работает."""
    schema = ForgotCreate(email="привет")
    assert schema.email == "привет"


@pytest.mark.parametrize("code", ["12345", "1234567", ""])
def test_verify_code_wrong_length_rejected(code):
    with pytest.raises(ValidationError):
        VerifyCode(email="ivan@mail.ru", code=code)


def test_verify_code_six_digits_accepted():
    schema = VerifyCode(email="ivan@mail.ru", code="123456")
    assert schema.code == "123456"