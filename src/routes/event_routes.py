from datetime import datetime

from fastapi import APIRouter, Depends, Query

from src.controllers import booking_controller, event_controller
from src.middleware.auth import get_active_user, require_admin
from src.models.booking import BookRequest
from src.models.event import AddSeatsRequest, EventCreate, EventUpdate

# Every events endpoint needs a logged-in user; admin-only ones add require_admin.
router = APIRouter(prefix="/api/events", tags=["Events"], dependencies=[Depends(get_active_user)])


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
def create_event(payload: EventCreate):
    return event_controller.create_event(payload)


@router.get("")
def list_events():
    return event_controller.list_events()


# Declared BEFORE "/{event_id}" so "search" is not mistaken for an id.
@router.get("/search")
def search_events(
    name: str | None = Query(None, max_length=100),
    venue: str | None = Query(None, max_length=100),
    category: str | None = Query(None, max_length=40),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
):
    return event_controller.search_events(name, venue, category, date_from, date_to, min_price, max_price)


@router.get("/{event_id}")
def get_event(event_id: str):
    return event_controller.get_event(event_id)


@router.put("/{event_id}", dependencies=[Depends(require_admin)])
def update_event(event_id: str, payload: EventUpdate):
    return event_controller.update_event(event_id, payload)


@router.delete("/{event_id}", dependencies=[Depends(require_admin)])
def delete_event(event_id: str):
    return event_controller.delete_event(event_id)


@router.post("/{event_id}/book", status_code=201)
def book(event_id: str, payload: BookRequest, user: dict = Depends(get_active_user)):
    return booking_controller.book(event_id, payload, user)


@router.post("/{event_id}/add-seats", dependencies=[Depends(require_admin)])
def add_seats(event_id: str, payload: AddSeatsRequest):
    return event_controller.add_seats(event_id, payload)
