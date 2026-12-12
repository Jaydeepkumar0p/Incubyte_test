"""Booking controller."""
from src.models.booking import BookRequest, serialize_booking
from src.models.event import serialize_event
from src.services import booking_service


def book(event_id: str, payload: BookRequest, user: dict) -> dict:
    booking, event = booking_service.book_tickets(user, event_id, payload.tickets)
    return {"booking": serialize_booking(booking), "event": serialize_event(event)}


def my_bookings(user: dict) -> dict:
    items = [serialize_booking(b) for b in booking_service.list_user_bookings(user)]
    return {"bookings": items, "count": len(items)}


def cancel(booking_id: str, user: dict) -> dict:
    return {"booking": serialize_booking(booking_service.cancel_booking(user, booking_id))}
