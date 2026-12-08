import base64
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


MAGIC = b"FSTE"
SALT_SIZE = 16
ITERATIONS = 600_000


class EncryptionError(ValueError):
    """Raised when password-protected message data cannot be decrypted."""


def _derive_key(password, salt):
    if not password:
        raise EncryptionError("A password is required to protect this message.")
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=ITERATIONS,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))


def encrypt_message(message, password):
    if not isinstance(message, bytes):
        raise EncryptionError("The message to encrypt must be bytes.")
    salt = os.urandom(SALT_SIZE)
    token = Fernet(_derive_key(password, salt)).encrypt(message)
    return MAGIC + salt + token


def decrypt_message(payload, password):
    if not isinstance(payload, bytes) or not payload.startswith(MAGIC):
        raise EncryptionError("The protected message format is invalid.")
    if len(payload) <= len(MAGIC) + SALT_SIZE:
        raise EncryptionError("The protected message is incomplete or corrupted.")

    salt = payload[len(MAGIC):len(MAGIC) + SALT_SIZE]
    token = payload[len(MAGIC) + SALT_SIZE:]
    try:
        return Fernet(_derive_key(password, salt)).decrypt(token)
    except InvalidToken as error:
        raise EncryptionError(
            "The password is incorrect or the protected message was modified."
        ) from error
