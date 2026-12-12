"""Pure business rules. No database access, so they are fast to unit test.

All datetimes inside the app are NAIVE UTC (MongoDB stores UTC anyway); they are
turned into timezone-aware ISO strings only when serialised for the client.
"""
from datetime import datetime, timezone

from src.errors import AppError


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def naive_utc(value: datetime) -> datetime:
    """Convert any datetime to naive UTC (naive input is assumed to be UTC)."""
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def validate_ticket_count(tickets, seats_available: int) -> None:
    """A booking must be a whole number >= 1 and no more than the seats left."""
    if isinstance(tickets, bool) or not isinstance(tickets, int):
        raise AppError(400, "Number of tickets must be a whole number")
    if tickets < 1:
        raise AppError(400, "Number of tickets must be at least 1")
    if tickets > seats_available:
        raise AppError(400, f"Only {seats_available} seat(s) available")


def ensure_event_bookable(event: dict, now: datetime | None = None) -> None:
    now = now or utc_now()
    if naive_utc(event["date_time"]) <= now:
        raise AppError(400, "This event has already started and cannot be booked")


def ensure_cancellable(booking: dict, now: datetime | None = None) -> None:
    now = now or utc_now()
    if booking["status"] == "cancelled":
        raise AppError(409, "This booking is already cancelled")
    if naive_utc(booking["event_date_time"]) <= now:
        raise AppError(400, "This event has already started; the booking can no longer be cancelled")


def calculate_total(price: float, tickets: int) -> float:
    return round(price * tickets, 2)
