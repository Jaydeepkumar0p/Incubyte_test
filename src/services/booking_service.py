"""Booking and cancellation workflows."""
from bson import ObjectId
from pymongo import ReturnDocument

from src.data.db import bookings, events
from src.errors import AppError
from src.services.event_service import get_event_or_404
from src.services.ids import to_object_id
from src.services.rules import (
    calculate_total,
    ensure_cancellable,
    ensure_event_bookable,
    utc_now,
    validate_ticket_count,
)


def book_tickets(user: dict, event_id: str, tickets) -> tuple[dict, dict]:
    """Reserve seats and record the booking. Returns (booking, updated_event)."""
    event = get_event_or_404(event_id)
    now = utc_now()
    ensure_event_bookable(event, now)
    validate_ticket_count(tickets, event["seats_available"])

    # Atomic reservation: the seat check and the decrement happen in ONE database
    # operation, so two simultaneous requests can never oversell the last seats.
    updated = events.find_one_and_update(
        {"_id": event["_id"], "seats_available": {"$gte": tickets}, "date_time": {"$gt": now}},
        {"$inc": {"seats_available": -tickets}},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        raise AppError(409, "Those seats were just taken. Please check availability and try again")

    booking = {
        "user_id": ObjectId(user["_id"]),
        "event_id": updated["_id"],
        # Snapshot of the event so history stays correct if it is edited or deleted.
        "event_code": updated["code"],
        "event_name": updated["name"],
        "event_venue": updated["venue"],
        "event_date_time": updated["date_time"],
        "tickets": tickets,
        "price_per_ticket": updated["price"],  # price AT THE TIME of booking
        "total_price": calculate_total(updated["price"], tickets),
        "booked_at": now,
        "status": "confirmed",
        "cancelled_at": None,
    }
    try:
        booking["_id"] = bookings.insert_one(booking).inserted_id
    except Exception:
        # Could not save the booking: give the seats back before re-raising.
        events.update_one({"_id": updated["_id"]}, {"$inc": {"seats_available": tickets}})
        raise
    return booking, updated


def list_user_bookings(user: dict) -> list[dict]:
    return list(bookings.find({"user_id": ObjectId(user["_id"])}).sort("booked_at", -1))


def cancel_booking(user: dict, booking_id: str) -> dict:
    oid = to_object_id(booking_id, "Booking")
    booking = bookings.find_one({"_id": oid})
    if not booking:
        raise AppError(404, "Booking not found")
    if booking["user_id"] != ObjectId(user["_id"]):
        raise AppError(403, "You can only cancel your own bookings")

    now = utc_now()
    ensure_cancellable(booking, now)

    # Flip confirmed -> cancelled only if it is STILL confirmed, so a double click
    # or retry cannot return the seats twice.
    result = bookings.update_one(
        {"_id": oid, "status": "confirmed"},
        {"$set": {"status": "cancelled", "cancelled_at": now}},
    )
    if result.modified_count == 0:
        raise AppError(409, "This booking is already cancelled")

    # If the event was deleted meanwhile there is nothing to return seats to.
    events.update_one({"_id": booking["event_id"]}, {"$inc": {"seats_available": booking["tickets"]}})
    return bookings.find_one({"_id": oid})
