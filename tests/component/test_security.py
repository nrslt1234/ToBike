import pytest
from security import hash_password, verify_password


# Проверяем, что функция hash_password не возвращает исходный пароль.
# Пароль должен преобразовываться в хеш, а не храниться в открытом виде.
def test_hash_is_not_plain_password():
    assert hash_password("secret123") != "secret123"


# Проверяем, что при хешировании одного и того же пароля
# каждый раз получается разный хеш.
# Это достигается благодаря случайной соли (salt).
# Таким образом, одинаковые пароли не имеют одинаковых хешей.
def test_same_password_gives_different_hashes():
    assert hash_password("secret123") != hash_password("secret123")


# Проверяем, что функция verify_password правильно принимает
# настоящий пароль при сравнении с его хешем.
# Если пользователь вводит правильный пароль, результат должен быть True.
def test_verify_accepts_correct_password():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed) is True


# Проверяем, что функция verify_password отклоняет неправильный пароль.
# Даже если пароль отличается всего одним символом,
# результат проверки должен быть False.
def test_verify_rejects_wrong_password():
    hashed = hash_password("secret123")
    assert verify_password("secret124", hashed) is False


# Проверяем, что система отклоняет пароли, похожие на настоящий,
# но отличающиеся пробелом, регистром или длиной.
# Это защищает от ситуации, когда проверка пароля работает некорректно
# и принимает не совсем правильный пароль.
@pytest.mark.parametrize("wrong", [
    "secret123 ",      # пробел в конце
    "Secret123",       # другая буква в регистре
    "secret12",        # на символ короче
    "secret1234",      # на символ длиннее
])
def test_verify_rejects_similar_passwords(wrong):
    hashed = hash_password("secret123")
    assert verify_password(wrong, hashed) is False


# Проверяем, что функция hash_password использует алгоритм Argon2.
# Хеш Argon2 обычно начинается с "$argon2".
# Если алгоритм случайно заменят, например, на SHA-256,
# этот тест обнаружит изменение.
def test_hash_uses_argon2():
    assert hash_password("secret123").startswith("$argon2")


# Проверяем, что система умеет работать с паролями,
# содержащими символы Unicode, например кириллицу.
# Правильный пароль на русском языке должен успешно проходить проверку.
def test_unicode_password_supported():
    hashed = hash_password("пароль-с-кириллицей-123")
    assert verify_password("пароль-с-кириллицей-123", hashed) is True


# Проверяем, что система поддерживает длинные пароли.
# В данном случае проверяем пароль длиной 200 символов.
# После хеширования такой пароль должен успешно проходить проверку.
def test_long_password_supported():
    password = "a" * 200
    assert verify_password(password, hash_password(password)) is True


# Проверяем, что при передаче повреждённого или неправильного хеша
# функция verify_password не вызывает ошибку и не роняет приложение.
# Вместо этого она должна безопасно вернуть False.
def test_verify_broken_hash_returns_false():
    assert verify_password("secret123", "не-хеш") is False


# Проверяем, что функция verify_password корректно обрабатывает
# отсутствие хеша (None).
# Если хеш не найден или не передан, проверка должна вернуть False,
# а не вызвать исключение.
def test_verify_none_hash_returns_false():
    assert verify_password("secret123", None) is False





# Проверка повторного использования хеша. Проверяем, что проверка пароля не изменяет хеш и может многократно использоваться.
def test_hash_can_be_verified_multiple_times():
    hashed = hash_password("secret123")

    assert verify_password("secret123", hashed) is True
    assert verify_password("secret123", hashed) is True


# Проверка теста на усечение
def test_long_password_not_truncated():
    base = "a" * 200
    hashed = hash_password(base)
    assert verify_password(base + "b", hashed) is False



# проверка пустого пароля
def test_empty_password():
    hashed = hash_password("")
    assert verify_password("", hashed) is True




















