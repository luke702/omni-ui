"""Password encryption using Fernet."""
from flask import current_app
from cryptography.fernet import Fernet


def _get_cipher():
    """Get Fernet cipher from app config."""
    key = current_app.config["ENCRYPTION_KEY"]
    if isinstance(key, str):
        key = key.encode()
    return Fernet(key)


def encrypt_password(plain: str) -> str:
    """Encrypt plaintext password. Returns base64 string."""
    if not plain:
        return ""
    cipher = _get_cipher()
    return cipher.encrypt(plain.encode()).decode()


def decrypt_password(encrypted: str) -> str:
    """Decrypt encrypted password. Returns plain string."""
    if not encrypted:
        return ""
    cipher = _get_cipher()
    return cipher.decrypt(encrypted.encode()).decode()
