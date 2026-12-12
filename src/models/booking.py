"""Booking request schema and response serialisation."""
from datetime import datetime

from pydantic import BaseModel, StrictInt

from src.models.event import iso
from src.services.rules import naive_utc, utc_now


class BookRequest(BaseModel):
    # Strict: "2", 2.5 and true are rejected. The >= 1 and seat-limit checks live
    # in services.rules so they return one consistent, clear message.
    tickets: StrictInt


def serialize_booking(doc: dict, now: datetime | None = None) -> dict:
    now = now or utc_now()
    can_cancel = doc["status"] == "confirmed" and naive_utc(doc["event_date_time"]) > now
    return {
        "id": str(doc["_id"]),
        "user_id": str(doc["user_id"]),
        "event_id": str(doc["event_id"]),
        "event_code": doc["event_code"],
        "event_name": doc["event_name"],
        "event_venue": doc["event_venue"],
        "event_date_time": iso(doc["event_date_time"]),
        "tickets": doc["tickets"],
        "price_per_ticket": doc["price_per_ticket"],
        "total_price": doc["total_price"],
        "booked_at": iso(doc["booked_at"]),
        "cancelled_at": iso(doc.get("cancelled_at")),
        "status": doc["status"],
        "can_cancel": can_cancel,
    }
