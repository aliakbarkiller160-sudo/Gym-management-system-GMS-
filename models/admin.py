import hashlib
import hmac
import re
import secrets

from models.person import Person

_ITERATIONS = 200_000
_USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,30}$")


def normalize_username(username):
    username = (username or "").strip().lower()
    if not _USERNAME_RE.match(username):
        raise ValueError("Username must be 3-30 characters: letters, numbers, dot, dash or underscore.")
    return username


def hash_password(password):
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt}${digest.hex()}"


class Admin(Person):
    role = "admin"

    def __init__(self, person_id, name, phone, username, password_hash):
        super().__init__(person_id, name, phone)
        self._username = normalize_username(username)
        self._password_hash = password_hash

    @property
    def username(self):
        return self._username

    @property
    def password_hash(self):
        return self._password_hash

    def set_password(self, password):
        self._password_hash = hash_password(password)

    def check_password(self, password):
        try:
            _, iterations, salt, expected = self._password_hash.split("$")
            digest = hashlib.pbkdf2_hmac(
                "sha256", (password or "").encode(), bytes.fromhex(salt), int(iterations)
            )
        except ValueError:
            return False
        return hmac.compare_digest(digest.hex(), expected)

    def get_details(self):
        return f"{super().get_details()} | Username: {self._username}"

    def to_dict(self):
        return {**super().to_dict(), "username": self._username}
