"""Tests for crypto utils."""
import pytest
from app import create_app
from app.utils.crypto import encrypt_password, decrypt_password


def test_encrypt_decrypt():
    """Test encrypt and decrypt roundtrip."""
    app = create_app("testing")
    with app.app_context():
        plain = "secret123"
        enc = encrypt_password(plain)
        assert enc != plain
        assert decrypt_password(enc) == plain


def test_empty_password():
    """Test empty string."""
    app = create_app("testing")
    with app.app_context():
        assert encrypt_password("") == ""
        assert decrypt_password("") == ""
