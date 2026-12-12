"""Auth dependencies: who is calling, and are they an admin?"""
import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, Request

from src import config
from src.data.db import users
from src.services.auth import decode_token


def get_active_user(req: Request) -> dict:
    """Read the JWT from the httpOnly cookie and return the matching user."""
    token = req.cookies.get(config.COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Token not found")

    try:
        claims = decode_token(token)
        user_id = claims.get("sub")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    if not user_id or not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=401, detail="Invalid user ID")

    # Look the user up every time so the role is always current; exclude password.
    user = users.find_one({"_id": ObjectId(user_id)}, {"password": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    user["_id"] = str(user["_id"])
    return user


def require_admin(user: dict = Depends(get_active_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
