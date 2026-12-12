"""Event queries and admin operations."""
import re
from datetime import datetime

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from src.data.db import events
from src.errors import AppError
from src.services.ids import to_object_id
from src.services.rules import naive_utc, utc_now

_DUPLICATE_CODE = "An event with this code already exists"


def get_event_or_404(event_id: str) -> dict:
    event = events.find_one({"_id": to_object_id(event_id, "Event")})
    if not event:
        raise AppError(404, "Event not found")
    return event


def create_event(data: dict) -> dict:
    if events.find_one({"code": data["code"]}):
        raise AppError(409, _DUPLICATE_CODE)
    doc = {**data, "date_time": naive_utc(data["date_time"]), "created_at": utc_now()}
    try:
        doc["_id"] = events.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise AppError(409, _DUPLICATE_CODE)
    return doc


def list_upcoming() -> list[dict]:
    return list(events.find({"date_time": {"$gt": utc_now()}}).sort("date_time", 1))


def search_events(
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
) -> list[dict]:
    if date_from and date_to and naive_utc(date_from) > naive_utc(date_to):
        raise AppError(400, "date_from must not be after date_to")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise AppError(400, "min_price must not be greater than max_price")

    query: dict = {}
    # re.escape: user text is matched literally, never interpreted as a pattern.
    if name:
        query["name"] = {"$regex": re.escape(name.strip()), "$options": "i"}
    if venue:
        query["venue"] = {"$regex": re.escape(venue.strip()), "$options": "i"}
    if category:
        query["category"] = category.strip().lower()

    date_range = {}
    if date_from:
        date_range["$gte"] = naive_utc(date_from)
    if date_to:
        date_range["$lte"] = naive_utc(date_to)
    if date_range:
        query["date_time"] = date_range

    price_range = {}
    if min_price is not None:
        price_range["$gte"] = min_price
    if max_price is not None:
        price_range["$lte"] = max_price
    if price_range:
        query["price"] = price_range

    return list(events.find(query).sort("date_time", 1))


def update_event(event_id: str, changes: dict) -> dict:
    oid = to_object_id(event_id, "Event")
    if not changes:
        raise AppError(400, "No fields to update")
    if "date_time" in changes:
        changes["date_time"] = naive_utc(changes["date_time"])
    if "code" in changes and events.find_one({"code": changes["code"], "_id": {"$ne": oid}}):
        raise AppError(409, _DUPLICATE_CODE)
    try:
        updated = events.find_one_and_update(
            {"_id": oid}, {"$set": changes}, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError:
        raise AppError(409, _DUPLICATE_CODE)
    if not updated:
        raise AppError(404, "Event not found")
    return updated


def delete_event(event_id: str) -> None:
    result = events.delete_one({"_id": to_object_id(event_id, "Event")})
    if result.deleted_count == 0:
        raise AppError(404, "Event not found")


def add_seats(event_id: str, seats: int) -> dict:
    updated = events.find_one_and_update(
        {"_id": to_object_id(event_id, "Event")},
        {"$inc": {"seats_available": seats}},
        return_document=ReturnDocument.AFTER,
    )
    if not updated:
        raise AppError(404, "Event not found")
    return updated
