from fastapi import APIRouter, Depends

from src.controllers import booking_controller
from src.middleware.auth import get_active_user

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


@router.get("/me")
def my_bookings(user: dict = Depends(get_active_user)):
    return booking_controller.my_bookings(user)


@router.post("/{booking_id}/cancel")
def cancel(booking_id: str, user: dict = Depends(get_active_user)):
    return booking_controller.cancel(booking_id, user)
