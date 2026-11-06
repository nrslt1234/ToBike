import pytest
from security import hash_password, verify_password


def test_hash_is_not_password():
    assert hash_password("secret123") != "secret123"


def test_two_hashes_differ():
    assert hash_password("secret123") != hash_password("secret123")


def test_verify_ok():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed) is True


def test_verify_wrong():
    hashed = hash_password("secret123")
    assert verify_password("secret124", hashed) is False