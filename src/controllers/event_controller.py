"""Event controller."""
from datetime import datetime

from src.models.event import AddSeatsRequest, EventCreate, EventUpdate, serialize_event
from src.services import event_service


def create_event(payload: EventCreate) -> dict:
    return {"event": serialize_event(event_service.create_event(payload.model_dump()))}


def list_events() -> dict:
    items = [serialize_event(e) for e in event_service.list_upcoming()]
    return {"events": items, "count": len(items)}


def search_events(
    name: str | None,
    venue: str | None,
    category: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    min_price: float | None,
    max_price: float | None,
) -> dict:
    found = event_service.search_events(name, venue, category, date_from, date_to, min_price, max_price)
    items = [serialize_event(e) for e in found]
    return {"events": items, "count": len(items)}


def get_event(event_id: str) -> dict:
    return {"event": serialize_event(event_service.get_event_or_404(event_id))}


def update_event(event_id: str, payload: EventUpdate) -> dict:
    changes = payload.model_dump(exclude_none=True)
    return {"event": serialize_event(event_service.update_event(event_id, changes))}


def delete_event(event_id: str) -> dict:
    event_service.delete_event(event_id)
    return {"message": "Event deleted"}


def add_seats(event_id: str, payload: AddSeatsRequest) -> dict:
    return {"event": serialize_event(event_service.add_seats(event_id, payload.seats))}
