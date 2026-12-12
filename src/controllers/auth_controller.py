"""Auth controller: turns validated requests into service calls and responses."""
from fastapi import Response

from src import config
from src.models.user import LoginRequest, RegisterRequest, serialize_user
from src.services import user_service
from src.services.auth import create_access_token


def _cookie_options() -> dict:
    return {
        "httponly": True,  # JavaScript cannot read the token (blocks theft via XSS)
        "secure": config.COOKIE_SECURE,
        "samesite": config.COOKIE_SAMESITE,
        "path": "/",
    }


def register(payload: RegisterRequest) -> dict:
    user = user_service.register_user(payload.name, payload.email, payload.password)
    return {"user": serialize_user(user)}


def login(payload: LoginRequest, response: Response) -> dict:
    user = user_service.authenticate(payload.email, payload.password)
    token = create_access_token(str(user["_id"]))
    response.set_cookie(
        config.COOKIE_NAME,
        token,
        max_age=config.ACCESS_TOKEN_MINUTES * 60,
        **_cookie_options(),
    )
    return {"user": serialize_user(user)}


def logout(response: Response) -> dict:
    response.delete_cookie(config.COOKIE_NAME, **_cookie_options())
    return {"message": "Logged out"}


def me(user: dict) -> dict:
    return {"user": serialize_user(user)}
