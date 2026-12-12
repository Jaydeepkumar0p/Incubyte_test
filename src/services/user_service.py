"""Registration and credential checking."""
from pymongo.errors import DuplicateKeyError

from src import config
from src.data.db import users
from src.errors import AppError
from src.services.auth import hash_password, verify_password
from src.services.rules import utc_now

# Verified against when the email is unknown, so a missing account takes about as
# long to reject as a wrong password (blunts account-enumeration by timing).
_DUMMY_HASH = hash_password("not-a-real-password")


def register_user(name: str, email: str, password: str) -> dict:
    if users.find_one({"email": email}):
        raise AppError(409, "An account with this email already exists")

    role = "admin" if email in config.ADMIN_EMAILS else "user"
    doc = {
        "name": name,
        "email": email,
        "password": hash_password(password),
        "role": role,
        "created_at": utc_now(),
    }
    try:
        doc["_id"] = users.insert_one(doc).inserted_id
    except DuplicateKeyError:  # lost a race with a parallel registration
        raise AppError(409, "An account with this email already exists")
    return doc


def authenticate(email: str, password: str) -> dict:
    user = users.find_one({"email": email})
    stored = user["password"] if user else _DUMMY_HASH
    password_ok = verify_password(password, stored)
    if not user or not password_ok:
        # Same message for "no such user" and "wrong password".
        raise AppError(401, "Invalid email or password")
    return user
