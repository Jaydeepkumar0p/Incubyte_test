from fastapi import APIRouter, Depends, Response

from src.controllers import auth_controller
from src.middleware.auth import get_active_user
from src.models.user import LoginRequest, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/register", status_code=201)
def register(payload: RegisterRequest):
    return auth_controller.register(payload)


@router.post("/login")
def login(payload: LoginRequest, response: Response):
    return auth_controller.login(payload, response)


@router.post("/logout")
def logout(response: Response):
    return auth_controller.logout(response)


@router.get("/me")
def me(user: dict = Depends(get_active_user)):
    return auth_controller.me(user)
