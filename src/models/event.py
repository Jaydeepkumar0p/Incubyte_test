"""Event request schemas and response serialisation."""
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.services.rules import naive_utc, utc_now


class _EventFields(BaseModel):
    """Validation shared by create and update."""

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("code", check_fields=False)
    @classmethod
    def upper_code(cls, value):
        # Codes are stored upper-case so "abc" and "ABC" count as the same code.
        return value.upper() if value is not None else value

    @field_validator("category", check_fields=False)
    @classmethod
    def lower_category(cls, value):
        return value.lower() if value is not None else value


class EventCreate(_EventFields):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=120)
    venue: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=40)  # e.g. concert, conference, sports, theatre
    date_time: datetime
    price: float = Field(ge=0, allow_inf_nan=False)
    seats_available: int = Field(ge=0)


class EventUpdate(_EventFields):
    """Every field optional: only the ones sent are changed."""

    code: str | None = Field(default=None, min_length=1, max_length=30)
    name: str | None = Field(default=None, min_length=1, max_length=120)
    venue: str | None = Field(default=None, min_length=1, max_length=120)
    category: str | None = Field(default=None, min_length=1, max_length=40)
    date_time: datetime | None = None
    price: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    seats_available: int | None = Field(default=None, ge=0)


class AddSeatsRequest(BaseModel):
    seats: int = Field(ge=1, le=100_000)


def iso(value: datetime | None) -> str | None:
    """Stored datetimes are naive UTC; send them out with an explicit UTC offset."""
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).isoformat()


def serialize_event(doc: dict, now: datetime | None = None) -> dict:
    now = now or utc_now()
    return {
        "id": str(doc["_id"]),
        "code": doc["code"],
        "name": doc["name"],
        "venue": doc["venue"],
        "category": doc["category"],
        "date_time": iso(doc["date_time"]),
        "price": doc["price"],
        "seats_available": doc["seats_available"],
        # Handy flags so the UI can disable the Book button.
        "sold_out": doc["seats_available"] <= 0,
        "has_started": naive_utc(doc["date_time"]) <= now,
    }
